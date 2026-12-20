from math import inf


class CPU:
    def __init__(self, disp, surface):
        self.registers = [0] * 16
        self.surface = surface

        self.pc = 0
        self.sp = 0xFEFE # dont collide w/ input

        # zero, neg, carry
        self.flags = 0

        self.memory = bytearray(64 * 1024)

        self.halted = False
        self.deb_ind = 0;
        self.display = disp;

        self.fb = bytearray(320 * 240 * 3)
        self.fb_real = bytearray(320 * 240 * 3)

        # OPTIMIZATION!!!
        self.lut = [round(i * 255 / 31) for i in range(32)]

    # gpu crap
    def gpu_write(self, x, y, r, g, b):
        # i had to kill the easy gpu methos & im pretty unhappy rn
        if not (0 <= x < 320 and 0 <= y < 240):
            return 1

        # i know not using width & height variable will come back to bite me someday
        lut = self.lut
        idx = (y * 320 + x) * 3
        fb = self.fb
        fb[idx] = lut[r if 0 <= r <= 31 else (0 if r < 0 else 31)]
        fb[idx + 1] = lut[g if 0 <= g <= 31 else (0 if g < 0 else 31)]
        fb[idx + 2] = lut[b if 0 <= b <= 31 else (0 if b < 0 else 31)]
        return 0

    # memory crap
    def read8(self, addr):
        return self.memory[addr]

    def write8(self, addr, value):
        self.memory[addr] = value & 0xFF

    def read16(self, addr):
        return int.from_bytes(self.memory[addr:addr + 2], "big")

    def write16(self, addr, value):
        self.memory[addr:addr + 2] = ( value & 0xFFFF).to_bytes(2, "big")

    # stack
    def push(self, value):
        self.sp = (self.sp - 2) & 0xFFFF
        self.write16(self.sp, value)

    def pop(self):
        value = self.read16(self.sp)
        self.sp = (self.sp + 2) & 0xFFFF
        return value

    def load_program(self, instructions, address=0):
        for i, (op, ra, rb, imm) in enumerate(instructions):
            pos = address + i * 4

            self.memory[pos] = op & 0xFF
            self.memory[pos + 1] = ra & 0xFF
            self.memory[pos + 2] = rb & 0xFF
            self.memory[pos + 3] = imm & 0xFF

    def update_flags(self, value):
        value &= 0xFFFF

        self.flags = 0

        if value == 0:
            self.flags |= 1

        if value & 0x8000:
            self.flags |= 2

    # exec
    def step(self):
        # single steppo
        self.run_cycles(1)

    def run_cycles(self, n):
        if self.halted:
            return

        mem = self.memory
        regs = self.registers
        fb = self.fb
        lut = self.lut
        pc = self.pc
        sp = self.sp
        flags = self.flags

        try:
            for _ in range(n):
                op, ra, rb, imm8 = mem[pc:pc + 4]
                pc = (pc + 4) & 0xFFFF

                if op == 0x01:  # MOVI
                    regs[ra] = (rb << 8) | imm8

                elif op == 0x02:  # ADDI
                    v = (regs[ra] + ((rb << 8) | imm8)) & 0xFFFF
                    regs[ra] = v
                    flags = 1 if v == 0 else (2 if v & 0x8000 else 0)

                elif op == 0x0B:  # CMP
                    v = (regs[ra] - regs[rb]) & 0xFFFF
                    flags = 1 if v == 0 else (2 if v & 0x8000 else 0)

                elif op == 0x0C:  # JZ
                    if flags & 1:
                        pc = (rb << 8) | imm8

                elif op == 0x05:  # JNZ
                    if not (flags & 1):
                        pc = (rb << 8) | imm8

                elif op == 0x06:  # MOV
                    regs[ra] = regs[rb]

                elif op == 0x03:  # JMP
                    pc = (rb << 8) | imm8

                elif op == 0x19:  # LOADR ra, rb  (ra = mem16[rb])
                    a = regs[rb]
                    regs[ra] = (mem[a] << 8) | mem[a + 1]

                elif op == 0x1B:  # LOADB ra, rb
                    regs[ra] = mem[regs[rb]]

                elif op == 0x15:  # GPUW
                    x = regs[ra]
                    y = regs[ra + 1]
                    if x < 320 and y < 240:
                        r = regs[ra + 2]
                        g = regs[ra + 3]
                        b = regs[ra + 4]
                        i = (y * 320 + x) * 3
                        fb[i] = lut[r if r < 32 else 31]
                        fb[i + 1] = lut[g if g < 32 else 31]
                        fb[i + 2] = lut[b if b < 32 else 31]

                elif op == 0x07:  # ADD
                    v = (regs[ra] + regs[rb]) & 0xFFFF
                    regs[ra] = v
                    flags = 1 if v == 0 else (2 if v & 0x8000 else 0)

                elif op == 0x08:  # SUB
                    v = (regs[ra] - regs[rb]) & 0xFFFF
                    regs[ra] = v
                    flags = 1 if v == 0 else (2 if v & 0x8000 else 0)

                elif op == 0x04:  # SUBI
                    v = (regs[ra] - ((rb << 8) | imm8)) & 0xFFFF
                    regs[ra] = v
                    flags = 1 if v == 0 else (2 if v & 0x8000 else 0)

                elif op == 0x17:  # CALL imm16
                    sp = (sp - 2) & 0xFFFF
                    mem[sp] = pc >> 8  # pc already points at the next instruction
                    mem[sp + 1] = pc & 0xFF
                    pc = (rb << 8) | imm8

                elif op == 0x18:  # RET
                    pc = (mem[sp] << 8) | mem[sp + 1]
                    sp = (sp + 2) & 0xFFFF

                elif op == 0x13:  # PUSH
                    v = regs[ra]
                    sp = (sp - 2) & 0xFFFF
                    mem[sp] = v >> 8
                    mem[sp + 1] = v & 0xFF

                elif op == 0x14:  # POP
                    regs[ra] = (mem[sp] << 8) | mem[sp + 1]
                    sp = (sp + 2) & 0xFFFF

                elif op == 0x1A:  # STORER ra, rb (mem16[ra] = rb)
                    a = regs[ra]
                    v = regs[rb]
                    mem[a] = v >> 8
                    mem[a + 1] = v & 0xFF

                elif op == 0x1C:  # STOREB ra, rb
                    mem[regs[ra]] = regs[rb] & 0xFF

                elif op == 0x09:  # LOAD
                    a = (rb << 8) | imm8
                    regs[ra] = (mem[a] << 8) | mem[a + 1]

                elif op == 0x0A:  # STORE
                    a = (rb << 8) | imm8
                    v = regs[ra]
                    mem[a] = v >> 8
                    mem[a + 1] = v & 0xFF

                elif op == 0x0D:  # AND
                    v = regs[ra] & regs[rb]
                    regs[ra] = v
                    flags = 1 if v == 0 else (2 if v & 0x8000 else 0)

                elif op == 0x0E:  # OR
                    v = regs[ra] | regs[rb]
                    regs[ra] = v
                    flags = 1 if v == 0 else (2 if v & 0x8000 else 0)

                elif op == 0x0F:  # XOR
                    v = regs[ra] ^ regs[rb]
                    regs[ra] = v
                    flags = 1 if v == 0 else (2 if v & 0x8000 else 0)

                elif op == 0x10:  # NOT
                    v = (~regs[ra]) & 0xFFFF
                    regs[ra] = v
                    flags = 1 if v == 0 else (2 if v & 0x8000 else 0)

                elif op == 0x11:  # SHL
                    v = (regs[ra] << 1) & 0xFFFF
                    regs[ra] = v
                    flags = 1 if v == 0 else (2 if v & 0x8000 else 0)

                elif op == 0x12:  # SHR
                    v = regs[ra] >> 1
                    regs[ra] = v
                    flags = 1 if v == 0 else (2 if v & 0x8000 else 0)

                elif op == 0x1D:  # JMPR ra (pc = ra)
                    pc = regs[ra]

                elif op == 0x00:  # NOP
                    pass

                elif op == 0x16:  # DEB
                    dump = ", ".join(f"R{i}:{r}" for i, r in enumerate(regs))
                    print(f"REG DUMP {self.deb_ind}:\n{dump}")
                    self.deb_ind += 1

                elif op == 0x1E:  # WIPE
                    r = lut[max(0, min(31, regs[ra]))]
                    g = lut[max(0, min(31, regs[ra + 1]))]
                    b = lut[max(0, min(31, regs[ra + 2]))]
                    fb[:] = bytes((r, g, b)) * (320 * 240)

                elif op == 0x20:  # BLIT
                    self.fb_real[:] = fb

                elif op == 0xFF:  # HLT
                    self.halted = True
                    break

                else:
                    raise RuntimeError(f"Invalid opcode {op:#04x} at {pc - 4:#06x}")
        finally:
            self.pc = pc
            self.sp = sp
            self.flags = flags

    def load_abin(self, filename, address=0):
        instructions = []

        with open(filename, "r") as file:
            for line_num, line in enumerate(file, 1):
                line = line.strip()

                if not line:
                    continue

                parts = line.split("|")

                try:
                    op, ra, rb, imm = (
                        int(part.strip(), 0) for part in parts
                    )
                except ValueError:
                    raise ValueError(f"Invalid number on line {line_num}: {line}")

                instructions.append((op, ra, rb, imm))

        self.load_program(instructions, address)

    def run(self, max_steps=inf):
        steps = 0

        while not self.halted:
            if steps >= max_steps:
                raise RuntimeError("Execution limit reached")

            self.step()
            steps += 1


# cpu = CPU()
