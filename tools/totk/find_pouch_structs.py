import sys
sys.path.insert(0, r"eden-duo-companions/tools/totk")
from byml_msbt import BymlParser

gd = BymlParser(open(r"totk_extracted/GameDataList.Product.100.byml", "rb").read()).root["Data"]

targets = {gd["String64Array"][i]["Hash"]: i for i in [9, 12, 13, 14, 15, 16, 17, 18, 19, 21, 22]}

for sidx, st in enumerate(gd.get("Struct", [])):
    for sf in st.get("DefaultValue", []):
        if sf.get("Value") in targets:
            sh = st.get("Hash", 0)
            target_idx = targets[sf["Value"]]
            fh = sf["Hash"]
            print(f"Struct[{sidx}] (hash=0x{sh:08X}) references String64Array[{target_idx}] with field hash 0x{fh:08X}")
