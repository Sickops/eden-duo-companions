import sys
sys.path.insert(0, r"eden-duo-companions/tools/totk")
from byml_msbt import BymlParser
from test_equip_hashes import murmur3_32

with open("totk_extracted/GameDataList.Product.100.byml", "rb") as f:
    raw = f.read()
root = BymlParser(raw).root
data = root["Data"]

targets = [
    "StartPosName", "StartPos", "NextBanc", "Warp", "WarpIn", "WarpOut",
    "DestinationAnchorName", "AnchorName", "Destination", "LastSafePos", "SavePos", "CurrentPos"
]

target_hashes = {murmur3_32(t.encode("utf-8")): t for t in targets}

for dtype, entries in data.items():
    if isinstance(entries, list):
        for idx, e in enumerate(entries):
            if isinstance(e, dict) and "Hash" in e:
                h = e["Hash"]
                if h in target_hashes:
                    print(f"Match: {target_hashes[h]} -> {dtype}[{idx}] = {e.get('DefaultValue')}")
                for k, v in e.items():
                    if k == "DefaultValue" and isinstance(v, list):
                        for sub in v:
                            if isinstance(sub, dict) and sub.get("Hash") in target_hashes:
                                sh = sub["Hash"]
                                print(f"Sub-Match in {dtype}[{idx}]: {target_hashes[sh]} = {sub.get('Value')}")
