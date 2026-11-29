import sys, re
sys.path.insert(0, r"eden-duo-companions/tools/totk")
from byml_msbt import BymlParser
from inspect_gamedata_struct import murmur3_32

gd = BymlParser(open(r"totk_extracted/GameDataList.Product.100.byml", "rb").read()).root["Data"]

s64_hashes = {s.get("Hash"): idx for idx, s in enumerate(gd.get("String64Array", []))}

with open(r"totk_extracted/main_1.0.0.bin", "rb") as bf:
    rodata = bf.read()[0x3600000:0x4250000]

words = set(m.group(0).decode("ascii") for m in re.finditer(rb"[A-Za-z0-9_.\-]{2,80}", rodata) if not any(c in m.group(0) for c in b":/\\"))

prefixes = [
    "Pouch.",
    "Pouch.ArmorHead.",
    "Pouch.ArmorUpper.",
    "Pouch.ArmorLower.",
    "Pouch.Armor.",
    "Pouch.Armor.Content.",
    "Pouch.Material.",
    "Pouch.Material.Content.",
    "Pouch.Cook.",
    "Pouch.Cook.Content.",
    "Pouch.Special.",
    "Pouch.Zonai.",
    "Pouch.Energy.",
    "Pouch.Horse.",
    "Pouch.Item.",
    "Pouch.KeyItem.",
    "Pouch.Important."
]

found = {}
for w in words:
    for pfx in prefixes:
        for sfx in ["", "Name", "Content.Name"]:
            cand = f"{pfx}{w}" if not sfx else f"{pfx}{w}.{sfx}"
            h = murmur3_32(cand.encode())
            if h in s64_hashes and s64_hashes[h] not in found:
                found[s64_hashes[h]] = cand
                print(f'String64Array[{s64_hashes[h]}] (0x{h:08x}) = "{cand}"')
