import os, sys
sys.path.insert(0, r"d:\Projet IA\Gemini\Mod dual screen zelda totk\eden-duo-companions\tools\totk")
from extract_exefs import OUT_DIR
from disasm_totk_structs import dump_range

with open(os.path.join(OUT_DIR, "main_1.0.0.bin"), "rb") as bf:
    d100 = bf.read()

dump_range(d100, 0x0fdf3b0, 65, "sub_fdf2d0 part 2 (String64Array element stride)")
