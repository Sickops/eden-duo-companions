import sys, os
sys.path.insert(0, r"eden-duo-companions/tools/totk")
from byml_msbt import BymlParser

data = BymlParser(open("totk_extracted/GameDataList.Product.100.byml", "rb").read()).root["Data"]
pouch_st = data["Struct"][984]
print("Pouch Struct 984:", pouch_st)

for field in pouch_st["DefaultValue"]:
    h = field["Hash"]
    val = field["Value"]
    print(f"Pouch sub-struct 0x{val:08x}:")
    for sidx, st in enumerate(data["Struct"]):
        if st["Hash"] == val:
            print(f"  Struct[{sidx}]:")
            for sf in st["DefaultValue"]:
                fh = sf["Hash"]
                fval = sf["Value"]
                for dt, entries in data.items():
                    if isinstance(entries, list):
                        for eidx, e in enumerate(entries):
                            if isinstance(e, dict) and e.get("Hash") == fval:
                                print(f"    Field 0x{fh:08x} -> 0x{fval:08x} ({dt}[{eidx}] def={e.get('DefaultValue')})")
                                if dt == "Struct":
                                    for sub_f in e["DefaultValue"]:
                                        sub_fh = sub_f["Hash"]
                                        sub_fval = sub_f["Value"]
                                        for dt2, entries2 in data.items():
                                            if isinstance(entries2, list):
                                                for eidx2, e2 in enumerate(entries2):
                                                    if isinstance(e2, dict) and e2.get("Hash") == sub_fval:
                                                        print(f"      SubField 0x{sub_fh:08x} -> 0x{sub_fval:08x} ({dt2}[{eidx2}])")
