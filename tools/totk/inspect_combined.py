import sys
sys.path.insert(0, r"eden-duo-companions/tools/totk")
from byml_msbt import BymlParser
gd = BymlParser(open(r"totk_extracted/GameDataList.Product.100.byml", "rb").read()).root["Data"]
hashes = [1710215358, 3902475166, 2333266018, 1179675602, 318757483, 3207730721,
          0xb80e3dbb, 0x95328ec8, 0xd7a3f6ba, 0x4369807a,
          0x2cf18d2b, 0x6dd16f26, 0xc61785c2, 0x4fa64128,
          0x350ad90e, 0x09ebd0e6, 0x05271e7d, 0xdd7525ff]
for dt, l in gd.items():
    if isinstance(l, list):
        for idx, e in enumerate(l):
            if isinstance(e, dict) and e.get("Hash") in hashes:
                print(f"0x{e['Hash']:08x}: {dt}[{idx}] = {str(e.get('DefaultValue'))[:60]}")
