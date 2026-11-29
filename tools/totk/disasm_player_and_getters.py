"""
Disassembles:
1. 0x1f571c0..0x1f57320 (Live Player actor + PlayerStatus.CurrentPos!)
2. 0x0de5ce0 (PlayerStatus struct getter)
3. 0x0840f10 (Int getter for MaxLife / CurrentRupee / Life)
4. 0x0bb1fe0 (Vector3 getter for CurrentPos)
5. 0x08202b0 (IntArray getter for Weapon.Life)
6. All Slot getters in ChangeableDataStore (Slots 0, 1, 2, 3, 4, 6, 7, 10, 12, 16, 17, 20, 21, 24, 26, 32)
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

    dump_range(d100, 0x1f571b0, 90, "1.0.0 Live Player + CurrentPos (0x1f571b0)")
    dump_range(d100, 0x0de5ce0, 35, "1.0.0 sub_de5ce0 (PlayerStatus struct lookup)")
    dump_range(d100, 0x0840f10, 65, "1.0.0 sub_840f10 (Int getter - MaxLife, CurrentRupee)")
    dump_range(d100, 0x0bb1fe0, 65, "1.0.0 sub_bb1fe0 (Vector3 getter - CurrentPos)")
    dump_range(d100, 0x08202b0, 65, "1.0.0 sub_8202b0 (IntArray getter - Pouch Life)")

    # Also check the corresponding functions in 1.1.0 and 1.2.0 for 0x1f571f0:
    # From re_totk_binaries.py:
    #   1.0.0: PC=0x1f571f0 -> LDR:0x4557b30, LDR:0x4557b20
    #   1.1.0: PC=0x1fd3814 -> LDR:0x4630cd8, LDR:0x4630cc8
    #   1.2.0: PC=0x1fbcf58 -> LDR:0x461f3f8, LDR:0x461f3e8
    with open(os.path.join(OUT_DIR, "main_1.1.0.bin"), "rb") as bf:
        d110 = bf.read()
    dump_range(d110, 0x1fd37d0, 85, "1.1.0 Live Player + CurrentPos (0x1fd37d0)")

    with open(os.path.join(OUT_DIR, "main_1.2.0.bin"), "rb") as bf:
        d120 = bf.read()
    dump_range(d120, 0x1fbcf10, 85, "1.2.0 Live Player + CurrentPos (0x1fbcf10)")

if __name__ == "__main__":
    main()
