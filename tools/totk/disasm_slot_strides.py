"""
Disassembles the exact entry_sizeof and value_offset for:
- Int (Slot 3: 0x130/0x138/0x140/0x14c) at 0x0841000..0x0841070
- Vector3 (Slot 10: 0x3d0/0x3d8/0x3e0/0x3ec) at 0x0bb20d0..0x0bb2140
- IntArray (at 0x0820350..0x0820430)
- Float, Bool, Enum, String64
And disassembles 0x0fbe850 & 0x06c4828 (Live Player actor world position & rotation at 0x1f57230)!
"""
import os
import sys
import struct

sys.path.insert(0, r"d:\Projet IA\Gemini\Mod dual screen zelda totk\eden-duo-companions\tools\totk")
from extract_exefs import OUT_DIR
from disasm_totk_structs import dump_range, disasm_arm64

def main():
    with open(os.path.join(OUT_DIR, "main_1.0.0.bin"), "rb") as bf:
        d100 = bf.read()

    dump_range(d100, 0x0841000, 40, "Int Table (Slot 3: 0x130/0x138/0x140/0x14c)")
    dump_range(d100, 0x0bb20d0, 35, "Vector3 Table (Slot 10: 0x3d0/0x3d8/0x3e0/0x3ec)")
    dump_range(d100, 0x0820350, 55, "IntArray Table (0x0820350)")

    # Let's also check Slot 0 (0x010/0x018/0x020/0x02c), Slot 2 (0x0d0/0x0d8/0x0e0/0x0ec),
    # Slot 4 (0x190/0x198/0x1a0/0x1ac), Slot 6 (0x250/0x258/0x260/0x26c),
    # Slot 12 (0x490/0x498/0x4a0/0x4ac), Slot 20 (0x790/0x798/0x7a0/0x7ac), Slot 21 (0x7f0/0x7f8/0x800/0x80c)
    dump_range(d100, 0x06a6340, 40, "Slot 0 (0x010/0x018/0x020/0x02c)")
    dump_range(d100, 0x0b90968, 40, "Slot 2 (0x0d0/0x0d8/0x0e0/0x0ec)")
    dump_range(d100, 0x0820f40, 45, "Slot 4 (0x190/0x198/0x1a0/0x1ac)")
    dump_range(d100, 0x0cc4d48, 40, "Slot 12 (0x490/0x498/0x4a0/0x4ac)")
    dump_range(d100, 0x08201b8, 40, "Slot 21 (0x7f0/0x7f8/0x800/0x80c)")

    # Live Player Actor position & rotation helpers called at 0x1f57230..0x1f57254:
    #   LDR X8, [X8, #0x220] (in 1.0.0) / [X8, #0x228] (in 1.1.0 & 1.2.0)
    #   LDR X8, [X8, #0xe0]
    #   BL 0x0fbe850
    #   BL 0x06c4828
    dump_range(d100, 0x0fbe850, 30, "1.0.0 sub_fbe850 (Player actor [X8+#0x220]->[+#0xe0])")
    dump_range(d100, 0x06c4828, 45, "1.0.0 sub_6c4828 (Player position/rotation extractor)")

if __name__ == "__main__":
    main()
