import struct, collections
from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM
data = open("totk_extracted/main_1.0.0.bin", "rb").read()
words = struct.unpack(f"<{len(data)//4}I", data[: len(data) // 4 * 4])
md = Cs(CS_ARCH_ARM64, CS_MODE_ARM)

def ldr_x(off):  # ldr xT, [x0, #off]
    return lambda w: (w & 0xFFFFFFE0) == (0xF9400000 | ((off // 8) << 10) | (0 << 5))
def ldr_w(off):
    return lambda w: (w & 0xFFFFFFE0) == (0xB9400000 | ((off // 4) << 10) | (0 << 5))

TABLES = {"Bool": 0x08, "Int": 0xC8, "Float": 0x188, "Enum": 0x248, "Vector3": 0x3C8, "String64": 0x608}
for name, base in TABLES.items():
    fb, fc = ldr_x(base + 0x18), ldr_w(base + 0x24)
    patterns = collections.Counter()
    sample = None
    for i, w in enumerate(words):
        if fb(w) and any(fc(words[j]) for j in range(i + 1, min(i + 4, len(words)))):
            code = data[i * 4: i * 4 + 40 * 4]
            sig = []
            for ins in md.disasm(code, i * 4):
                if ins.mnemonic in ("mov",) and "#0x" in ins.op_str:
                    sig.append(ins.mnemonic + " " + ins.op_str.split(", ")[1])
                if ins.mnemonic in ("smaddl", "umaddl", "madd"):
                    sig.append(ins.mnemonic)
                if ins.mnemonic in ("ldr", "ldrb", "ldp", "ldrsw") and "[x8, #" in ins.op_str:
                    sig.append(ins.mnemonic + " " + ins.op_str.split(", ", 1)[1])
                if ins.mnemonic == "ret":
                    break
            patterns[" | ".join(sig[:6])] += 1
    print(f"== {name} @ds+{base:#x}")
    for s, c in patterns.most_common(3):
        print(f"   x{c}: {s}")
