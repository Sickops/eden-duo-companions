import sys, os
sys.path.insert(0, r"d:\Projet IA\Gemini\Mod dual screen zelda totk\eden-duo-companions\tools\totk")
from byml_msbt import BymlParser
from inspect_gamedata_struct import murmur3_32

gd = BymlParser(open(r"d:\Projet IA\Gemini\Mod dual screen zelda totk\totk_extracted\GameDataList.Product.100.byml", "rb").read()).root["Data"]
enums = gd.get("Enum", [])
print(f"Total enums: {len(enums)}")
e1396 = enums[1396]
print(f"Enum[1396] = {e1396}")

# Check values matching 1471695344
words = ["NotStarted", "Ready", "InProgress", "Complete", "Completed", "Finished", "End", "Clear", "Step", "Start", "None", "Default"]
for w in words:
    h = murmur3_32(w.encode())
    print(f"  murmur3({w}) = {h} (0x{h:08x})")
