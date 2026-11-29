import sys
sys.path.insert(0, r"eden-duo-companions/tools/totk")
from disasm_totk_structs import dump_range

with open("totk_extracted/main_1.0.0.bin", "rb") as f:
    data = f.read()

# Search xrefs to sub_b0de74
import struct

target = 0x0b0de74
bl_instrs = []
for i in range(0, len(data), 4):
    w = struct.unpack("<I", data[i:i+4])[0]
    # BL opcode is 0x94000000 (bits 31..26 = 001001)
    if (w & 0xFC000000) == 0x94000000:
        imm26 = w & 0x03FFFFFF
        if imm26 & 0x02000000:
            imm26 -= 0x04000000
        dest = i + (imm26 * 4)
        if dest == target:
            bl_instrs.append(i)

print(f"Found {len(bl_instrs)} calls to sub_b0de74:")
for caller in bl_instrs[:10]:
    print(f"  Caller at 0x{caller:08x}")
    dump_range(data, caller - 32, 12, f"Caller at 0x{caller:08x}")
