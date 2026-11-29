import sys, os
sys.path.insert(0, r"eden-duo-companions/tools/totk")
from byml_msbt import BymlParser
from inspect_gamedata_struct import murmur3_32

data = BymlParser(open("totk_extracted/GameDataList.Product.100.byml", "rb").read()).root["Data"]
floats = data["Float"]
for idx, f in enumerate(floats):
    h = f["Hash"]
    for t in ["Stamina", "MaxStamina", "ExtraStamina", "PlayerStatus.Stamina", "PlayerStatus.MaxStamina", "PlayerStatus.ExtraStamina"]:
        if murmur3_32(t.encode("utf-8")) == h:
            print(f"Float index {idx}: {t} -> 0x{h:08x} Def={f.get('DefaultValue')}")
