use minifb::{Key, Scale, Window, WindowOptions};
use std::fs;
use std::io;

use std::path::PathBuf;

const W: usize = 320;
const H: usize = 240;

const CPU_HZ: u32 = 12_000_000;

const CYCLES_PER_FRAME: u32 = CPU_HZ / 60;

struct CPU {
    sp: u16,
    flags: u8,
    pc: u16,
    regs: [u16; 16],
    memory: Box<[u8]>,
    fb: Box<[u8]>,
    fb_back: Box<[u8]>,
    halted: bool,
    lut: [u8; 32],
    load: u32,
    frames_since_blit: u32,
}

impl CPU {
    fn new() -> Self {
        let mut lut = [0u8; 32];
        for (i, slot) in lut.iter_mut().enumerate() {
            *slot = ((i * 255 + 15) / 31) as u8;
        }

        Self {
            sp: 0xFEFE,
            flags: 0,
            pc: 0,
            regs: [0; 16],
            memory: vec![0; 64 * 1024].into_boxed_slice(),
            fb: vec![0; 320 * 240 * 3].into_boxed_slice(),
            fb_back: vec![0; 320 * 240 * 3].into_boxed_slice(),
            halted: false,
            load: 0, 
            frames_since_blit: 0,
            lut,
        }
    }

    pub fn run(&mut self, n: Option<usize>) {
        if self.halted {
            return;
        }

        // runs 1 cycle for now
        let numero: usize = n.unwrap_or(1);

        for i in 0..numero {

            // pc OVERFLOW!!!
            if self.pc >= u16::MAX {
                self.halted = true;
                println!("PC overflow!!");
            }

            let pc = self.pc;
            let op = self.memory[pc as usize];
            let ra = self.memory[pc.wrapping_add(1) as usize];
            let rb = self.memory[pc.wrapping_add(2) as usize];
            let imm8 = self.memory[pc.wrapping_add(3) as usize];

            self.pc = pc.wrapping_add(4);

            let a = (ra & 0xF) as usize; // reg index from ra
            let b = (rb & 0xF) as usize; // ereg index from rb
            let imm16: u16 = ((rb as u16) << 8) | imm8 as u16;

            match op {
                0x00 => {} // NOP

                0x01 => self.regs[a] = imm16, // MOVI

                0x02 => {
                    // ADDI
                    let v = self.regs[a].wrapping_add(imm16);
                    self.regs[a] = v;
                    self.set_flags(v);
                }

                0x03 => self.pc = imm16, // JMP

                0x04 => {
                    // SUBI
                    let v = self.regs[a].wrapping_sub(imm16);
                    self.regs[a] = v;
                    self.set_flags(v);
                }

                0x05 => {
                    // JNZ
                    if self.flags & 1 == 0 {
                        self.pc = imm16;
                    }
                }

                0x06 => self.regs[a] = self.regs[b], // MOV

                0x07 => {
                    // ADD
                    let v = self.regs[a].wrapping_add(self.regs[b]);
                    self.regs[a] = v;
                    self.set_flags(v);
                }

                0x08 => {
                    // SUB
                    let v = self.regs[a].wrapping_sub(self.regs[b]);
                    self.regs[a] = v;
                    self.set_flags(v);
                }

                0x09 => self.regs[a] = self.read16(imm16), // LOAD

                0x0A => {
                    // STORE
                    let v = self.regs[a];
                    self.write16(imm16, v);
                }

                0x0B => {
                    // CMP
                    let v = self.regs[a].wrapping_sub(self.regs[b]);
                    self.set_flags(v);
                }

                0x0C => {
                    // JZ
                    if self.flags & 1 != 0 {
                        self.pc = imm16;
                    }
                }

                0x0D => {
                    // AND
                    let v = self.regs[a] & self.regs[b];
                    self.regs[a] = v;
                    self.set_flags(v);
                }

                0x0E => {
                    // OR
                    let v = self.regs[a] | self.regs[b];
                    self.regs[a] = v;
                    self.set_flags(v);
                }

                0x0F => {
                    // XOR
                    let v = self.regs[a] ^ self.regs[b];
                    self.regs[a] = v;
                    self.set_flags(v);
                }

                0x10 => {
                    // NOT
                    let v = !self.regs[a];
                    self.regs[a] = v;
                    self.set_flags(v);
                }

                0x11 => {
                    // SHL
                    let v = self.regs[a] << 1;
                    self.regs[a] = v;
                    self.set_flags(v);
                }

                0x12 => {
                    // SHR
                    let v = self.regs[a] >> 1;
                    self.regs[a] = v;
                    self.set_flags(v);
                }

                0x13 => {
                    // PUSH
                    let v = self.regs[a];
                    self.push(v);
                }

                0x14 => {
                    // POP
                    self.regs[a] = self.pop();
                }

                0x15 => {
                    // GPUW
                    let x = self.regs[a];
                    let y = self.regs[(a + 1) & 0xF];
                    if x < 320 && y < 240 {
                        let r = self.color(self.regs[(a + 2) & 0xF]);
                        let g = self.color(self.regs[(a + 3) & 0xF]);
                        let bl = self.color(self.regs[(a + 4) & 0xF]);
                        let i = (y as usize * 320 + x as usize) * 3;
                        self.fb[i] = r;
                        self.fb[i + 1] = g;
                        self.fb[i + 2] = bl;
                    }
                }

                0x16 => {
                    // DEB
                    let dump = self
                        .regs
                        .iter()
                        .enumerate()
                        .map(|(i, r)| format!("R{i}:{r}"))
                        .collect::<Vec<_>>()
                        .join(", ");
                    println!("REG DUMP:\n{}", dump);
                }

                0x17 => {
                    // CALL imm16 (pc already points at next inst)
                    let ret = self.pc;
                    self.push(ret);
                    self.pc = imm16;
                }

                0x18 => {
                    // RET
                    self.pc = self.pop();
                }

                0x19 => {
                    // LOADR ra, rb  (ra = mem16[rb])
                    let addr = self.regs[b];
                    self.regs[a] = self.read16(addr);
                }

                0x1A => {
                    // STORER ra, rb (mem16[ra] = rb)
                    let addr = self.regs[a];
                    let v = self.regs[b];
                    self.write16(addr, v);
                }

                0x1B => {
                    // LOADB ra, rb
                    self.regs[a] = self.memory[self.regs[b] as usize] as u16;
                }

                0x1C => {
                    // STOREB ra, rb
                    let addr = self.regs[a] as usize;
                    self.memory[addr] = (self.regs[b] & 0xFF) as u8;
                }

                0x1D => self.pc = self.regs[a], // JMPR

                0x1E => {
                    // WIPE
                    let px = [
                        self.color(self.regs[a]),
                        self.color(self.regs[(a + 1) & 0xF]),
                        self.color(self.regs[(a + 2) & 0xF]),
                    ];
                    for chunk in self.fb.chunks_exact_mut(3) {
                        chunk.copy_from_slice(&px);
                    }
                }
                                
                0x20 => { // BLIT
                    self.fb_back.copy_from_slice(&self.fb);
                    self.load = self.frames_since_blit.saturating_sub(1) * CYCLES_PER_FRAME + i as u32;
                    self.frames_since_blit = 0;
                }

                0x21 => {
                    // MUL
                    let v = self.regs[a].wrapping_mul(self.regs[b]);
                    self.regs[a] = v;
                    self.set_flags(v);
                }

                0x22 => {
                    // JG
                    if self.flags == 0 {
                        self.pc = imm16;
                    }
                }

                0x23 => {
                    // JL
                    if self.flags & 2 != 0 {
                        self.pc = imm16;
                    }
                }

                0xFF => {
                    // HLT
                    self.halted = true;
                    break;
                }

                _ => {
                    println!("Invalid opcode {:#04x} at {:#06x}", op, pc);
                    self.halted = true;
                    break;
                }
            }
        }
    }

    pub fn load_program(&mut self, instructions: &[(u8, u8, u8, u8)], address: u16) {
        for (i, &(op, ra, rb, imm)) in instructions.iter().enumerate() {
            let pos = (address as usize + i * 4) & 0xFFFF;

            self.memory[pos] = op;
            self.memory[(pos + 1) & 0xFFFF] = ra;
            self.memory[(pos + 2) & 0xFFFF] = rb;
            self.memory[(pos + 3) & 0xFFFF] = imm;
        }
    }

    pub fn load_abin(&mut self, filename: &str, address: u16) -> io::Result<()> {
        let content = fs::read_to_string(filename)?;
        let mut instructions = Vec::new();

        for (line_num, line) in content.lines().enumerate() {
            let line_num = line_num + 1;
            let trimmed = line.trim();

            if trimmed.is_empty() {
                continue;
            }

            let parts: Vec<&str> = trimmed.split('|').collect();
            if parts.len() != 4 {
                return Err(io::Error::new(
                    io::ErrorKind::InvalidData,
                    format!("Invalid instruction format on line {line_num}: {line}"),
                ));
            }

            let parse_u8 = |s: &str| -> Result<u8, ()> {
                let s = s.trim();
                let val = if let Some(hex) = s.strip_prefix("0x").or_else(|| s.strip_prefix("0X")) {
                    u8::from_str_radix(hex, 16).map_err(|_| ())?
                } else if let Some(bin) = s.strip_prefix("0b").or_else(|| s.strip_prefix("0B")) {
                    u8::from_str_radix(bin, 2).map_err(|_| ())?
                } else if let Some(oct) = s.strip_prefix("0o").or_else(|| s.strip_prefix("0O")) {
                    u8::from_str_radix(oct, 8).map_err(|_| ())?
                } else {
                    s.parse::<u8>().map_err(|_| ())?
                };
                Ok(val)
            };

            let (Ok(op), Ok(ra), Ok(rb), Ok(imm)) = (
                parse_u8(parts[0]),
                parse_u8(parts[1]),
                parse_u8(parts[2]),
                parse_u8(parts[3]),
            ) else {
                return Err(io::Error::new(
                    io::ErrorKind::InvalidData,
                    format!("invalud number on line {line_num}: {line}"),
                ));
            };

            instructions.push((op, ra, rb, imm));
        }

        self.load_program(&instructions, address);
        Ok(())
    }

    // other misc crap
    #[inline]
    fn set_flags(&mut self, v: u16) {
        self.flags = if v == 0 {
            1
        } else if v & 0x8000 != 0 {
            2
        } else {
            0
        };
    }

    #[inline]
    fn read16(&self, addr: u16) -> u16 {
        let hi = self.memory[addr as usize] as u16;
        let lo = self.memory[addr.wrapping_add(1) as usize] as u16;
        (hi << 8) | lo
    }

    #[inline]
    fn write16(&mut self, addr: u16, v: u16) {
        self.memory[addr as usize] = (v >> 8) as u8;
        self.memory[addr.wrapping_add(1) as usize] = (v & 0xFF) as u8;
    }

    #[inline]
    fn push(&mut self, v: u16) {
        self.sp = self.sp.wrapping_sub(2);
        self.write16(self.sp, v);
    }

    #[inline]
    fn pop(&mut self) -> u16 {
        let v = self.read16(self.sp);
        self.sp = self.sp.wrapping_add(2);
        v
    }

    #[inline]
    fn color(&self, v: u16) -> u8 {
        self.lut[v.min(31) as usize]
    }
}

const INPUT_ADDR: usize = 0xFF00;
const IO_TICK: usize = 0xFF01;

const BUTTONS: [(Key, u8); 8] = [
    // (Key::Up, 1 << 0),
    // (Key::Down, 1 << 1),
    // (Key::Left, 1 << 2),
    // (Key::Right, 1 << 3),
    (Key::I, 1 << 0),
    (Key::K, 1 << 1),
    (Key::J, 1 << 2),
    (Key::L, 1 << 3),
    (Key::Z, 1 << 4),
    (Key::X, 1 << 5),
    (Key::Enter, 1 << 6),
    (Key::RightShift, 1 << 7),
];

fn update_input(cpu: &mut CPU, window: &Window) {
    let mut state = 0u8;
    for &(key, bit) in BUTTONS.iter() {
        if window.is_key_down(key) {
            state |= bit;
        }
    }
    cpu.memory[INPUT_ADDR] = state; // here's the map
}

fn main() {
    let mut cpu: CPU = CPU::new();

    // cuz of appimg
    let base_dir = std::env::var("APPDIR").map(PathBuf::from).unwrap_or_else(|_| PathBuf::from("."));
    let abin_path = base_dir.join("data/asm/main.abin");

    let _ = cpu.load_abin(abin_path.to_str().unwrap(), 0x0);

    let mut tick: u8 = 0;

    let mut window = Window::new(
        "abaddon",
        W,
        H,
        WindowOptions {
            scale: Scale::X2, // 320 240 to 1280 x 960?
            ..WindowOptions::default()
        },
    )
    .expect("failed to open window");

    window.set_target_fps(60);

    let mut buffer = vec![0; W * H];
        while window.is_open() {
        window.set_title(&format!("Abaddon | cpu {}%", cpu.load as u64 * 100 / CYCLES_PER_FRAME as u64));

        update_input(&mut cpu, &window);
        tick = tick.wrapping_add(1);
        cpu.memory[IO_TICK] = tick;

        cpu.frames_since_blit += 1;
        cpu.run(Some(CYCLES_PER_FRAME as usize));

        // draw
        // buffer.fill(0x000000);
        // buffer[100 * W + 100] = 0xFF0000;

        for (i, px) in buffer.iter_mut().enumerate() {
            let j = i * 3;
            *px = ((cpu.fb_back[j] as u32) << 16)
                | ((cpu.fb_back[j + 1] as u32) << 8)
                | cpu.fb_back[j + 2] as u32;
        }

        // present
        window.update_with_buffer(&buffer, W, H).unwrap();
    }
}
