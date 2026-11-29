import json
import os

ROOT = r"d:\Projet IA\Gemini\Mod dual screen zelda totk"
DATA_JSON = os.path.join(ROOT, "totk_extracted", "totk_game_data.json")
ASSETS_DIR = os.path.join(ROOT, "eden-duo-companions", "packages", "TearsOfTheKingdom", "dualscreen", "assets")
ICONS_DIR = os.path.join(ASSETS_DIR, "icons")
OUT_H = os.path.join(ROOT, "eden-duo-companions", "native", "modules", "totk_data.h")

TEAR_NAMES_FR = {
    "DragonTears01": ("Larme du dragon n° 1", "Où suis-je ?"),
    "DragonTears02": ("Larme du dragon n° 2", "Un monde inconnu"),
    "DragonTears03": ("Larme du dragon n° 3", "Les conseils de Mineru"),
    "DragonTears04": ("Larme du dragon n° 4", "L'assaut des Gerudos"),
    "DragonTears05": ("Larme du dragon n° 5", "Allégeance feinte"),
    "DragonTears06": ("Larme du dragon n° 6", "Zelda et Sonia"),
    "DragonTears07": ("Larme du dragon n° 7", "La tragédie de Sonia"),
    "DragonTears08": ("Larme du dragon n° 8", "La naissance du roi démon"),
    "DragonTears09": ("Larme du dragon n° 9", "Le serment des Sages"),
    "DragonTears10": ("Larme du dragon n° 10", "Un roi face à son devoir"),
    "DragonTears11": ("Larme du dragon n° 11", "Une épée d'un autre temps"),
    "DragonTears12": ("Larme du dragon n° 12", "Les larmes du dragon"),
}

def c_escape(s: str) -> str:
    if not s:
        return ""
    s = (
        s.replace("œ", "oe")
        .replace("Œ", "Oe")
        .replace("’", "'")
        .replace("‘", "'")
        .replace("…", "...")
        .replace("—", "-")
        .replace("–", "-")
        .replace("\u00a0", " ")
        .replace("\u202f", " ")
        .replace("«", '"')
        .replace("»", '"')
    )
    s = s.replace("\\", "\\\\").replace('"', '\\"').replace("\r", " ").replace("\n", " ")
    while "  " in s:
        s = s.replace("  ", " ")
    return s.strip()

def main():
    with open(DATA_JSON, "r", encoding="utf-8") as f:
        data = json.load(f)

    existing_icons = set()
    if os.path.isdir(ICONS_DIR):
        for fn in os.listdir(ICONS_DIR):
            if fn.endswith(".png"):
                existing_icons.add(fn[:-4])

    # Layer enum: 0 = Surface (MainField), 1 = Sky, 2 = Depths (MinusField)
    # Marker kind enum:
    # 0 = Shrine, 1 = Lightroot, 2 = Skyview Tower, 3 = Dragon Tear,
    # 4 = Dungeon, 5 = City/Village, 6 = Stable, 7 = Cave, 8 = Korok
    markers = []

    for s in data.get("shrines", []):
        layer = 1 if s.get("field") == "Sky" else 0
        markers.append((0, layer, float(s["x"]), float(s["y"]), float(s["z"]), c_escape(s["id"]), c_escape(s["name"]), c_escape(s.get("sub", ""))))

    for lr in data.get("lightroots", []):
        markers.append((1, 2, float(lr["x"]), float(lr["y"]), float(lr["z"]), c_escape(lr["id"]), c_escape(lr["name"]), "Racine des Profondeurs"))

    for tw in data.get("towers", []):
        markers.append((2, 0, float(tw["x"]), float(tw["y"]), float(tw["z"]), c_escape(tw["id"]), c_escape(tw["name"]), "Tour de reconnaissance"))

    for tr in data.get("tears", []):
        tid = tr["id"]
        nm, sub = TEAR_NAMES_FR.get(tid, (tid, "Géoglyphe"))
        markers.append((3, 0, float(tr["x"]), float(tr["y"]), float(tr["z"]), c_escape(tid), c_escape(nm), c_escape(sub)))

    for dg in data.get("dungeons", []):
        layer = 1 if dg.get("field") == "Sky" or float(dg["y"]) > 450.0 else (2 if dg.get("field") == "MinusField" or float(dg["y"]) < -150.0 else 0)
        markers.append((4, layer, float(dg["x"]), float(dg["y"]), float(dg["z"]), c_escape(dg["id"]), c_escape(dg["name"]), "Donjon majeur"))

    for ct in data.get("cities", []):
        markers.append((5, 0, float(ct["x"]), float(ct["y"]), float(ct["z"]), c_escape(ct["id"]), c_escape(ct["name"]), "Village / Cité"))

    for st in data.get("stables", []):
        markers.append((6, 0, float(st["x"]), float(st["y"]), float(st["z"]), c_escape(st["id"]), c_escape(st["name"]), "Relais d'Hyrule"))

    for cv in data.get("caves", []):
        layer = 1 if float(cv["y"]) > 550.0 else 0
        markers.append((7, layer, float(cv["x"]), float(cv["y"]), float(cv["z"]), c_escape(cv["id"]), c_escape(cv["name"]), "Entrée de grotte"))

    # Add Koroks (sampled or full; let's include all 900 in a compact Korok table and top 150 in markers or separate array)
    koroks = []
    for kr in data.get("koroks", []):
        x, y, z = float(kr["x"]), float(kr["y"]), float(kr["z"])
        layer = 1 if y > 550.0 else 0
        koroks.append((layer, int(kr.get("type", 1)), x, y, z))

    # Items table
    items_list = []
    for actor_id, info in sorted(data.get("items", {}).items()):
        name = info.get("name", actor_id)
        desc = info.get("desc", "")
        cat = info.get("cat", "Material")
        recover = int(info.get("recover", 0))
        price = int(info.get("price", 0))
        life = int(info.get("life", 0))
        has_icon = 1 if actor_id in existing_icons else 0
        # Truncate desc to 200 chars to keep header clean and readable on 5" screen
        if len(desc) > 220:
            desc = desc[:217] + "..."
        items_list.append((c_escape(actor_id), c_escape(name), c_escape(cat), c_escape(desc), recover, price, life, has_icon))

    # Quests table
    quests_list = []
    for q in data.get("quests", []):
        qid = c_escape(q.get("id", ""))
        qname = c_escape(q.get("name", qid))
        qdesc = c_escape(q.get("desc", ""))
        if len(qdesc) > 260:
            qdesc = qdesc[:257] + "..."
        # Infer quest category from ID/name
        qcat = 3 # Adventures / Side quests
        if any(k in qid for k in ("Main", "Sage", "FindPrincess", "DragonTears", "DefeatGanon", "HyruleCastle", "RegionalPhenomena", "FifthSage", "MasterSword")):
            qcat = 0 # Main Quests
        elif "Dungeon" in qid or "Shrine" in qid or "Sanctuaire" in qname:
            qcat = 1 # Shrine Quests
        elif "Hatago" in qid or "Newspaper" in qid or "Fairy" in qid or "Well" in qid or "Cave" in qid:
            qcat = 2 # Side Adventures (Missions)
        quests_list.append((qid, qname, qdesc, qcat))

    lines = [
        "// Auto-generated from TOTK RomFS (1.1.0 + 1.2.0 update) - DO NOT EDIT",
        "#pragma once",
        "#include <cstdint>",
        "#include <cstddef>",
        "",
        "namespace totk_data {",
        "",
        "enum MarkerKind : uint8_t {",
        "  KIND_SHRINE = 0,",
        "  KIND_LIGHTROOT = 1,",
        "  KIND_TOWER = 2,",
        "  KIND_TEAR = 3,",
        "  KIND_DUNGEON = 4,",
        "  KIND_CITY = 5,",
        "  KIND_STABLE = 6,",
        "  KIND_CAVE = 7,",
        "  KIND_KOROK = 8",
        "};",
        "",
        "enum MapLayer : uint8_t {",
        "  LAYER_SURFACE = 0,",
        "  LAYER_SKY = 1,",
        "  LAYER_DEPTHS = 2",
        "};",
        "",
        "struct MarkerInfo {",
        "  uint8_t kind;",
        "  uint8_t layer;",
        "  float x;",
        "  float y;",
        "  float z;",
        "  const char* id;",
        "  const char* name;",
        "  const char* sub;",
        "};",
        "",
        "struct KorokInfo {",
        "  uint8_t layer;",
        "  uint8_t type;",
        "  float x;",
        "  float y;",
        "  float z;",
        "};",
        "",
        "struct ItemInfo {",
        "  const char* actor;",
        "  const char* name_fr;",
        "  const char* category;",
        "  const char* desc_fr;",
        "  int16_t recover;",
        "  int16_t price;",
        "  int16_t life;",
        "  uint8_t has_icon;",
        "};",
        "",
        "struct QuestInfo {",
        "  const char* id;",
        "  const char* name_fr;",
        "  const char* desc_fr;",
        "  uint8_t category; // 0=Principales, 1=Sanctuaires, 2=Missions, 3=Quetes",
        "};",
        "",
        f"inline constexpr size_t kMarkerCount = {len(markers)};",
        "inline const MarkerInfo kMarkers[] = {",
    ]

    for kind, layer, x, y, z, mid, mname, msub in markers:
        lines.append(f'  {{{kind}, {layer}, {x:.1f}f, {y:.1f}f, {z:.1f}f, "{mid}", "{mname}", "{msub}"}},')
    lines.append("};")
    lines.append("")

    lines.append(f"inline constexpr size_t kKorokCount = {len(koroks)};")
    lines.append("inline const KorokInfo kKoroks[] = {")
    for layer, ktype, x, y, z in koroks:
        lines.append(f"  {{{layer}, {ktype}, {x:.1f}f, {y:.1f}f, {z:.1f}f}},")
    lines.append("};")
    lines.append("")

    lines.append(f"inline constexpr size_t kItemCount = {len(items_list)};")
    lines.append("inline const ItemInfo kItems[] = {")
    for actor, name_fr, cat, desc_fr, recover, price, life, has_icon in items_list:
        lines.append(f'  {{"{actor}", "{name_fr}", "{cat}", "{desc_fr}", {recover}, {price}, {life}, {has_icon}}},')
    lines.append("};")
    lines.append("")

    lines.append(f"inline constexpr size_t kQuestCount = {len(quests_list)};")
    lines.append("inline const QuestInfo kQuests[] = {")
    for qid, qname, qdesc, qcat in quests_list:
        lines.append(f'  {{"{qid}", "{qname}", "{qdesc}", {qcat}}},')
    lines.append("};")
    lines.append("")
    lines.append("} // namespace totk_data")
    lines.append("")

    with open(OUT_H, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    print(f"Wrote {OUT_H}: {len(markers)} markers, {len(koroks)} koroks, {len(items_list)} items, {len(quests_list)} quests.")

if __name__ == "__main__":
    main()
