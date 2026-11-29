import os
import sys

sys.path.insert(0, r"eden-duo-companions/tools/totk")
from byml_msbt import BymlParser

pouch = BymlParser(open(r"totk_extracted/PouchActorInfo.byml", "rb").read()).root
attach = BymlParser(open(r"totk_extracted/AttachmentActorInfo.byml", "rb").read()).root
game_act = BymlParser(open(r"totk_extracted/GameActorInfo.byml", "rb").read()).root

# Map actor -> MaxLife
actor_max_life = {}
for r in game_act:
    row_id = r.get("__RowId", "")
    if "MaxLife" in r:
        actor_max_life[row_id] = r["MaxLife"]

equip_list = []
for row in pouch:
    row_id = row.get("__RowId", "")
    cat = row.get("PouchCategory", "")
    if cat in ("Weapon", "Bow", "Shield"):
        perf = row.get("EquipmentPerformance", 0)
        life = actor_max_life.get(row_id, 30)
        equip_list.append((row_id, perf, life))

equip_list.sort(key=lambda x: x[0])

fuse_list = []
for row in attach:
    row_id = row.get("__RowId", "")
    dmg = row.get("AttachmentAdditionalDamage", 0)
    if dmg > 0:
        fuse_list.append((row_id, dmg))

fuse_list.sort(key=lambda x: x[0])

out_h = r"eden-duo-companions/native/modules/totk_combat_data.h"
with open(out_h, "w", encoding="utf-8") as f:
    f.write("""// Auto-generated from TOTK RSDB (PouchActorInfo + AttachmentActorInfo + GameActorInfo)
#pragma once
#include <cstdint>
#include <cstring>
#include <cstddef>

namespace totk_combat {

struct PerfEntry {
    const char* actor;
    int16_t val;
};

struct EquipEntry {
    const char* actor;
    int16_t perf;
    int16_t life;
};

inline const EquipEntry kEquipData[] = {
""")
    for actor, p, l in equip_list:
        f.write(f'    {{"{actor}", {p}, {l}}},\n')
    f.write(f"""}};
inline constexpr size_t kEquipDataCount = {len(equip_list)};

inline const PerfEntry kFuseDamage[] = {{
""")
    for actor, dmg in fuse_list:
        f.write(f'    {{"{actor}", {dmg}}},\n')
    f.write(f"""}};
inline constexpr size_t kFuseDamageCount = {len(fuse_list)};

inline const EquipEntry* FindEquipData(const char* actor) {{
    if (!actor || !actor[0]) return nullptr;
    size_t lo = 0, hi = kEquipDataCount;
    while (lo < hi) {{
        size_t mid = lo + (hi - lo) / 2;
        int cmp = std::strcmp(kEquipData[mid].actor, actor);
        if (cmp == 0) return &kEquipData[mid];
        if (cmp < 0) lo = mid + 1;
        else hi = mid;
    }}
    return nullptr;
}}

inline int GetEquipBasePerformance(const char* actor) {{
    const auto* e = FindEquipData(actor);
    return e ? e->perf : 0;
}}

inline int GetEquipBaseLife(const char* actor) {{
    const auto* e = FindEquipData(actor);
    return e ? e->life : 30;
}}

inline int GetAttachmentDamage(const char* actor) {{
    if (!actor || !actor[0]) return 0;
    size_t lo = 0, hi = kFuseDamageCount;
    while (lo < hi) {{
        size_t mid = lo + (hi - lo) / 2;
        int cmp = std::strcmp(kFuseDamage[mid].actor, actor);
        if (cmp == 0) return kFuseDamage[mid].val;
        if (cmp < 0) lo = mid + 1;
        else hi = mid;
    }}
    return 0;
}}

}} // namespace totk_combat
""")

print(f"Generated {out_h} with {len(equip_list)} equip entries and {len(fuse_list)} fuse entries.")
