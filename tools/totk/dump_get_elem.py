import sys
sys.path.insert(0, r"eden-duo-companions/tools/totk")
from disasm_totk_structs import dump_range

with open("totk_extracted/main_1.0.0.bin", "rb") as f:
    data = f.read()

# Search callers of Enum getters in main_1.0.0.bin
# Let's search for a known Enum hash, e.g., 0x22c6530a or the hash of Step_AisyaRescue (0x57eb0efb or murmur3)
import struct
from inspect_gamedata_struct import murmur3_32
h = murmur3_32(b"Step_AisyaRescue")
print(f"Hash of Step_AisyaRescue: 0x{h:08x}")

# Let's search for ability hash: 0xf6e7eacd
h_ability = 0xf6e7eacd
print(f"Hash of Ability: 0x{h_ability:08x}")
# Lower 16 = 0xeacd, upper 16 = 0xf6e7
# movz wN, #0xeacd (0x529d59a0 + Rd)
# movk wN, #0xf6e7, lsl #16 (0x72bfdce0 + Rd)
for i in range(0, len(data) - 8, 4):
    w1, w2 = struct.unpack("<II", data[i:i+8])
    if (w1 & 0xffe00000) == 0x52800000 and (w2 & 0xffe00000) == 0x72800000:
        val = ((w1 >> 5) & 0xffff) | (((w2 >> 5) & 0xffff) << 16)
        if val == h_ability:
            print(f"Found ability hash load at 0x{i:08x}!")
            dump_range(data, i - 16, 12, "Ability hash load")



