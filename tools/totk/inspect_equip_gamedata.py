import sys, os
sys.path.insert(0, r"eden-duo-companions/tools/totk")
from byml_msbt import BymlParser

with open("totk_extracted/GameDataList.Product.100.byml", "rb") as f:
    raw = f.read()
root = BymlParser(raw).root
data = root["Data"]

struct_indices = [1009, 991, 1001, 985, 999]
names = ["Weapon", "Bow", "Shield", "Armor", "Material"]
for name, sidx in zip(names, struct_indices):
    st = data["Struct"][sidx]
    print(f"=== {name} (Struct {sidx}) ===")
    for f in st["DefaultValue"]:
        h = f["Hash"]
        val = f["Value"]
        for dt, entries in data.items():
            if isinstance(entries, list):
                for idx, e in enumerate(entries):
                    if isinstance(e, dict) and e.get("Hash") == val:
                        print(f"  Field 0x{h:08x} -> 0x{val:08x} ({dt}[{idx}] = {e.get('DefaultValue')})")
