import re
import sys
import os

INSTRUCTIONS = {
    # stack 'n flow
    "NOP":    {"args": 0, "swap": False},
    "JMP":    {"args": 1, "swap": False},
    "JMPR":   {"args": 1, "swap": False},
    "JZ":     {"args": 1, "swap": False},
    "JNZ":    {"args": 1, "swap": False},
    "JG":     {"args": 1, "swap": False},
    "JL":     {"args": 1, "swap": False},
    "CALL":   {"args": 1, "swap": False},
    "RET":    {"args": 0, "swap": False},
    "PUSH":   {"args": 1, "swap": False},
    "POP":    {"args": 1, "swap": False},
    "HLT":    {"args": 0, "swap": False},

    # data mvmt & co.
    "MOVI":   {"args": 2, "swap": False},
    "MOV":    {"args": 2, "swap": False},
    "LOAD":   {"args": 2, "swap": False},
    "STORE":  {"args": 2, "swap": False},
    "LOADR":  {"args": 2, "swap": False},
    "STORER": {"args": 2, "swap": False},
    "LOADB":  {"args": 2, "swap": False},
    "STOREB": {"args": 2, "swap": False},

    # logic!
    "ADDI":   {"args": 2, "swap": False},
    "SUBI":   {"args": 2, "swap": False},
    "ADD":    {"args": 2, "swap": False},
    "SUB":    {"args": 2, "swap": False},
    "CMP":    {"args": 2, "swap": False},
    "MUL":    {"args": 2, "swap": False},
    "AND":    {"args": 2, "swap": False},
    "OR":     {"args": 2, "swap": False},
    "XOR":    {"args": 2, "swap": False},
    "NOT":    {"args": 1, "swap": False},
    "SHL":    {"args": 1, "swap": False},
    "SHR":    {"args": 1, "swap": False},

    # other crap
    "GPUW":   {"args": 1, "swap": False},
    "WIPE":   {"args": 1, "swap": False},
    "BLIT":   {"args": 0, "swap": False},
    "DEB":    {"args": 0, "swap": False},
}

lev_in = []

def preprocess(lines):
    lines = [
        line.split("#", 1)[0]
        for line in lines
    ]

    consts = {}
    rest = []

    for num, line in enumerate(lines, 1):
        if not re.match(r"\s*const\b", line):
            rest.append(line)
            continue

        match = re.fullmatch(r"\s*const\s+([A-Za-z_]\w*)\s*=\s*(\S+)\s*", line)
        if not match:
            raise ValueError(f"line {num}:syntax error: expected 'const name = value'")

        name, value = match[1], match[2]
        if name in consts or re.fullmatch(r"R\d+", name, re.I):
            raise ValueError(f"line {num}: wrong or duplicate name '{name}'")

        value = consts.get(value, value)  # so that i can have like const this = that

        if re.fullmatch(r"R\d+", value, re.I):
            consts[name] = check_reg(value)
        else:
            try:
                consts[name] = str(int(value, 0))  # hex becomes decimal
            except ValueError:
                raise ValueError(f"line {num}: '{value}' is not a number")

        rest.append("") # kep line numbers lined up

    # whole words only so like if a word is part of another word
    return [
        re.sub(r"\b\w+\b", lambda m: consts.get(m[0], m[0]), line)
        for line in rest
    ]

def check_reg(reg_str):
    if not re.fullmatch(r"R\d+", reg_str, re.I):
        print(f"error: invalid register '{reg_str}'")
        sys.exit(1)

    reg = int(reg_str[1:])

    if not 0 <= reg <= 15:
        print(f"erorr: reg out of range '{reg_str}'")
        sys.exit(1)

    return reg_str

def scope_error(type, opt=""):
    if type == 0:
        print("Error: an 'end' keyword is missing!")
    if type == 1:
        print(f"Error: wrong 'end' keyword: {opt}")
    sys.exit(1)

JUMPS = {
    "=":  ["JZ"],
    "==": ["JZ"],
    "!=": ["JNZ"],
    ">":  ["JG"],
    "<":  ["JL"],
}

levelsdeep = 0
save_regs = []
VALUE_RE = r"(?:-?(?:0[xX][0-9a-fA-F]+|0[bB][01]+|0[oO][0-7]+|\d+)|[A-Za-z_]\w*)"

def resolve_value(value, labels=None):
    try:
        return str(int(value, 0))
    except ValueError:
        pass

    if labels and value in labels:
        return str(labels[value])

    return value


def check_value(value, labels=None):
    resolved = resolve_value(value, labels)

    if not re.fullmatch(r"-?\d+", resolved):
        raise ValueError(f"unknown value '{value}'")

    return resolved

LIST = r"\w+(?:\s*,\s*\w+)*"
def compile_line(line, labels=None):
    global levelsdeep, save_regs
    line = line.strip()

    if not line:
        return ""

    match = re.fullmatch(
        rf"(R\d+)\s*(\+=|-=|<<=|>>=)\s*({VALUE_RE})",
        line,
        re.I
    )

    if match:
        reg, op, value = match.groups()
        reg = check_reg(reg)

        if op in ("<<=", ">>="):
            count = int(check_value(value, labels))
            name = "SHL" if op == "<<=" else "SHR"
            return "\n".join([f"{name} {reg}"] * count)

        name = "ADD" if op == "+=" else "SUB"

        if re.fullmatch(r"R\d+", value, re.I):
            return f"{name} {reg}, {check_reg(value)}"

        return f"{name}I {reg}, {check_value(value, labels)}"
    
    # like r0 == r1 => yeah |=> nah
    match = re.fullmatch(
        r"(R\d+)\s*(==|!=|=|<|>)\s*(R\d+)"  # condition
        r"\s*=>\s*(\w+)" # then
        r"(?:\s*\|=>\s*(\w+))?", # else (optioal!)
        line, re.I)
    if match:
        left, op, right, then, other = match.groups()

        out = [f"CMP {check_reg(left)}, {check_reg(right)}"]

        out += [f"{jump} {then}" for jump in JUMPS[op]]

        if other:
            out.append(f"JMP {other}") #if not

        return "\n".join(out)

    # like r0 = 10 or r0 = r5
    match = re.fullmatch(
        rf"(R\d+)\s*=\s*({VALUE_RE})",
        line,
        re.I
    )

    if match:
        dest, value = match.groups()
        dest = check_reg(dest)

        if re.fullmatch(r"R\d+", value, re.I):
            return f"MOV {dest}, {check_reg(value)}"

        value = check_value(value, labels)
        return f"MOVI {dest}, {value}"

    # like r0 = [r5]
    match = re.fullmatch(r"(R\d+)\s*=\s*\[(R\d+)\]", line, re.I)
    if match:
        return f"LOADR {check_reg(match[1])}, {check_reg(match[2])}"

    # like [r0] = r3
    match = re.fullmatch(r"\[(R\d+)\]\s*=\s*(R\d+)", line, re.I)
    if match:
        return f"STORER {check_reg(match[1])}, {check_reg(match[2])}"

    # like "label labelname"
    match = re.fullmatch(r"label\s+(.*?)\s*", line, re.I)
    if match:
        levelsdeep += 1
        lev_in.append("lbl")
        return f"{(match[1])}:"

    # like "endlabel"
    match = re.fullmatch(r"endlabel", line, re.I)
    if match:
        if not lev_in or lev_in.pop() != "lbl":
            scope_error(1)
        levelsdeep -= 1
        return ""

    # like save (this, that, those)
    match = re.fullmatch(rf"save(?:\s+|\s*\()\s*({LIST})\s*\)?", line, re.I)
    if match:
        save_regs = [check_reg(r.strip()) for r in match[1].split(",")]
        lev_in.append("save")
        levelsdeep += 1
        s = ""
        for r in save_regs:
            s += f"PUSH {r}\n"
        return s
    
    match = re.fullmatch(r"endsave", line, re.I)
    if match:
        if not lev_in or lev_in.pop() != "save":
            scope_error(1)
        
        levelsdeep -= 1
        s = ""
        for r in reversed(save_regs):
            s += f"POP {r}\n"
        return s

    # actual instructions
    match = re.fullmatch(r"([A-Za-z]+)\s*\((.*)\)", line)

    if match:
        mnemonic = match[1].upper()
        raw_args = match[2].strip()
        args = []

        if raw_args:
            args = [x.strip() for x in match[2].split(",")]

        if mnemonic not in INSTRUCTIONS:
            raise ValueError(f"Unknown instruction: {mnemonic}")

        info = INSTRUCTIONS[mnemonic]

        if len(args) != info["args"]:
            raise ValueError(f"{mnemonic}: expected {info['args']} arguments")

        for i, arg in enumerate(args):
            if re.fullmatch(
                r"-?(?:0x[0-9a-f]+|0b[01]+|0o[0-7]+|\d+)",
                arg,
                re.I
            ): #er, hex?
                args[i] = str(int(arg, 0))

            if args[i].upper().startswith("R"):
                check_reg(args[i])

        if info["swap"]:
            args.reverse()

        return f"{mnemonic}" if not args else f"{mnemonic} {', '.join(args)}"

    raise ValueError(f"Unknown syntax: {line}")


def compile_file(filename):
    with open(filename, "r") as f:
        lines = f.readlines()

    lines = preprocess(lines)
    # pre register laels
    labels = {}

    for line in lines:
        match = re.fullmatch(r"\s*label\s+(\w+)\s*", line, re.I)

        if match:
            name = match[1]

            if name in labels:
                raise ValueError(f"duplicate label '{name}'")

            labels[name] = 0

    # get TRUE label addresses
    address = 0

    for num, line in enumerate(lines, 1):
        line = line.strip()

        if not line:
            continue

        match = re.fullmatch(r"label\s+(\w+)", line, re.I)

        if match:
            labels[match[1]] = address

        elif re.fullmatch(r"endlabel", line, re.I):
            continue

        else:
            try:
                generated = compile_line(line, labels)
                address += 4 * len(generated.splitlines())
            except Exception as e:
                raise ValueError(f"line {num}: {e}")

    # cpmopile!
    output = []

    for num, line in enumerate(lines, 1):
        try:
            output.append(compile_line(line, labels))
        except Exception as e:
            raise ValueError(f"line {num}: {e}")

    return output


def main():
    if len(sys.argv) != 2:
        print("Usage: python3 hla.py program.hla")
        return

    source = sys.argv[1]
    output = compile_file(source)

    if levelsdeep != 0:
        scope_error(0)

    output_file = os.path.splitext(source)[0] + ".aasm"

    with open(output_file, "w") as f:
        f.write("\n".join(output))

    print(f"Compiled to {output_file}")


if __name__ == "__main__":
    main()