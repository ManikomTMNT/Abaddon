use std::fs;
use std::io;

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
            lut,
        }
    }

    pub fn run(&mut self, n: Option<usize>) {
        if self.halted {
            return;
        }

        // runs 1 cycle for now
        let numero: usize = n.unwrap_or(1);

        for _ in 0..numero {
            // pc OVERFLOW!!!
            if self.pc >= u16::MAX {
                self.halted = true;
                println!("PC overflow!!");
            }

            // op, ra, rb, imm8 = mem[pc:pc + 4]
            let op: u8 = self.memory[self.pc as usize];
            let ra: u8 = self.memory[self.pc as usize + 1];
            let rb: u8 = self.memory[self.pc as usize + 2];
            let imm8: u8 = self.memory[self.pc as usize + 3];

            self.pc = (self.pc + 4) & 0xFFFF;

            match op {
                0x01 => {
                    // MOVI
                    self.regs[ra as usize] = ((rb as u16) << 8) | (imm8 as u16)
                }
                _ => {
                    println!("Instruction not found; {}", op);
                    self.halted = true;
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
}

fn main() {
    let mut test_cpu: CPU = CPU::new();
    let _ = test_cpu.load_abin("main.abin", 0x0);

    loop {
        test_cpu.run(Some(1));
    }
}
