import struct

with open('totk_extracted/main_1.0.0.bin', 'rb') as f:
    bin_data = f.read()

# Let's search for kHashEquipWeaponName (0x7b2b5333) in .text
target_h = 0x7B2B5333
imm_lo = target_h & 0xFFFF # 0x5333
imm_hi = (target_h >> 16) & 0xFFFF # 0x7b2b

text_end = 0x3000000
u32s = struct.unpack_from(f"<{text_end // 4}I", data, 0)

sys_path = r'eden-duo-companions/tools/totk'
import sys; sys.path.insert(0, sys_path)
from find_mgr_xrefs import disasm_arm64

for i in range(len(u32s) - 4):
    insn = u32s[i]
    if (insn & 0xFFE00000) == 0x52800000:
        if ((insn >> 5) & 0xFFFF) == imm_lo:
            rd = insn & 0x1F
            next_insn = u32s[i + 1]
            if (next_insn & 0xFFE00000) == 0x72A00000:
                if ((next_insn >> 5) & 0xFFFF) == imm_hi and (next_insn & 0x1F) == rd:
                    pc = i * 4
                    print(f"Match EquipWeaponName at 0x{pc:07x}")
                    for k in range(-2, 10):
                        pk = (i + k) * 4
                        print(f"   0x{pk:07x}: {disasm_arm64(u32s[i+k], pk)}")
                    print('-'*50)
