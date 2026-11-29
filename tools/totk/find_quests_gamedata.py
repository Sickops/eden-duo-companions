import sys, os, re
sys.path.insert(0, r"d:\Projet IA\Gemini\Mod dual screen zelda totk\eden-duo-companions\tools\totk")
from byml_msbt import BymlParser
from inspect_gamedata_struct import murmur3_32

gd = BymlParser(open(r"d:\Projet IA\Gemini\Mod dual screen zelda totk\totk_extracted\GameDataList.Product.100.byml", "rb").read()).root["Data"]
hash_map = {}
for dtype, entries in gd.items():
    if isinstance(entries, list):
        for idx, e in enumerate(entries):
            if isinstance(e, dict) and "Hash" in e:
                hash_map[e["Hash"]] = (dtype, idx, e)

with open(r"d:\Projet IA\Gemini\Mod dual screen zelda totk\eden-duo-companions\native\modules\totk_data.h", "r", encoding="utf-8") as f:
    text = f.read()

quest_ids = re.findall(r'\{\s*"([^"]+)",\s*"[^"]*",\s*"[^"]*",\s*(\d)\}', text)
print(f"Found {len(quest_ids)} quests from totk_data.h")

matched = []
for qid, cat in quest_ids[:100]:
    patterns = [
        qid,
        f"Challenge_{qid}",
        f"Challenge.{qid}",
        f"Step_{qid}",
        f"IsFinished_{qid}",
        f"IsFinishedChallenge_{qid}",
        f"IsStarted_{qid}",
        f"IsStartedChallenge_{qid}",
        f"Challenge_{qid}_IsFinished",
        f"Challenge_{qid}_IsStarted",
        f"Challenge_{qid}_Step",
        f"Work_{qid}",
    ]
    for p in patterns:
        h = murmur3_32(p.encode())
        if h in hash_map:
            dtype, idx, e = hash_map[h]
            matched.append((p, dtype, idx, e))

print(f"Matched {len(matched)} patterns in GameDataList:")
for p, dtype, idx, e in matched[:40]:
    print(f"  {p} -> {dtype}[{idx}] def={e.get('DefaultValue')}")
