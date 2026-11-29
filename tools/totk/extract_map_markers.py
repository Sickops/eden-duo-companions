import os
import sys
import json
import struct
import zstandard as zstd

sys.path.insert(0, r"d:\Projet IA\Gemini\Mod dual screen zelda totk\eden-duo-companions\tools\totk")
from extract_exefs import aes_ctr_read, OUT_DIR
from inspect_totk_nca import load_keys, parse_fs0, inspect_nca, XCI_PATH, KEYS_PATH, TITLE_KEYS_PATH
from byml_msbt import parse_msbt, BymlParser

def parse_sarc(data):
    bom = "<" if struct.unpack("<H", data[6:8])[0] == 0xFEFF else ">"
    data_off = struct.unpack(bom + "I", data[12:16])[0]
    sfat_cnt = struct.unpack(bom + "H", data[26:28])[0]
    sfnt_off = 20 + 12 + sfat_cnt * 16 + 8
    out = {}
    for i in range(sfat_cnt):
        e_off = 32 + i * 16
        h, attr, s_off, e_dat = struct.unpack(bom + "IIII", data[e_off : e_off + 16])
        n_off = sfnt_off + (attr & 0xFFFF) * 4
        name = data[n_off : data.find(b"\x00", n_off)].decode("utf-8", errors="ignore")
        out[name] = data[data_off + s_off : data_off + e_dat]
    return out

def main():
    with open(os.path.join(OUT_DIR, "romfs_files.txt"), "r", encoding="utf-8") as f:
        files = {l.split("\t")[0]: (int(l.split("\t")[1]), int(l.split("\t")[2])) for l in f}

    prod_keys = load_keys(KEYS_PATH)
    title_keys = load_keys(TITLE_KEYS_PATH)
    with open(XCI_PATH, "rb") as f:
        f.seek(0x100)
        hdr_off = 0 if f.read(4) == b"HEAD" else 0x1000
        f.seek(hdr_off + 0x130)
        hfs_offset, _ = struct.unpack("<QQ", f.read(16))
        parts = parse_fs0(f, hfs_offset + hdr_off)
        sec_files = parse_fs0(f, parts["secure"][0])
        nca_info = inspect_nca(f, *sec_files["9d827368992a2faafa9062aa5458b7ec.nca"], prod_keys, title_keys, "1.0.0")
        _, sec_start, sec_end, fsh = nca_info["sections"][1]
        upper_iv = struct.unpack("<Q", fsh[0x140:0x148])[0]
        max_layers = struct.unpack("<I", fsh[0x14:0x18])[0]
        romfs_base, _, _ = struct.unpack("<QQI", fsh[0x18 + (max_layers - 2) * 24 : 0x18 + (max_layers - 2) * 24 + 20])

        def read_file(path):
            off, sz = files[path]
            return aes_ctr_read(f, nca_info["offset"], sec_start, romfs_base + off, sz, nca_info["ctr_key"], upper_iv)

        zsdic_sarc = parse_sarc(zstd.ZstdDecompressor().decompress(read_file("Pack/ZsDic.pack.zs")))
        dicts = {k: zstd.ZstdCompressionDict(v) for k, v in zsdic_sarc.items()}
        zs_decomp = zstd.ZstdDecompressor(dict_data=dicts["zs.zsdic"])

        def decomp(data):
            try:
                return zstd.ZstdDecompressor().decompress(data)
            except Exception:
                return zs_decomp.decompress(data)

        # 1. Load French messages
        eufr = parse_sarc(decomp(read_file("Mals/EUfr.Product.100.sarc.zs")))
        dng_msg = parse_msbt(eufr["LocationMsg/Dungeon.msbt"])
        loc_msg = parse_msbt(eufr["LocationMsg/Location.msbt"])
        mem_msg = parse_msbt(eufr["StaticMsg/DragonMemory.msbt"])
        pouch_msg = parse_msbt(eufr["ActorMsg/PouchContent.msbt"])
        attach_msg = parse_msbt(eufr["ActorMsg/Attachment.msbt"])

        # 2. Extract exact locations from MainField.locationarea and MinusField.locationarea
        mf_loc = BymlParser(decomp(read_file("Banc/MainField/LocationArea/MainField.locationarea.byml.zs"))).root
        uf_loc = BymlParser(decomp(read_file("Banc/MinusField/LocationArea/MinusField.locationarea.byml.zs"))).root
        mf_kor = BymlParser(decomp(read_file("Banc/MainField/HiddenKorok/MainField.hiddenkorok.byml.zs"))).root

        def parse_loc_list(entries, cat, default_field):
            res = []
            for e in entries:
                loc_path = e.get("LocationName", "")
                loc_id = loc_path.split("/")[-1].split(".")[0] if loc_path else ""
                trans_list = e.get("Trans", [])
                if not trans_list:
                    continue
                tr = trans_list[0]
                x, y, z = round(float(tr[0]), 1), round(float(tr[1]), 1), round(float(tr[2]), 1)
                field = default_field
                if default_field == "MainField" and y > 480.0 and loc_id not in ("LargeDungeonHyruleCastle", "Dungeon020", "Dungeon058"):
                    # Check if on Death Mountain vs Sky Island: Death Mountain is around X=1400..2800, Z=-3200..-1800, Y<850
                    is_death_mt = (1100 <= x <= 3000 and -3300 <= z <= -1700 and y < 860)
                    is_hebra_peak = (-4200 <= x <= -2400 and -3900 <= z <= -2200 and y < 760)
                    is_gerudo_high = (-4600 <= x <= -3100 and 300 <= z <= 2100 and y < 820)
                    if not (is_death_mt or is_hebra_peak or is_gerudo_high) or y > 860:
                        field = "Sky"
                name = loc_msg.get(loc_id, loc_id)
                sub = ""
                if loc_id.startswith("Dungeon") and len(loc_id) == 10 and loc_id[7:].isdigit():
                    idx = int(loc_id[7:])
                    name = dng_msg.get(f"{idx:04d}", name)
                    sub = dng_msg.get(f"2{idx:03d}", "")
                res.append({
                    "id": loc_id,
                    "name": name,
                    "sub": sub,
                    "category": cat,
                    "field": field,
                    "x": x,
                    "y": y,
                    "z": z,
                })
            return res

        shrines = parse_loc_list(mf_loc.get("Shrine", []), "Shrine", "MainField")
        lightroots = parse_loc_list(uf_loc.get("CheckPoint", []), "CheckPoint", "MinusField")
        towers = parse_loc_list(mf_loc.get("Tower", []), "Tower", "MainField")
        tears = parse_loc_list(mf_loc.get("DragonTears", []), "DragonTears", "MainField")
        cities = parse_loc_list(mf_loc.get("City", []), "City", "MainField")
        stables = parse_loc_list(mf_loc.get("Stable", []), "Stable", "MainField")
        dungeons = parse_loc_list(mf_loc.get("Dungeon", []), "Dungeon", "MainField") + parse_loc_list(uf_loc.get("Dungeon", []), "Dungeon", "MinusField")
        caves = parse_loc_list(mf_loc.get("CaveEntranceNormal", []) + mf_loc.get("CaveEntranceSpecial", []), "Cave", "MainField")

        koroks = []
        for inst_id, tr in sorted((mf_kor.get("HiddenKorok") or {}).items()):
            koroks.append({"id": inst_id, "type": 1, "x": round(float(tr[0]), 1), "y": round(float(tr[1]), 1), "z": round(float(tr[2]), 1)})
        for inst_id, tr in sorted((mf_kor.get("CarryKorok") or {}).items()):
            koroks.append({"id": inst_id, "type": 2, "x": round(float(tr[0]), 1), "y": round(float(tr[1]), 1), "z": round(float(tr[2]), 1)})

        print(f"Shrines: {len(shrines)} (Surface: {sum(1 for s in shrines if s['field']=='MainField')}, Sky: {sum(1 for s in shrines if s['field']=='Sky')})")
        print(f"Lightroots: {len(lightroots)}, Towers: {len(towers)}, Tears: {len(tears)}, Cities: {len(cities)}, Stables: {len(stables)}, Dungeons: {len(dungeons)}, Caves: {len(caves)}, Koroks: {len(koroks)}")

        # 3. Extract PouchActorInfo + ActorInfo for real weapon/bow/shield/armor/material names & stats
        pouch_byml = BymlParser(decomp(read_file("RSDB/PouchActorInfo.Product.100.rstbl.byml.zs"))).root
        actor_byml = BymlParser(decomp(read_file("RSDB/ActorInfo.Product.100.rstbl.byml.zs"))).root
        actor_stats = {}
        for a in actor_byml:
            rid = a.get("__RowId", "")
            actor_stats[rid] = {
                "life": a.get("MaxLife", 0),
                "atk": a.get("WeaponCommonGuardPower", 0) or a.get("AttackPower", 0),
                "def": a.get("ArmorDefense", 0),
            }

        items_db = {}
        for p in pouch_byml:
            rid = p.get("__RowId", "")
            if not rid:
                continue
            name = pouch_msg.get(f"{rid}_Name", "") or attach_msg.get(f"{rid}_Name", "") or rid
            desc = (pouch_msg.get(f"{rid}_Caption", "") or "").replace("\n", " ")
            cat = p.get("PouchCategory", "")
            st = actor_stats.get(rid, {})
            items_db[rid] = {
                "id": rid,
                "name": name,
                "desc": desc,
                "cat": cat,
                "recover": p.get("HitPointRecover", 0),
                "effect": p.get("CureEffectType", "None"),
                "price": p.get("SellingPrice", 0),
                "life": st.get("life", 0),
            }

        # 4. Extract Main Quests, Side Adventures, Shrine Quests from Challenge RSDB + ChallengeMsg
        chal_byml = BymlParser(decomp(read_file("RSDB/Challenge.Product.100.rstbl.byml.zs"))).root
        quests_db = []
        for c in chal_byml:
            rid = c.get("__RowId", "")
            # Work/Challenge/Foo.game__challenge__Challenge.gyml -> Foo
            cid = rid.split("/")[-1].split(".")[0]
            cat = c.get("Category", "")
            msbt_key = f"ChallengeMsg/Info_{cid}.msbt"
            q_name = cid
            q_desc = ""
            if msbt_key in eufr:
                qm = parse_msbt(eufr[msbt_key])
                q_name = qm.get("Name", cid)
                # First step description
                for k, v in qm.items():
                    if k != "Name" and v:
                        q_desc = v.replace("\n", " ")
                        break
            quests_db.append({
                "id": cid,
                "name": q_name,
                "desc": q_desc,
                "category": cat,
            })
        print(f"Items DB: {len(items_db)}, Quests DB: {len(quests_db)}")

        out_data = {
            "shrines": shrines,
            "lightroots": lightroots,
            "towers": towers,
            "tears": tears,
            "cities": cities,
            "stables": stables,
            "dungeons": dungeons,
            "caves": caves,
            "koroks": koroks,
            "items": items_db,
            "quests": quests_db,
        }
        out_path = os.path.join(OUT_DIR, "totk_game_data.json")
        with open(out_path, "w", encoding="utf-8") as wf:
            json.dump(out_data, wf, ensure_ascii=False, indent=2)
        print(f"Saved complete TOTK game data to {out_path}")

if __name__ == "__main__":
    main()
