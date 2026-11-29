import sys, os, re
sys.path.insert(0, r"d:\Projet IA\Gemini\Mod dual screen zelda totk\eden-duo-companions\tools\totk")
from byml_msbt import BymlParser
from inspect_gamedata_struct import murmur3_32

gd = BymlParser(open(r"d:\Projet IA\Gemini\Mod dual screen zelda totk\totk_extracted\GameDataList.Product.100.byml", "rb").read()).root["Data"]
hash_map = {}
for dtype, entries in gd.items():
    if isinstance(entries, list):
        for idx, e in enumerate(entries):
            if isinstance(e, dict) and "Hash" in e:
                hash_map[e["Hash"]] = (dtype, idx, e)

# Let's inspect Struct[1009] (Pouch.Weapon) and Struct[1010] (Pouch.Weapon.Content)
st1009 = gd["Struct"][1009]
print("=== Struct[1009] fields ===")
for sf in st1009.get("DefaultValue", []):
    print(" ", hex(sf["Hash"]), "->", hex(sf["Value"]), hash_map.get(sf["Value"], ("?",))[:2])

st1010 = gd["Struct"][1010]
print("=== Struct[1010] fields ===")
for sf in st1010.get("DefaultValue", []):
    print(" ", hex(sf["Hash"]), "->", hex(sf["Value"]), hash_map.get(sf["Value"], ("?",))[:2])

# Let's crack their field hashes!
with open(r"d:\Projet IA\Gemini\Mod dual screen zelda totk\totk_extracted\main_1.0.0.bin", "rb") as bf:
    rodata = bf.read()[0x3600000:0x4250000]

words = set(m.group(0).decode("ascii") for m in re.finditer(rb"[A-Za-z0-9_.\-]{2,80}", rodata) if not any(c in m.group(0) for c in b":/\\"))
print(f"Loaded {len(words)} words from rodata")

target_hashes = set()
for sf in st1009.get("DefaultValue", []):
    target_hashes.add(sf["Hash"])
    target_hashes.add(sf["Value"])
for sf in st1010.get("DefaultValue", []):
    target_hashes.add(sf["Hash"])
    target_hashes.add(sf["Value"])

for w in words:
    h = murmur3_32(w.encode())
    if h in target_hashes:
        print(f"  CRACKED: 0x{h:08x} = '{w}'")
    for pfx in ["Pouch.Weapon.", "Pouch.Weapon.Content.", "Weapon."]:
        cand = f"{pfx}{w}"
        hc = murmur3_32(cand.encode())
        if hc in target_hashes:
            print(f"  CRACKED: 0x{hc:08x} = '{cand}'")
