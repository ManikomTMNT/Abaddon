
import os
import re
import sys

OPCODES = {
    "NOP":  0x00,
    "MOVI": 0x01,
    "ADDI": 0x02,
    "JMP":  0x03,
    "SUBI": 0x04,
    "JNZ":  0x05,
    "MOV":  0x06,
    "ADD":  0x07,
    "SUB":  0x08,
    "LOAD": 0x09,
    "STORE":0x0A,
    "CMP":  0x0B,
    "JZ":   0x0C,
    "AND":  0x0D,
    "OR":   0x0E,
    "XOR":  0x0F,
    "NOT":  0x10,
    "SHL":  0x11,
    "SHR":  0x12,
    "PUSH": 0x13,
    "POP":  0x14,
    "GPUW": 0x15,
    "DEB":  0x16,
    "CALL":   0x17,
    "RET":    0x18,
    "LOADR":  0x19,
    "STORER": 0x1A,
    "LOADB":  0x1B,
    "STOREB": 0x1C,
    "JMPR":   0x1D,
    "GPUWIPE": 0x1E, #im a cheater
    "SPLIT16": 0x1F,
    "HLT":    0xFF,
    "BLIT":    0x20,
    "MUL":    0x21,
    "JG":    0x22,
    "JL":    0x23,
    ".WORD":    0x2763,
    ".ASCII": 0x2764,
}


def strip_comment(line):
    in_quotes = False
    for i, ch in enumerate(line):
        if ch == '"':
            in_quotes = not in_quotes
        elif ch == "#" and not in_quotes:
            return line[:i].strip()
    return line.strip()

def expand_ascii(line):
    match = re.match(r'^\.ASCII\s+"(.*)"$', line, re.IGNORECASE)
    if not match:
        raise ValueError('Expected .ASCII "text"')

    text = bytes(match.group(1), "utf-8").decode("unicode_escape")
    raw = text.encode("ascii") + b"\x00"

    while len(raw) % 4 != 0:
        raw += b"\x00"

    return [(raw[i], raw[i + 1], raw[i + 2], raw[i + 3]) for i in range(0, len(raw), 4)]


def parse_register(value):
    value = value.strip().upper()

    if not re.fullmatch(r"R\d+", value):
        raise ValueError(f"Invalid register: {value}")

    reg = int(value[1:])

    if not 0 <= reg <= 15:
        raise ValueError(f"Register out of range: {value}")

    return reg


def parse_number(value, defines=None):
    value = value.strip()

    if defines and value in defines:
        return defines[value]

    return int(value, 0)

def preprocess(filename, defines=None, included=None, seen=None):
    if defines is None:
        defines = {}

    if included is None:
        included = []

    if seen is None:
        seen = set()

    filename = os.path.abspath(filename)

    if filename in included:
        raise ValueError(f"Recursive #snatch: {filename}")

    if filename in seen: #already smwhere else
        return [], defines

    seen.add(filename)
    included = included + [filename]

    output = []

    with open(filename, "r") as f:
        lines = f.readlines()

    for line_num, line in enumerate(lines, 1):
        stripped = line.strip()

        if not stripped:
            output.append(line)
            continue

        # #define NAME
        if stripped.startswith("#define"):
            parts = stripped.split(None, 2)

            if len(parts) != 3:
                raise ValueError(
                    f"{filename}:{line_num}: "
                    "Expected #define NAME value"
                )

            _, name, value = parts

            if not re.fullmatch(r"[A-Za-z_]\w*", name):
                raise ValueError(
                    f"{filename}:{line_num}: Invalid constant name"
                )

            if name in defines:
                raise ValueError(
                    f"{filename}:{line_num}: "
                    f"Constant already defined: {name}"
                )

            try:
                defines[name] = int(value, 0)
            except ValueError:
                raise ValueError(
                    f"{filename}:{line_num}: Invalid constant value"
                )

            continue

        # #snatch filename
        if stripped.startswith("#snatch"):
            parts = stripped.split(None, 1)

            if len(parts) != 2:
                raise ValueError(f"{filename}:{line_num}: "
                                    "Expected #snatch filename")

            include_name = parts[1].strip().strip('"')

            include_path = os.path.join(
                os.path.dirname(filename),
                include_name
            )

            included_lines, defines = preprocess(
                include_path,
                defines,
                included,
                seen
            )

            output.extend(included_lines)

            continue

        output.append(line)

    return output, defines


def assemble(filename):
    lines, defines = preprocess(filename)

    labels = {}
    instructions = []

    # label finder
    for line_num, line in enumerate(lines, 1):
        line = strip_comment(line)

        if not line:
            continue

        if ":" in line:
            label, rest = line.split(":", 1)
            label = label.strip()

            if not re.fullmatch(r"[A-Za-z_]\w*", label):
                raise ValueError(f"Invalid label on line {line_num}: {label}")

            if label in labels:
                raise ValueError(f"Duplicate label on line {line_num}: {label}")

            labels[label] = len(instructions) * 4
            line = rest.strip()

            if not line:
                continue

        if line.upper().startswith(".ASCII"):
            for chunk in expand_ascii(line):
                instructions.append((line_num, chunk))
        else:
            instructions.append((line_num, line))

    output = []

    # assemle
    for line_num, line in instructions:
        if isinstance(line, tuple):
            output.append(line)
            continue

        try:
            parts = line.replace(",", " ").split()

            mnemonic = parts[0].upper()
            args = parts[1:]

            if mnemonic not in OPCODES:
                raise ValueError(f"Unknown instruction: {mnemonic}")

            op = OPCODES[mnemonic]
            ra = 0
            rb = 0
            imm = 0

            if mnemonic in ("NOP", "HLT", "RET", "BLIT"):
                if args:
                    raise ValueError("Instruction takes no arguments")

            elif mnemonic in ("MOVI", "ADDI", "SUBI"):
                if len(args) != 2:
                    raise ValueError("Expected register, immediate")

                ra = parse_register(args[0])
                value = labels.get(args[1], defines.get(args[1]))

                if value is None:
                    value = parse_number(args[1], defines)

                if not -0x8000 <= value <= 0xFFFF:
                    raise ValueError("Immediate must be -32768..65535")

                value &= 0xFFFF
                rb = (value >> 8) & 0xFF
                imm = value & 0xFF

            elif mnemonic in ("JMP", "JNZ", "JZ", "JG", "JL", "CALL"):
                if len(args) != 1:
                    raise ValueError("Expected address or label")

                value = labels.get(args[0], defines.get(args[0]))

                if value is None:
                    value = parse_number(args[0], defines)

                if not 0 <= value <= 0xFFFF:
                    raise ValueError("Address must be 0-65535")

                rb = (value >> 8) & 0xFF
                imm = value & 0xFF

            elif mnemonic in ("MOV", "ADD", "SUB", "CMP", "MUL",
                              "AND", "OR", "XOR", "LOADR", "STORER", "LOADB", "STOREB", "SPLIT16"):
                if len(args) != 2:
                    raise ValueError("Expected two registers")

                ra = parse_register(args[0])
                rb = parse_register(args[1])

            elif mnemonic in ("LOAD", "STORE"):
                if len(args) != 2:
                    raise ValueError("Expected register, address")

                ra = parse_register(args[0])
                value = parse_number(args[1], defines)

                if not 0 <= value <= 0xFFFF:
                    raise ValueError("Address must be 0-65535")

                rb = (value >> 8) & 0xFF
                imm = value & 0xFF

            elif mnemonic in ("NOT", "SHL", "SHR", "PUSH", "POP", "JMPR"):
                if len(args) != 1:
                    raise ValueError("Expected one register")

                ra = parse_register(args[0])

            elif mnemonic in ("GPUW", "GPUWIPE"):
                if len(args) != 1:
                    raise ValueError("Expected starting register")

                ra = parse_register(args[0])

            elif mnemonic == ".WORD":
                if len(args) != 2:
                    raise ValueError("Expected two 16bit values")
                hi = labels.get(args[0], defines.get(args[0]))
                if hi is None:
                    hi = parse_number(args[0], defines)
                lo = labels.get(args[1], defines.get(args[1]))
                if lo is None:
                    lo = parse_number(args[1], defines)
                op, ra = (hi >> 8) & 0xFF, hi & 0xFF
                rb, imm = (lo >> 8) & 0xFF, lo & 0xFF


            output.append((op, ra, rb, imm))

        except Exception as e:
            raise ValueError(f"Line {line_num}: {e}")

    return output


def save_abin(instructions, filename):
    with open(filename, "w") as f:
        f.writelines(f"0x{op:02X}|0x{ra:02X}|0x{rb:02X}|0x{imm:02X}\n" for op, ra, rb, imm in instructions)


def main():
    if len(sys.argv) != 2:
        print("Usage: python assembler.py program.aasm")
        sys.exit(1)

    source = sys.argv[1]

    if not source.endswith(".aasm"):
        print("Input file must have .aasm extension")
        sys.exit(1)

    output = source[:-5] + ".abin"

    # try:
    instructions = assemble(source)
    save_abin(instructions, output)

    print(f"Assembled {len(instructions)} instructions")
    print(f"Output: {output}")

    # except Exception as e:
    #     print(f"Assembler error: {e}")
    #     sys.exit(1)


if __name__ == "__main__":
    main()
