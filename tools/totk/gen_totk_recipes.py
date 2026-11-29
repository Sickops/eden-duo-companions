#!/usr/bin/env python3
"""Generate native/modules/totk_recipes_catalog.h from TotK RomFS CookingTable, Tag, PouchActorInfo, and EUfr MSBT."""
import os, re, sys, struct, json
import zstandard as zstd

TOOLS_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.dirname(os.path.dirname(TOOLS_DIR))
sys.path.insert(0, TOOLS_DIR)

from inspect_totk_nca import load_keys, parse_fs0, inspect_nca, XCI_PATH, KEYS_PATH, TITLE_KEYS_PATH
from extract_exefs import aes_ctr_read, OUT_DIR
import byml_msbt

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

def load_kitems_actors():
    h_path = os.path.join(ROOT_DIR, "native", "modules", "totk_data.h")
    with open(h_path, "r", encoding="utf-8") as f:
        text = f.read()
    actors = {}
    for m in re.finditer(r'\{\s*"([^"]+)",\s*"([^"]*)",\s*"([^"]*)",\s*"([^"]*)",\s*(-?\d+),\s*(-?\d+),\s*(-?\d+),\s*(\d+)\s*\}', text):
        actors[m.group(1)] = {
            "name_fr": m.group(2),
            "category": m.group(3),
            "has_icon": int(m.group(8)),
        }
    return actors

def c_str(s):
    s = s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n").replace("\r", "")
    return f'"{s}"'

def main():
    kitems = load_kitems_actors()
    with open(os.path.join(OUT_DIR, "romfs_files.txt"), "r", encoding="utf-8") as rf:
        files = {l.split("\t")[0]: (int(l.split("\t")[1]), int(l.split("\t")[2])) for l in rf}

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
        zs_decomp = zstd.ZstdDecompressor(dict_data=zstd.ZstdCompressionDict(zsdic_sarc["zs.zsdic"]))
        mals = parse_sarc(zs_decomp.decompress(read_file("Mals/EUfr.Product.100.sarc.zs")))
        ct = byml_msbt.BymlParser(read_file("Cooking/CookingTable.game__cooking__Table.bgyml")).root
        rc = byml_msbt.BymlParser(read_file("Cooking/RecipeCardTable/RecipeCardTable.game__cooking__RecipeCardTable.bgyml")).root
        tag_tb = byml_msbt.BymlParser(zs_decomp.decompress(read_file("RSDB/Tag.Product.100.rstbl.byml.zs"))).root
        pouch_info = byml_msbt.BymlParser(zs_decomp.decompress(read_file("RSDB/PouchActorInfo.Product.100.rstbl.byml.zs"))).root

    msgs = byml_msbt.parse_msbt(mals["ActorMsg/PouchContent.msbt"])
    pinfo_by_id = {x["__RowId"]: x for x in pouch_info if "__RowId" in x}

    # Build Tag -> Pouch Material actors map (only real carryable Materials)
    pl = tag_tb["PathList"]
    tl = tag_tb["TagList"]
    nt = len(tl)
    bt = tag_tb["BitTable"]
    na = len(pl) // 3
    tag_to_actors = {t: [] for t in tl}

    BAD_SUFFIXES = ("_OwnedByNpc", "_TemporaryOwnedByNpc", "_Static", "_GoronDisplay", "_Horse", "_MiniGame")
    for i in range(na):
        name = pl[i*3 + 1]
        ext = pl[i*3 + 2]
        if "ActorParam" not in ext:
            continue
        pinfo = pinfo_by_id.get(name)
        if not pinfo or pinfo.get("PouchCategory") != "Material":
            continue
        if any(name.endswith(sfx) for sfx in BAD_SUFFIXES):
            continue
        # Require either in kitems OR real name in PouchContent.msbt
        if name not in kitems and (name + "_Name") not in msgs:
            continue
        for t_i in range(nt):
            b = i * nt + t_i
            if bt[b >> 3] & (1 << (b & 7)):
                tag_to_actors[tl[t_i]].append(name)

    for k in tag_to_actors:
        tag_to_actors[k] = sorted(set(tag_to_actors[k]))

    # Order from RecipeCardTable (0..227) for deterministic nice UI ordering
    card_rank = {name: idx for idx, name in enumerate(rc["RecipeArray"])}

    # Map CureEffectType -> index
    EFFECT_ORDER = [
        ("None", "Aucun"),
        ("LifeRecover", "Cœurs"),
        ("LifeMaxUp", "Max (Cœurs +)"),
        ("LifeRepair", "Soin Miasmes"),
        ("MiasmaGuard", "Anti-Miasmes"),
        ("StaminaRecover", "Enduro"),
        ("ExStaminaMaxUp", "Vitalis (Endu +)"),
        ("ResistCold", "Pikpik (Froid)"),
        ("ResistHot", "Glagla (Chaud)"),
        ("ResistElectric", "Électro"),
        ("ResistBurn", "Ignifus (Feu)"),
        ("AllSpeed", "Tempo (Vitesse)"),
        ("AttackUp", "Robusto (Attaque)"),
        ("DefenseUp", "Protecto (Défense)"),
        ("QuietnessUp", "Silencio (Discr.)"),
        ("NotSlippy", "Adhésio (Pluie)"),
        ("SwimSpeedUp", "Aquario (Nage)"),
        ("LightEmission", "Lumos (Lumière)"),
        ("AttackUpCold", "Blizzard (Att.Froid)"),
        ("AttackUpHot", "Braséro (Att.Chaud)"),
        ("AttackUpThunderstorm", "Fulgor (Att.Orage)"),
    ]
    eff_to_id = {k: idx for idx, (k, _) in enumerate(EFFECT_ORDER)}

    def classify_kind(res):
        if res in ("Item_Cook_O_01", "Item_Cook_O_02"):
            return 2  # Echec / Douteux / Brise-dents
        pinfo = pinfo_by_id.get(res, {})
        if pinfo.get("PouchSpecialDeal") == "Medicine" or res in ("Item_Cook_C_17", "Item_Cook_C_16"):
            # Item_Cook_C_16 = Élixir féérique -> classify as Elixir(1) unless failure combo? Wait keep C_17 & C_16 as 1 or mark C_16 failure combos with Bonus.Heart < 0 as 2!
            return 1
        return 0

    def resolve_groups(rule):
        groups = []
        for slot in rule.get("MaterialList", []):
            actors = []
            for tgt in slot.get("TargetList", []):
                t_type = tgt.get("Type")
                t_name = tgt.get("Name")
                if t_type == "Actor":
                    if not any(t_name.endswith(s) for s in BAD_SUFFIXES):
                        actors.append(t_name)
                elif t_type == "Tag":
                    actors.extend(tag_to_actors.get(t_name, []))
            # Deduplicate preserving order
            seen = set()
            uniq = []
            for a in actors:
                if a not in seen and a in pinfo_by_id and pinfo_by_id[a].get("PouchCategory") == "Material":
                    seen.add(a)
                    uniq.append(a)
            if uniq:
                groups.append(uniq)
        return groups

    recipes = []
    for is_single, lst in [(False, ct["RecipeList"]), (True, ct["SingleRecipeList"])]:
        for r in lst:
            res = r["ResultActorName"]
            bonus = r.get("Bonus", {})
            heart_b = int(bonus.get("Heart", 0))
            time_b = int(bonus.get("Time", 0))
            level_b = int(bonus.get("Level", 0))
            kind = classify_kind(res)
            # Mark fairy failure combos (Animal_Insect_F + Golem/Ore/Insect) with Heart == -12 as failure kind=2
            if res == "Item_Cook_C_16" and not is_single and heart_b < 0:
                kind = 2
            groups = resolve_groups(r)
            if not groups or len(groups) > 5:
                continue
            name_fr = msgs.get(res + "_Name", "") or kitems.get(res, {}).get("name_fr", res)
            desc_fr = msgs.get(res + "_Caption", "")
            recipes.append({
                "result": res,
                "name_fr": name_fr,
                "desc_fr": desc_fr,
                "kind": kind,
                "bonus_heart": heart_b,
                "bonus_time": time_b,
                "bonus_level": level_b,
                "single": is_single,
                "groups": groups,
                "card_idx": card_rank.get(res, 999),
            })

    # Collect Material stats (effect, level, time, recover) for every material used or in Pouch
    mat_stats = []
    for row in pouch_info:
        if row.get("PouchCategory") != "Material":
            continue
        rid = row.get("__RowId", "")
        if any(rid.endswith(s) for s in BAD_SUFFIXES):
            continue
        if rid not in kitems and (rid + "_Name") not in msgs:
            continue
        etype = row.get("CureEffectType") or "None"
        eid = eff_to_id.get(etype, 0)
        hp = int(row.get("HitPointRecover") or 0)
        elv = int(row.get("CureEffectLevel") or 0)
        etime = int(row.get("CureEffectiveTime") or 0)
        # Check Monster/Insect/Golem cooking role via Tag
        mat_stats.append((rid, eid, hp, elv, etime))
    mat_stats.sort(key=lambda x: x[0])

    # Emit header
    out_path = os.path.join(ROOT_DIR, "native", "modules", "totk_recipes_catalog.h")
    lines = [
        "// Auto-generated by tools/totk/gen_totk_recipes.py from TotK RomFS CookingTable + Tag + PouchActorInfo + EUfr MSBT",
        "#pragma once",
        "#include <cstdint>",
        "#include <vector>",
        "#include <string>",
        "",
        "namespace totk_recipes {",
        "",
        "enum CookEffectId : uint8_t {",
    ]
    for idx, (ek, _) in enumerate(EFFECT_ORDER):
        lines.append(f"  EFF_{ek} = {idx},")
    lines += [
        f"  EFF_COUNT = {len(EFFECT_ORDER)}",
        "};",
        "",
        "inline const char* effect_label_fr(uint8_t id) {",
        "  static constexpr const char* kLabels[] = {",
    ]
    for _, elabel in EFFECT_ORDER:
        lines.append(f"    {c_str(elabel)},")
    lines += [
        "  };",
        f"  return id < {len(EFFECT_ORDER)} ? kLabels[id] : \"Aucun\";",
        "}",
        "",
        "struct MaterialCookInfo {",
        "  const char* actor;",
        "  uint8_t effect_id;",
        "  int16_t hp_recover;",
        "  uint8_t effect_level;",
        "  int16_t effect_time;",
        "};",
        "",
        "inline const std::vector<MaterialCookInfo>& material_cook_table() {",
        "  static const std::vector<MaterialCookInfo> t = {",
    ]
    for rid, eid, hp, elv, etime in mat_stats:
        lines.append(f"    {{{c_str(rid)}, {eid}, {hp}, {elv}, {etime}}},")
    lines += [
        "  };",
        "  return t;",
        "}",
        "",
        "struct RecipeRule {",
        "  const char* result;",
        "  const char* name_fr;",
        "  const char* desc_fr;",
        "  uint8_t kind; // 0=Plat, 1=Remede/Elixir, 2=Echec/Divers",
        "  int16_t bonus_heart;",
        "  int16_t bonus_time;",
        "  int8_t bonus_level;",
        "  uint16_t card_order;",
        "  std::vector<std::vector<std::string>> groups;",
        "};",
        "",
        "inline const std::vector<RecipeRule>& recipe_catalog() {",
        "  static const std::vector<RecipeRule> v = {",
    ]
    for r in recipes:
        grps_s = "{" + ", ".join("{" + ", ".join(c_str(a) for a in g) + "}" for g in r["groups"]) + "}"
        lines.append(
            f"    {{{c_str(r['result'])}, {c_str(r['name_fr'])}, {c_str(r['desc_fr'])}, "
            f"{r['kind']}, {r['bonus_heart']}, {r['bonus_time']}, {r['bonus_level']}, {r['card_idx']}, {grps_s}}},"
        )
    lines += [
        "  };",
        "  return v;",
        "}",
        "",
        "} // namespace totk_recipes",
        "",
    ]

    with open(out_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print(f"Generated {out_path}: {len(recipes)} recipes, {len(mat_stats)} materials")

if __name__ == "__main__":
    main()
