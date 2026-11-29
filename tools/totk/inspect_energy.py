import sys, os
sys.path.insert(0, r"eden-duo-companions/tools/totk")
from byml_msbt import BymlParser
from inspect_gamedata_struct import murmur3_32

data = BymlParser(open("totk_extracted/GameDataList.Product.100.byml", "rb").read()).root["Data"]
hash_to_type = {}
for dt, entries in data.items():
    if isinstance(entries, list):
        for idx, e in enumerate(entries):
            if isinstance(e, dict) and "Hash" in e:
                hash_to_type[e["Hash"]] = (dt, e.get("DefaultValue"))

tests = [
    "Energy", "MaxEnergy", "ExtraEnergy", "PlayerStatus.Energy", "PlayerStatus.MaxEnergy", "PlayerStatus.ExtraEnergy",
    "EnergyGear", "EnergyGauge", "EnergyBattery", "Battery", "ZonauEnergy", "Zonau", "ZonauEnergyBattery",
    "EnergyMax", "CurrentEnergy", "Pouch.Energy", "General.Energy",
    "Energy.Capacity", "Energy.MaxCapacity", "Energy.Current", "Energy.Rate",
    "EnergyCell", "EnergyCellNum", "EnergyCapacity", "MaxEnergyCapacity",
    "ZonauEnergyStock", "ZonauBattery", "ZonauEnergyCell",
    "Pouch.ZonauEnergy", "Pouch.ZonauEnergyStock",
    "EnergyBank", "BatteryNum", "BatteryCapacity"
]
for t in tests:
    h = murmur3_32(t.encode("utf-8"))
    if h in hash_to_type:
        print(f"MATCH: {t} -> 0x{h:08x} = {hash_to_type[h]}")
