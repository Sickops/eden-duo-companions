"""
Disassembles the rest of sub_840f10 (Int getter) and sub_8202b0 (IntArray getter),
and finds Float getter (Stamina/Energy) and String64 getter!
"""
import os
import sys
import struct

sys.path.insert(0, r"d:\Projet IA\Gemini\Mod dual screen zelda totk\eden-duo-companions\tools\totk")
from extract_exefs import OUT_DIR
from disasm_totk_structs import dump_range

def main():
    with open(os.path.join(OUT_DIR, "main_1.0.0.bin"), "rb") as bf:
        d100 = bf.read()

    dump_range(d100, 0x0841070, 70, "sub_840f10 continuation (Int getter)")
    dump_range(d100, 0x0820410, 85, "sub_8202b0 continuation (IntArray getter)")

    # Also check where Field.Stamina (0x1372cb24) and Field.Energy (0xa124d842) were found in steps/798/output.txt!
    # Let's search steps/798/output.txt or scan for 0x1372cb24 and 0xa124d842
    u32s = struct.unpack_from(f"<{0x3600000 // 4}I", d100, 0)
    for target_h, label in [(0x1372CB24, "Field.Stamina (Float)"), (0xA124D842, "Field.Energy (Float)")]:
        lo = target_h & 0xFFFF
        hi = (target_h >> 16) & 0xFFFF
        for i in range(len(u32s) - 4):
            insn = u32s[i]
            if (insn & 0xFFE00000) == 0x52800000 and ((insn >> 5) & 0xFFFF) == lo:
                rd = insn & 0x1F
                for j in range(1, 5):
                    insn2 = u32s[i + j]
                    if (insn2 & 0xFFE0001F) == (0x72A00000 | rd) and ((insn2 >> 5) & 0xFFFF) == hi:
                        pc = i * 4
                        dump_range(d100, max(0, pc - 12), 25, f"{label} at 0x{pc:07x}")
                        break

if __name__ == "__main__":
    main()
