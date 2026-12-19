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
        if self.halted:
            return

        op = self.read8(self.pc)
        ra = self.read8(self.pc + 1)
        rb = self.read8(self.pc + 2)
        imm8 = self.read8(self.pc + 3)

        self.pc = (self.pc + 4) & 0xFFFF

        # merg the last two bytes for 16 bit imm's
        imm16 = (rb << 8) | imm8

        if op == 0x00:  # NOP
            pass

        elif op == 0x01:  # MOVI
            self.registers[ra] = imm16

        elif op == 0x02:  # ADDI
            result = self.registers[ra] + imm16
            self.registers[ra] = result & 0xFFFF
            self.update_flags(result)

        elif op == 0x03:  # JMP
            self.pc = imm16

        elif op == 0x04:  # SUBI
            result = self.registers[ra] - imm16
            self.registers[ra] = result & 0xFFFF
            self.update_flags(result)

        elif op == 0x05:  # JNZ
            if not (self.flags & 1):
                self.pc = imm16

        elif op == 0x06:  # MOV
            self.registers[ra] = self.registers[rb]

        elif op == 0x07:  # ADD
            result = self.registers[ra] + self.registers[rb]
            self.registers[ra] = result & 0xFFFF
            self.update_flags(result)

        elif op == 0x08:  # SUB
            result = self.registers[ra] - self.registers[rb]
            self.registers[ra] = result & 0xFFFF
            self.update_flags(result)

        elif op == 0x09:  # LOAD
            self.registers[ra] = self.read16(imm16)

        elif op == 0x0A:  # STORE
            self.write16(imm16, self.registers[ra])

        elif op == 0x0B:  # CMP
            result = self.registers[ra] - self.registers[rb]
            self.update_flags(result)

        elif op == 0x0C:  # JZ
            if self.flags & 1:
                self.pc = imm16

        elif op == 0x0D:  # AND
            self.registers[ra] &= self.registers[rb]
            self.update_flags(self.registers[ra])

        elif op == 0x0E:  # OR
            self.registers[ra] |= self.registers[rb]
            self.update_flags(self.registers[ra])

        elif op == 0x0F:  # XOR
            self.registers[ra] ^= self.registers[rb]
            self.update_flags(self.registers[ra])

        elif op == 0x10:  # NOT
            self.registers[ra] = (~self.registers[ra]) & 0xFFFF
            self.update_flags(self.registers[ra])

        elif op == 0x11:  # SHL
            self.registers[ra] = (
                self.registers[ra] << 1
            ) & 0xFFFF
            self.update_flags(self.registers[ra])

        elif op == 0x12:  # SHR
            self.registers[ra] >>= 1
            self.update_flags(self.registers[ra])

        elif op == 0x13:  # PUSH
            self.push(self.registers[ra])

        elif op == 0x14:  # POP
            self.registers[ra] = self.pop()

        elif op == 0x15:  # GPUW
            self.gpu_write(
                self.registers[ra], #x
                self.registers[ra + 1],#y
                self.registers[ra + 2], #r
                self.registers[ra + 3], #g
                self.registers[ra + 4] #b
            )

        elif op == 0x16:  # DEB
            regs = ", ".join(f"R{i}:{r}" for i, r in enumerate(self.registers))
            print(f"REG DUMP {self.deb_ind}:\n{regs}")
            self.deb_ind += 1

        elif op == 0x17:  # CALL imm16
            self.push(self.pc) # pc is already pointing to the nxt instruction
            self.pc = imm16

        elif op == 0x18:  # RET
            self.pc = self.pop()

        elif op == 0x19:  # LOADR ra, rb  (ra = mem16[rb])
            self.registers[ra] = self.read16(self.registers[rb])

        elif op == 0x1A:  # STORER ra, rb (mem16[ra] = rb)
            self.write16(self.registers[ra], self.registers[rb])

        elif op == 0x1B:  # LOADB ra, rb
            self.registers[ra] = self.read8(self.registers[rb])

        elif op == 0x1C:  # STOREB ra, rb
            self.write8(self.registers[ra], self.registers[rb])

        elif op == 0x1D:  # JMPR ra (pc = ra)
            self.pc = self.registers[ra]

        elif op == 0x1E:  # WIPE
            lut = self.lut
            r = lut[max(0, min(31, self.registers[ra]))]
            g = lut[max(0, min(31, self.registers[ra + 1]))]
            b = lut[max(0, min(31, self.registers[ra + 2]))]
            self.fb[:] = bytes((r, g, b)) * (320 * 240)

        elif op == 0x1F:  # SPLIT16 ra, rb -> ra = val >> 8, rb = val & 0xFF (from ra)
            val = self.registers[ra]
            self.registers[ra] = (val >> 8) & 0xFF
            self.registers[rb] = val & 0xFF


        elif op == 0xFF:  # HLT
            self.halted = True

        else:
            raise RuntimeError(f"Invalid opcode {op:#04x} at {self.pc - 4:#06x}")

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
