"""
Disassembles the scalar paths of sub_840f10 (Int getter at 0x0841180..0x0841400)
and sub_db0658 (Float getter at 0x0db0658..0x0db0800), plus sub_820560 (IntArray getter scalar/array path)!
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

    dump_range(d100, 0x0841180, 110, "sub_840f10 part 2 (0x0841180..0x0841338)")
    dump_range(d100, 0x0db0658, 80, "sub_db0658 (Float getter - Stamina/Energy)")
    dump_range(d100, 0x0820550, 90, "sub_8202b0 part 2 (IntArray getter - Weapon.Life)")

if __name__ == "__main__":
    main()
