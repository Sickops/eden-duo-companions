import sys, os
sys.path.insert(0, r"d:\Projet IA\Gemini\Mod dual screen zelda totk\eden-duo-companions\tools\totk")
from disasm_totk_structs import disasm_arm64
import struct

with open(r"d:\Projet IA\Gemini\Mod dual screen zelda totk\totk_extracted\main_1.0.0.bin", "rb") as f:
    d = f.read()

# Let's inspect ChangeableDataStore constructor or initialization around 0x081f000 .. 0x0823000
# Look for where slots (0x60 stride) are initialized!
text_end = 0x3600000
u32s = struct.unpack_from(f"<{text_end // 4}I", d, 0)

# Search for LDR/STR [X0, #imm] where imm in range 0..0xd00
# and print what is stored or checked
for slot_idx in range(25):
    base = slot_idx * 0x60
    # Search for functions referencing [X0, #base + 0x20]
    refs = []
    for i in range(len(u32s)):
        insn = u32s[i]
        # LDR Xd, [X0, #(base + 0x20)]
        if (insn & 0xFFC003E0) == 0xF9400000:
            imm = ((insn >> 10) & 0xFFF) * 8
            if imm == base + 0x20:
                refs.append(i * 4)
    if refs:
        print(f"Slot {slot_idx} (base=0x{base:03x}): {len(refs)} refs, first PC=0x{refs[0]:07x}")
