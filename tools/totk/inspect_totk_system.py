import sys, os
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

print(f"Total entries: {len(hash_map)}")

# 1. Life / Hearts
print("\n=== Life & Hearts ===")
cands = [
    "PlayerStatus.Life", "PlayerStatus.MaxLife", "PlayerStatus.ExtraLife",
    "PlayerStatus.ExtraMaxLife", "PlayerStatus.TempLife", "PlayerStatus.SubLife",
    "Life", "MaxLife", "ExtraLife", "ExtraMaxLife", "TempLife"
]
for c in cands:
    h = murmur3_32(c.encode())
    if h in hash_map:
        t, idx, e = hash_map[h]
        print(f"  {c} -> 0x{h:08x} ({t}[{idx}]) def={e.get('DefaultValue')}")

# 2. Battery / Energy
print("\n=== Energy & Battery ===")
cands_energy = [
    "PlayerStatus.Energy", "PlayerStatus.MaxEnergy", "PlayerStatus.ExtraEnergy",
    "PlayerStatus.EnergyScale", "Energy", "MaxEnergy", "ExtraEnergy"
]
for c in cands_energy:
    h = murmur3_32(c.encode())
    if h in hash_map:
        t, idx, e = hash_map[h]
        print(f"  {c} -> 0x{h:08x} ({t}[{idx}]) def={e.get('DefaultValue')}")

# 3. Challenges / Quests
print("\n=== Challenges & Quests ===")
# Let's find some quest ids from totk_data
for qid in ["MainChallenge_01", "ZonauRelief", "Get_PurahPad", "Camera", "Fire", "Water", "Wind", "Thunder"]:
    for prefix in ["Challenge.", "Challenge_", "Step_", "IsFinished_", "IsStarted_", "Challenge.Step_", ""]:
        cand = f"{prefix}{qid}"
        h = murmur3_32(cand.encode())
        if h in hash_map:
            t, idx, e = hash_map[h]
            print(f"  {cand} -> 0x{h:08x} ({t}[{idx}]) def={e.get('DefaultValue')}")
