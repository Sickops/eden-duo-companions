import os, sys
sys.path.insert(0, r"d:\Projet IA\Gemini\Mod dual screen zelda totk\eden-duo-companions\tools\totk")
from extract_exefs import OUT_DIR
from disasm_totk_structs import dump_range

with open(os.path.join(OUT_DIR, "main_1.0.0.bin"), "rb") as bf:
    d100 = bf.read()

dump_range(d100, 0x0841330, 50, "sub_840f10 Int value read (Slot 2: 0x0d0/0x0d8/0x0e0/0x0ec)")
dump_range(d100, 0x0db0770, 25, "sub_db0658 Float value read (Slot 4: 0x190/0x198/0x1a0/0x1ac)")
dump_range(d100, 0x08206b0, 60, "sub_8202b0 IntArray value read (Slot 3: 0x130/0x138/0x140/0x14c)")
