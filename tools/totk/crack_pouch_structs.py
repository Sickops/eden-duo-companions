import sys, re
sys.path.insert(0, r"eden-duo-companions/tools/totk")
from inspect_gamedata_struct import murmur3_32

target_hashes = {
    0x1CB951D4: "Struct 986",
    0x6270AAA3: "Struct 992",
    0xAB96E315: "Struct 995",
    0x4D1AFE47: "Struct 998",
    0x2DEBC5E8: "Struct 1000",
    0x0E96C599: "Struct 1002",
    0xE6BCAEA2: "Struct 1003",
    0xC55DBA0B: "Struct 1006",
    0x11FBDCCA: "Struct 1010",
    0x46506BD2: "Struct 1011",
    # and their field hashes
    0x919AD411: "String64Array 13",
    0xD96EBF12: "String64Array 16",
    0x754E8549: "String64Array 9",
    0x22C6530A: "String64Array 15",
    0x7C0F89AD: "String64Array 14",
    0xA86F2F10: "String64Array 19",
}

with open(r"totk_extracted/main_1.0.0.bin", "rb") as bf:
    rodata = bf.read()[0x3600000:0x4250000]

words = set(m.group(0).decode("ascii") for m in re.finditer(rb"[A-Za-z0-9_.\-]{2,80}", rodata) if not any(c in m.group(0) for c in b":/\\"))

prefixes = [
    "",
    "Pouch.",
    "Pouch.Content.",
    "Pouch.Weapon.",
    "Pouch.Bow.",
    "Pouch.Shield.",
    "Pouch.Armor.",
    "Pouch.ArmorHead.",
    "Pouch.ArmorUpper.",
    "Pouch.ArmorLower.",
    "Pouch.Material.",
    "Pouch.Cook.",
    "Pouch.Special.",
    "Pouch.Zonai.",
    "Pouch.Energy.",
    "Pouch.Horse.",
    "Pouch.Item.",
    "Pouch.KeyItem.",
    "Pouch.Important.",
    "Pouch.Weapon.Content.",
    "Pouch.Shield.Content.",
    "Pouch.Bow.Content.",
    "Pouch.Armor.Content.",
    "Pouch.Material.Content.",
    "Pouch.Cook.Content.",
]

for w in words:
    for pfx in prefixes:
        cand = f"{pfx}{w}"
        h = murmur3_32(cand.encode())
        if h in target_hashes:
            print(f"CRACKED 0x{h:08X} ({target_hashes[h]}) = '{cand}'")
