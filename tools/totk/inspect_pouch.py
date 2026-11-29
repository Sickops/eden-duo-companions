import sys
sys.path.insert(0, r"eden-duo-companions/tools/totk")
from byml_msbt import BymlParser

with open("totk_extracted/GameDataList.Product.100.byml", "rb") as f:
    raw = f.read()
root = BymlParser(raw).root
data = root["Data"]

def resolve(val):
    for dt, entries in data.items():
        if isinstance(entries, list):
            for idx, e in enumerate(entries):
                if isinstance(e, dict) and e.get("Hash") == val:
                    dv = e.get("DefaultValue")
                    if isinstance(dv, list) and len(dv) > 4:
                        dv = f"list(len={len(dv)})"
                    return f"{dt}[{idx}] hash=0x{val:08x} def={dv}"
    return f"0x{val:08x}"

print("Top-level types in GameDataList:")
for k, v in data.items():
    if isinstance(v, list):
        print(f"  {k}: count = {len(v)}")
    else:
        print(f"  {k}: type = {type(v)}")
