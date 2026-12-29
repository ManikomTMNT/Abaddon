import re
import sys
import os

INSTRUCTIONS = {
    "MOV":  {"args": 2, "swap": False}, 
    "ADD":  {"args": 2, "swap": False},
    "SUB":  {"args": 2, "swap": False},
    "CMP":  {"args": 2, "swap": False},
    "MUL":  {"args": 2, "swap": False},
    "NOT":  {"args": 1, "swap": False},
    "SHL":  {"args": 1, "swap": False},
    "SHR":  {"args": 1, "swap": False},
    "PUSH": {"args": 1, "swap": False},
    "POP":  {"args": 1, "swap": False},
}

lev_in = []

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


levelsdeep = 0

def compile_line(line):
    global levelsdeep
    line = line.strip()

    if not line:
        return ""

    # like r0 = r1 => smth
    match = re.fullmatch(r"(R\d+)\s*=\s*(R\d+)\s*=>\s*(.+)", line, re.I)
    if match:
        return f"CMP {check_reg(match[1])}, {check_reg(match[2])}\nJZ {match[3]}"

    # like r0 = 10
    match = re.fullmatch(r"(R\d+)\s*=\s*(-?\d+)", line, re.I)
    if match:
        return f"MOVI {check_reg(match[1])}, {match[2]}"

    # like r0 = r5
    match = re.fullmatch(r"(R\d+)\s*=\s*(R\d+)", line, re.I)
    if match:
        return f"MOV {check_reg(match[1])}, {check_reg(match[2])}"

    # like r0 = [r5]
    match = re.fullmatch(r"(R\d+)\s*=\s*\[(R\d+)\]", line, re.I)
    if match:
        return f"LOADR {check_reg(match[1])}, {check_reg(match[2])}"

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

    # actual instructions

    match = re.fullmatch(r"([A-Za-z]+)\s*\((.*)\)", line)

    if match:
        mnemonic = match[1].upper()
        args = [x.strip() for x in match[2].split(",")]

        if mnemonic not in INSTRUCTIONS:
            raise ValueError(f"Unknown instruction: {mnemonic}")

        info = INSTRUCTIONS[mnemonic]

        if len(args) != info["args"]:
            raise ValueError(f"{mnemonic}: expected {info['args']} arguments")

        for arg in args:
            if arg.upper().startswith("R"):
                check_reg(arg)

        if info["swap"]:
            args.reverse()

        return f"{mnemonic} {', '.join(args)}"

    raise ValueError(f"Unknown syntax: {line}")


def compile_file(filename):
    with open(filename, "r") as f:
        lines = f.readlines()

    output = []

    for line in lines:
        output.append(compile_line(line))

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