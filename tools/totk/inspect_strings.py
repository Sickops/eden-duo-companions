import sys
sys.path.insert(0, r"eden-duo-companions/tools/totk")
from byml_msbt import BymlParser

with open("totk_extracted/GameDataList.Product.100.byml", "rb") as f:
    raw = f.read()
root = BymlParser(raw).root
data = root["Data"]

for idx, s in enumerate(data.get("String64", [])):
    h = s["Hash"]
    v = s.get("DefaultValue", "")
    print(f"String64[{idx}] 0x{h:08x} = '{v}'")
