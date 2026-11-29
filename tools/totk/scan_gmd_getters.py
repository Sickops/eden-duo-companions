"""Scan the GameDataMgr getter region of TOTK 1.0.0 main and list, per function,
the ChangeableDataStore table offsets (add xN, x0, #imm / ldr [x0,#imm]) and entry
strides (mov wN,#imm) it uses."""
import re
from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM

data = open("totk_extracted/main_1.0.0.bin", "rb").read()
md = Cs(CS_ARCH_ARM64, CS_MODE_ARM)

START, END = 0x0b04000, 0x0b16000
funcs = []
cur = None
for ins in md.disasm(data[START:END], START):
    if ins.mnemonic == "stp" and "x29, x30" in ins.op_str and "]!" in ins.op_str:
        cur = {"addr": ins.address, "tables": set(), "movs": set(), "loads": []}
        funcs.append(cur)
    if cur is None:
        continue
    m = re.match(r"x\d+, x0, #(0x[0-9a-f]+)$", ins.op_str)
    if ins.mnemonic == "add" and m:
        v = int(m.group(1), 16)
        if 0x80 <= v <= 0xb00:
            cur["tables"].add(v)
    m = re.match(r"[wx]\d+, \[x0, #(0x[0-9a-f]+)\]", ins.op_str)
    if ins.mnemonic in ("ldr", "ldrb") and m:
        v = int(m.group(1), 16)
        if 0x80 <= v <= 0xb00:
            cur["tables"].add(v)
    m = re.match(r"w\d+, #(0x[0-9a-f]+)$", ins.op_str)
    if ins.mnemonic == "mov" and m:
        v = int(m.group(1), 16)
        if 4 <= v <= 0x200:
            cur["movs"].add(v)
    m = re.match(r"([wxsdq])\d+, \[x\d+, #(0x[0-9a-f]+)\]", ins.op_str)
    if ins.mnemonic in ("ldr", "ldrsw", "ldp") and m:
        v = int(m.group(2), 16)
        if 0x10 <= v <= 0x90:
            cur["loads"].append(f"{m.group(1)}+{v:#x}")

for f in funcs:
    if f["tables"]:
        print(f"{f['addr']:#09x} tables={sorted(hex(t) for t in f['tables'])} "
              f"movs={sorted(hex(m) for m in f['movs'])} loads={sorted(set(f['loads']))[:14]}")
