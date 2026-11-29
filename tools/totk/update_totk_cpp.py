import os

cpp_path = r"eden-duo-companions/native/modules/0100F2C0115B6000.cpp"
with open(cpp_path, "r", encoding="utf-8", errors="ignore") as f:
    code = f.read()

# 1. Update PouchEntry
old_pouch_entry = """struct PouchEntry {
    std::string actor;
    std::string name_fr;
    std::string desc_fr;
    std::string icon;
    std::string fuse_actor;
    std::string fuse_name;
    s32 value{0};
    s32 base_power{0};
    s32 fuse_power{0};
    s32 total_power{0};
    s32 recover{0};
    s32 price{0};
    bool equipped{false};
};"""

new_pouch_entry = """struct PouchEntry {
    std::string actor;
    std::string name_fr;
    std::string desc_fr;
    std::string icon;
    std::string fuse_actor;
    std::string fuse_name;
    std::string fuse_icon;
    s32 value{0};
    s32 base_power{0};
    s32 fuse_power{0};
    s32 total_power{0};
    s32 max_life{30};
    s32 cur_life{30};
    s32 dur_pct{100};
    s32 recover{0};
    s32 price{0};
    bool equipped{false};
    bool is_breaking{false};
    bool has_fuse{false};
};"""

assert old_pouch_entry in code, "Failed to find old_pouch_entry"
code = code.replace(old_pouch_entry, new_pouch_entry)

# 2. Update TotkState equipped gear & equip hold fields
old_gear = """    // Equipped Gear
    // Equipped Gear
    std::string eq_weapon_actor;
    std::string eq_weapon_fuse_actor;
    std::string eq_weapon_name{"Épée de légende"};
    std::string eq_weapon_icon{"module:totk:icon/Weapon_Sword_070"};
    s64 eq_weapon_life{40};
    std::string eq_bow_actor;
    std::string eq_bow_name{"Arc de l'aigle"};
    std::string eq_bow_icon{"module:totk:icon/Weapon_Bow_038"};
    s64 eq_bow_life{60};
    std::string eq_shield_actor;
    std::string eq_shield_fuse_actor;
    std::string eq_shield_name{"Bouclier d'Hylia"};
    std::string eq_shield_icon{"module:totk:icon/Weapon_Shield_030"};
    s64 eq_shield_life{800};"""

if old_gear not in code:
    # Look for variant with replacement characters
    import re
    m = re.search(r'// Equipped Gear\s+// Equipped Gear.*?s64 eq_shield_life\{800\};', code, re.DOTALL)
    assert m is not None, "Failed to find regex for equipped gear"
    old_gear = m.group(0)

new_gear = """    // Equipped Gear
    std::string eq_weapon_actor;
    std::string eq_weapon_fuse_actor;
    std::string eq_weapon_fuse_icon;
    std::string eq_weapon_name{"Épée de légende"};
    std::string eq_weapon_icon{"module:totk:icon/Weapon_Sword_070"};
    s64 eq_weapon_life{40};
    s64 eq_weapon_max_life{40};
    s64 eq_weapon_dur_pct{100};
    s64 eq_weapon_is_breaking{0};
    s64 eq_weapon_power{30};

    std::string eq_bow_actor;
    std::string eq_bow_name{"Arc de l'aigle"};
    std::string eq_bow_icon{"module:totk:icon/Weapon_Bow_038"};
    s64 eq_bow_life{60};
    s64 eq_bow_max_life{60};
    s64 eq_bow_dur_pct{100};
    s64 eq_bow_is_breaking{0};
    s64 eq_bow_power{28};

    std::string eq_shield_actor;
    std::string eq_shield_fuse_actor;
    std::string eq_shield_fuse_icon;
    std::string eq_shield_name{"Bouclier d'Hylia"};
    std::string eq_shield_icon{"module:totk:icon/Weapon_Shield_030"};
    s64 eq_shield_life{800};
    s64 eq_shield_max_life{800};
    s64 eq_shield_dur_pct{100};
    s64 eq_shield_is_breaking{0};
    s64 eq_shield_guard{90};

    // Equip Hold Override (holds selection for 4s and continuously writes to guest DS)
    s32 equip_hold_ticks[3]{0, 0, 0};
    s32 pending_equip_idx[3]{-1, -1, -1};"""

code = code.replace(old_gear, new_gear)

# 3. Update PopulatePouchCategory item population
old_pop = """            e.base_power = totk_combat::GetEquipBasePerformance(actor.c_str());
            e.total_power = e.base_power + e.fuse_power;
            e.recover = info ? info->recover : 0;
            e.price = info ? info->price : 0;
            e.equipped = (!equipped_actor.empty() && actor == equipped_actor);
            entries.push_back(std::move(e));"""

new_pop = """            e.base_power = totk_combat::GetEquipBasePerformance(actor.c_str());
            e.total_power = e.base_power + e.fuse_power;
            e.has_fuse = !e.fuse_actor.empty();
            if (e.has_fuse) {
                const auto* finfo = FindItemInfo(e.fuse_actor.c_str());
                e.fuse_icon = GetItemIconPath(e.fuse_actor.c_str(), finfo, 4);
            } else {
                e.fuse_icon = "";
            }
            s32 base_life = totk_combat::GetEquipBaseLife(actor.c_str());
            if (base_life <= 0) base_life = 30;
            e.max_life = base_life + (e.has_fuse ? 25 : 0);
            e.cur_life = (cat <= 2) ? e.value : 1;
            if (e.cur_life > e.max_life) e.max_life = e.cur_life;
            e.dur_pct = (e.max_life > 0) ? std::clamp<s32>((e.cur_life * 100) / e.max_life, 0, 100) : 100;
            e.is_breaking = (cat <= 2 && e.cur_life <= 3);
            e.recover = info ? info->recover : 0;
            e.price = info ? info->price : 0;
            e.equipped = (!equipped_actor.empty() && actor == equipped_actor);
            entries.push_back(std::move(e));"""

assert old_pop in code, "Failed to find old_pop"
code = code.replace(old_pop, new_pop)

# 4. Update EquipPouchItem
old_equip_fn = """    void EquipPouchItem(const EdenDsmodHostApi& h, int tab, size_t item_idx) {
        if (tab < 0 || tab > 2) return;
        auto& items = state_.pouch[tab];
        if (item_idx >= items.size()) return;
        const auto& it = items[item_idx];
        if (it.actor.empty()) return;

        for (size_t k = 0; k < items.size(); ++k) {
            items[k].equipped = (k == item_idx);
        }

        const u64 ds = totk_mem::FindDataStore(h, state_.cached_mgr_addr);
        const s32 s32_idx = static_cast<s32>(item_idx);
        if (tab == 0) {
            state_.eq_weapon_actor = it.actor;
            state_.eq_weapon_name = it.name_fr;
            state_.eq_weapon_icon = it.icon;
            state_.eq_weapon_life = it.value;
            state_.eq_weapon_fuse_actor = it.fuse_actor;
            if (ds >= 0x100000 && h.write_memory) {
                totk_mem::WriteIntArrayElement(h, ds, 0xb80e3dbb, 0, 0, s32_idx, 80);
                totk_mem::WriteString64(h, ds, totk_mem::kHashEquipWeaponName, totk_mem::kHashEquipWeaponAlt, it.actor);
            }
        } else if (tab == 1) {
            state_.eq_bow_actor = it.actor;
            state_.eq_bow_name = it.name_fr;
            state_.eq_bow_icon = it.icon;
            state_.eq_bow_life = it.value;
            if (ds >= 0x100000 && h.write_memory) {
                totk_mem::WriteIntArrayElement(h, ds, 0x2cf18d2b, 0, 0, s32_idx, 51);
                totk_mem::WriteString64(h, ds, totk_mem::kHashEquipBowName, totk_mem::kHashEquipBowAlt, it.actor);
            }
        } else if (tab == 2) {
            state_.eq_shield_actor = it.actor;
            state_.eq_shield_name = it.name_fr;
            state_.eq_shield_icon = it.icon;
            state_.eq_shield_life = it.value;
            state_.eq_shield_fuse_actor = it.fuse_actor;
            if (ds >= 0x100000 && h.write_memory) {
                totk_mem::WriteIntArrayElement(h, ds, 0x350ad90e, 0, 0, s32_idx, 68);
                totk_mem::WriteString64(h, ds, totk_mem::kHashEquipShieldName, totk_mem::kHashEquipShieldAlt, it.actor);
            }
        }
    }"""

new_equip_fn = """    void EquipPouchItem(const EdenDsmodHostApi& h, int tab, size_t item_idx) {
        if (tab < 0 || tab > 2) return;
        auto& items = state_.pouch[tab];
        if (item_idx >= items.size()) return;
        const auto& it = items[item_idx];
        if (it.actor.empty()) return;

        for (size_t k = 0; k < items.size(); ++k) {
            items[k].equipped = (k == item_idx);
        }

        const u64 ds = totk_mem::FindDataStore(h, state_.cached_mgr_addr);
        const s32 s32_idx = static_cast<s32>(item_idx);
        state_.equip_hold_ticks[tab] = 240;
        state_.pending_equip_idx[tab] = s32_idx;

        if (tab == 0) {
            state_.eq_weapon_actor = it.actor;
            state_.eq_weapon_name = it.name_fr;
            state_.eq_weapon_icon = it.icon;
            state_.eq_weapon_life = it.cur_life;
            state_.eq_weapon_fuse_actor = it.fuse_actor;
            state_.eq_weapon_fuse_icon = it.fuse_icon;
            state_.eq_weapon_max_life = it.max_life;
            state_.eq_weapon_dur_pct = it.dur_pct;
            state_.eq_weapon_is_breaking = it.is_breaking ? 1 : 0;
            state_.eq_weapon_power = it.total_power;
            if (ds >= 0x100000 && h.write_memory) {
                totk_mem::WriteIntArrayElement(h, ds, 0xb80e3dbb, 0, 0, s32_idx, 80);
                totk_mem::WriteIntArrayElement(h, ds, 0xb80e3dbb, 0, 1, s32_idx, 80);
                totk_mem::WriteString64(h, ds, totk_mem::kHashEquipWeaponName, totk_mem::kHashEquipWeaponAlt, it.actor);
            }
        } else if (tab == 1) {
            state_.eq_bow_actor = it.actor;
            state_.eq_bow_name = it.name_fr;
            state_.eq_bow_icon = it.icon;
            state_.eq_bow_life = it.cur_life;
            state_.eq_bow_max_life = it.max_life;
            state_.eq_bow_dur_pct = it.dur_pct;
            state_.eq_bow_is_breaking = it.is_breaking ? 1 : 0;
            state_.eq_bow_power = it.total_power;
            if (ds >= 0x100000 && h.write_memory) {
                totk_mem::WriteIntArrayElement(h, ds, 0x2cf18d2b, 0, 0, s32_idx, 51);
                totk_mem::WriteIntArrayElement(h, ds, 0x2cf18d2b, 0, 1, s32_idx, 51);
                totk_mem::WriteString64(h, ds, totk_mem::kHashEquipBowName, totk_mem::kHashEquipBowAlt, it.actor);
            }
        } else if (tab == 2) {
            state_.eq_shield_actor = it.actor;
            state_.eq_shield_name = it.name_fr;
            state_.eq_shield_icon = it.icon;
            state_.eq_shield_life = it.cur_life;
            state_.eq_shield_fuse_actor = it.fuse_actor;
            state_.eq_shield_fuse_icon = it.fuse_icon;
            state_.eq_shield_max_life = it.max_life;
            state_.eq_shield_dur_pct = it.dur_pct;
            state_.eq_shield_is_breaking = it.is_breaking ? 1 : 0;
            state_.eq_shield_guard = it.total_power;
            if (ds >= 0x100000 && h.write_memory) {
                totk_mem::WriteIntArrayElement(h, ds, 0x350ad90e, 0, 0, s32_idx, 68);
                totk_mem::WriteIntArrayElement(h, ds, 0x350ad90e, 0, 1, s32_idx, 68);
                totk_mem::WriteString64(h, ds, totk_mem::kHashEquipShieldName, totk_mem::kHashEquipShieldAlt, it.actor);
            }
        }
    }"""

assert old_equip_fn in code, "Failed to find old_equip_fn"
code = code.replace(old_equip_fn, new_equip_fn)

# 5. Update Real-time resolution in ReadLiveGameMemory
old_res = """        // Real-time Equipped Gear Resolution from EquipIndex IntArrays
        std::vector<s32> eq_wpn_arr, eq_bow_arr, eq_shd_arr;
        if (totk_mem::ReadIntArray(h, ds, 0xb80e3dbb, 0, eq_wpn_arr, 4, 80) && !eq_wpn_arr.empty()) {
            s32 wi = eq_wpn_arr[0];
            if (wi >= 0 && wi < static_cast<s32>(state_.pouch[0].size())) {
                for (size_t k = 0; k < state_.pouch[0].size(); ++k) state_.pouch[0][k].equipped = (static_cast<s32>(k) == wi);
                const auto& it = state_.pouch[0][wi];
                state_.eq_weapon_actor = it.actor;
                state_.eq_weapon_name = it.name_fr;
                state_.eq_weapon_icon = it.icon;
                state_.eq_weapon_life = it.value;
                state_.eq_weapon_fuse_actor = it.fuse_actor;
            }
        }
        if (totk_mem::ReadIntArray(h, ds, 0x2cf18d2b, 0, eq_bow_arr, 4, 51) && !eq_bow_arr.empty()) {
            s32 bi = eq_bow_arr[0];
            if (bi >= 0 && bi < static_cast<s32>(state_.pouch[1].size())) {
                for (size_t k = 0; k < state_.pouch[1].size(); ++k) state_.pouch[1][k].equipped = (static_cast<s32>(k) == bi);
                const auto& it = state_.pouch[1][bi];
                state_.eq_bow_actor = it.actor;
                state_.eq_bow_name = it.name_fr;
                state_.eq_bow_icon = it.icon;
                state_.eq_bow_life = it.value;
            }
        }
        if (totk_mem::ReadIntArray(h, ds, 0x350ad90e, 0, eq_shd_arr, 4, 68) && !eq_shd_arr.empty()) {
            s32 si = eq_shd_arr[0];
            if (si >= 0 && si < static_cast<s32>(state_.pouch[2].size())) {
                for (size_t k = 0; k < state_.pouch[2].size(); ++k) state_.pouch[2][k].equipped = (static_cast<s32>(k) == si);
                const auto& it = state_.pouch[2][si];
                state_.eq_shield_actor = it.actor;
                state_.eq_shield_name = it.name_fr;
                state_.eq_shield_icon = it.icon;
                state_.eq_shield_life = it.value;
                state_.eq_shield_fuse_actor = it.fuse_actor;
            }
        }"""

new_res = """        // Real-time Equipped Gear Resolution from EquipIndex IntArrays with Stickiness
        if (state_.equip_hold_ticks[0] > 0) {
            state_.equip_hold_ticks[0]--;
            const s32 wi = state_.pending_equip_idx[0];
            if (wi >= 0 && wi < static_cast<s32>(state_.pouch[0].size())) {
                for (size_t k = 0; k < state_.pouch[0].size(); ++k) state_.pouch[0][k].equipped = (static_cast<s32>(k) == wi);
                const auto& it = state_.pouch[0][wi];
                state_.eq_weapon_actor = it.actor;
                state_.eq_weapon_name = it.name_fr;
                state_.eq_weapon_icon = it.icon;
                state_.eq_weapon_life = it.cur_life;
                state_.eq_weapon_fuse_actor = it.fuse_actor;
                state_.eq_weapon_fuse_icon = it.fuse_icon;
                state_.eq_weapon_max_life = it.max_life;
                state_.eq_weapon_dur_pct = it.dur_pct;
                state_.eq_weapon_is_breaking = it.is_breaking ? 1 : 0;
                state_.eq_weapon_power = it.total_power;
            }
            if (ds >= 0x100000 && h.write_memory) {
                totk_mem::WriteIntArrayElement(h, ds, 0xb80e3dbb, 0, 0, wi, 80);
                totk_mem::WriteIntArrayElement(h, ds, 0xb80e3dbb, 0, 1, wi, 80);
                if (!state_.eq_weapon_actor.empty()) {
                    totk_mem::WriteString64(h, ds, totk_mem::kHashEquipWeaponName, totk_mem::kHashEquipWeaponAlt, state_.eq_weapon_actor);
                }
            }
        } else {
            std::vector<s32> eq_wpn_arr;
            if (totk_mem::ReadIntArray(h, ds, 0xb80e3dbb, 0, eq_wpn_arr, 4, 80) && !eq_wpn_arr.empty()) {
                s32 wi = eq_wpn_arr[0];
                if (wi >= 0 && wi < static_cast<s32>(state_.pouch[0].size())) {
                    for (size_t k = 0; k < state_.pouch[0].size(); ++k) state_.pouch[0][k].equipped = (static_cast<s32>(k) == wi);
                    const auto& it = state_.pouch[0][wi];
                    state_.eq_weapon_actor = it.actor;
                    state_.eq_weapon_name = it.name_fr;
                    state_.eq_weapon_icon = it.icon;
                    state_.eq_weapon_life = it.cur_life;
                    state_.eq_weapon_fuse_actor = it.fuse_actor;
                    state_.eq_weapon_fuse_icon = it.fuse_icon;
                    state_.eq_weapon_max_life = it.max_life;
                    state_.eq_weapon_dur_pct = it.dur_pct;
                    state_.eq_weapon_is_breaking = it.is_breaking ? 1 : 0;
                    state_.eq_weapon_power = it.total_power;
                }
            }
        }

        if (state_.equip_hold_ticks[1] > 0) {
            state_.equip_hold_ticks[1]--;
            const s32 bi = state_.pending_equip_idx[1];
            if (bi >= 0 && bi < static_cast<s32>(state_.pouch[1].size())) {
                for (size_t k = 0; k < state_.pouch[1].size(); ++k) state_.pouch[1][k].equipped = (static_cast<s32>(k) == bi);
                const auto& it = state_.pouch[1][bi];
                state_.eq_bow_actor = it.actor;
                state_.eq_bow_name = it.name_fr;
                state_.eq_bow_icon = it.icon;
                state_.eq_bow_life = it.cur_life;
                state_.eq_bow_max_life = it.max_life;
                state_.eq_bow_dur_pct = it.dur_pct;
                state_.eq_bow_is_breaking = it.is_breaking ? 1 : 0;
                state_.eq_bow_power = it.total_power;
            }
            if (ds >= 0x100000 && h.write_memory) {
                totk_mem::WriteIntArrayElement(h, ds, 0x2cf18d2b, 0, 0, bi, 51);
                totk_mem::WriteIntArrayElement(h, ds, 0x2cf18d2b, 0, 1, bi, 51);
                if (!state_.eq_bow_actor.empty()) {
                    totk_mem::WriteString64(h, ds, totk_mem::kHashEquipBowName, totk_mem::kHashEquipBowAlt, state_.eq_bow_actor);
                }
            }
        } else {
            std::vector<s32> eq_bow_arr;
            if (totk_mem::ReadIntArray(h, ds, 0x2cf18d2b, 0, eq_bow_arr, 4, 51) && !eq_bow_arr.empty()) {
                s32 bi = eq_bow_arr[0];
                if (bi >= 0 && bi < static_cast<s32>(state_.pouch[1].size())) {
                    for (size_t k = 0; k < state_.pouch[1].size(); ++k) state_.pouch[1][k].equipped = (static_cast<s32>(k) == bi);
                    const auto& it = state_.pouch[1][bi];
                    state_.eq_bow_actor = it.actor;
                    state_.eq_bow_name = it.name_fr;
                    state_.eq_bow_icon = it.icon;
                    state_.eq_bow_life = it.cur_life;
                    state_.eq_bow_max_life = it.max_life;
                    state_.eq_bow_dur_pct = it.dur_pct;
                    state_.eq_bow_is_breaking = it.is_breaking ? 1 : 0;
                    state_.eq_bow_power = it.total_power;
                }
            }
        }

        if (state_.equip_hold_ticks[2] > 0) {
            state_.equip_hold_ticks[2]--;
            const s32 si = state_.pending_equip_idx[2];
            if (si >= 0 && si < static_cast<s32>(state_.pouch[2].size())) {
                for (size_t k = 0; k < state_.pouch[2].size(); ++k) state_.pouch[2][k].equipped = (static_cast<s32>(k) == si);
                const auto& it = state_.pouch[2][si];
                state_.eq_shield_actor = it.actor;
                state_.eq_shield_name = it.name_fr;
                state_.eq_shield_icon = it.icon;
                state_.eq_shield_life = it.cur_life;
                state_.eq_shield_fuse_actor = it.fuse_actor;
                state_.eq_shield_fuse_icon = it.fuse_icon;
                state_.eq_shield_max_life = it.max_life;
                state_.eq_shield_dur_pct = it.dur_pct;
                state_.eq_shield_is_breaking = it.is_breaking ? 1 : 0;
                state_.eq_shield_guard = it.total_power;
            }
            if (ds >= 0x100000 && h.write_memory) {
                totk_mem::WriteIntArrayElement(h, ds, 0x350ad90e, 0, 0, si, 68);
                totk_mem::WriteIntArrayElement(h, ds, 0x350ad90e, 0, 1, si, 68);
                if (!state_.eq_shield_actor.empty()) {
                    totk_mem::WriteString64(h, ds, totk_mem::kHashEquipShieldName, totk_mem::kHashEquipShieldAlt, state_.eq_shield_actor);
                }
            }
        } else {
            std::vector<s32> eq_shd_arr;
            if (totk_mem::ReadIntArray(h, ds, 0x350ad90e, 0, eq_shd_arr, 4, 68) && !eq_shd_arr.empty()) {
                s32 si = eq_shd_arr[0];
                if (si >= 0 && si < static_cast<s32>(state_.pouch[2].size())) {
                    for (size_t k = 0; k < state_.pouch[2].size(); ++k) state_.pouch[2][k].equipped = (static_cast<s32>(k) == si);
                    const auto& it = state_.pouch[2][si];
                    state_.eq_shield_actor = it.actor;
                    state_.eq_shield_name = it.name_fr;
                    state_.eq_shield_icon = it.icon;
                    state_.eq_shield_life = it.cur_life;
                    state_.eq_shield_fuse_actor = it.fuse_actor;
                    state_.eq_shield_fuse_icon = it.fuse_icon;
                    state_.eq_shield_max_life = it.max_life;
                    state_.eq_shield_dur_pct = it.dur_pct;
                    state_.eq_shield_is_breaking = it.is_breaking ? 1 : 0;
                    state_.eq_shield_guard = it.total_power;
                }
            }
        }"""

assert old_res in code, "Failed to find old_res"
code = code.replace(old_res, new_res)

# 6. Update quest status labels in quest poll loop
old_quest_status = """                if (step_val == 1275749364 || step_val == 5 || step_val == 6) {
                    state_.quest_cache[qi].priority = 2; // TERMINÉE
                    state_.quest_cache[qi].status_label = "✓ TERMINÉE";
                    state_.quest_cache[qi].status_col = "#FF607078";
                    state_.quest_cache[qi].name_col = "#FF7E8C96";
                } else if (step_val == 398436934 || (step_val != 1471695344 && step_val != 0)) {
                    state_.quest_cache[qi].priority = 0; // EN COURS
                    state_.quest_cache[qi].status_label = "★ EN COURS";
                    state_.quest_cache[qi].status_col = "#FFFFD43F";
                    state_.quest_cache[qi].name_col = "#FFFFFFFF";
                } else {
                    state_.quest_cache[qi].priority = 1; // NON COMMENCÉE
                    state_.quest_cache[qi].status_label = "○ NON COMMENCÉE";
                    state_.quest_cache[qi].status_col = "#FF7A8490";
                    state_.quest_cache[qi].name_col = "#FFD0C8B8";
                }
            } else {
                state_.quest_cache[qi].priority = 1; // NON COMMENCÉE
                state_.quest_cache[qi].status_label = "○ NON COMMENCÉE";
                state_.quest_cache[qi].status_col = "#FF7A8490";
                state_.quest_cache[qi].name_col = "#FFD0C8B8";
            }"""

if old_quest_status not in code:
    import re
    m = re.search(r'if \(step_val == 1275749364.*?state_\.quest_cache\[qi\]\.name_col = "#FFD0C8B8";\s+\}', code, re.DOTALL)
    assert m is not None, "Failed to find quest status regex"
    old_quest_status = m.group(0)

new_quest_status = """                if (step_val == 1275749364 || step_val == 5 || step_val == 6) {
                    state_.quest_cache[qi].priority = 2; // TERMINÉE
                    state_.quest_cache[qi].status_label = "TERMINÉE";
                    state_.quest_cache[qi].status_col = "#FF607078";
                    state_.quest_cache[qi].name_col = "#FF7E8C96";
                } else if (step_val == 398436934 || (step_val != 1471695344 && step_val != 0)) {
                    state_.quest_cache[qi].priority = 0; // EN COURS
                    state_.quest_cache[qi].status_label = "EN COURS";
                    state_.quest_cache[qi].status_col = "#FFFFD43F";
                    state_.quest_cache[qi].name_col = "#FFFFFFFF";
                } else {
                    state_.quest_cache[qi].priority = 1; // NON COMMENCÉE
                    state_.quest_cache[qi].status_label = "NON COMMENCÉE";
                    state_.quest_cache[qi].status_col = "#FF7A8490";
                    state_.quest_cache[qi].name_col = "#FFD0C8B8";
                }
            } else {
                state_.quest_cache[qi].priority = 1; // NON COMMENCÉE
                state_.quest_cache[qi].status_label = "NON COMMENCÉE";
                state_.quest_cache[qi].status_col = "#FF7A8490";
                state_.quest_cache[qi].name_col = "#FFD0C8B8";
            }"""

code = code.replace(old_quest_status, new_quest_status)

# 7. Update PublishAll: Page 1 Gear Publishing
old_p1_gear = """        // Page 1 Gear: Weapon with Attack power & Fuse bonus
        h.publish_text(h.userdata, "totk.eq.weapon.name", state_.eq_weapon_name.c_str());
        h.publish_text(h.userdata, "totk.eq.weapon.icon", state_.eq_weapon_icon.c_str());
        int wpn_base = totk_combat::GetEquipBasePerformance(state_.eq_weapon_actor.c_str());
        int wpn_fuse = totk_combat::GetAttachmentDamage(state_.eq_weapon_fuse_actor.c_str());
        int wpn_total = wpn_base + wpn_fuse;
        if (wpn_total > 0) {
            if (wpn_fuse > 0) {
                std::snprintf(buf, sizeof(buf), "ATQ %d (+%d)  |  Dur. %lld",
                              wpn_total, wpn_fuse, static_cast<long long>(state_.eq_weapon_life));
            } else {
                std::snprintf(buf, sizeof(buf), "ATQ %d  |  Dur. %lld",
                              wpn_total, static_cast<long long>(state_.eq_weapon_life));
            }
        } else {
            std::snprintf(buf, sizeof(buf), "Dur. %lld", static_cast<long long>(state_.eq_weapon_life));
        }
        h.publish_text(h.userdata, "totk.eq.weapon.stat", buf);

        // Page 1 Gear: Bow with Durability + Arrows
        h.publish_text(h.userdata, "totk.eq.bow.name", state_.eq_bow_name.c_str());
        h.publish_text(h.userdata, "totk.eq.bow.icon", state_.eq_bow_icon.c_str());
        int bow_base = totk_combat::GetEquipBasePerformance(state_.eq_bow_actor.c_str());
        if (state_.eq_bow_life > 0) {
            if (bow_base > 0) {
                std::snprintf(buf, sizeof(buf), "ATQ %d  |  Dur. %lld  |  x%lld Fl\\xc3\\xa8" "ches",
                              bow_base, static_cast<long long>(state_.eq_bow_life), static_cast<long long>(state_.arrows));
            } else {
                std::snprintf(buf, sizeof(buf), "Dur. %lld  |  x%lld Fl\\xc3\\xa8" "ches",
                              static_cast<long long>(state_.eq_bow_life), static_cast<long long>(state_.arrows));
            }
        } else {
            std::snprintf(buf, sizeof(buf), "x%lld Fl\\xc3\\xa8" "ches", static_cast<long long>(state_.arrows));
        }
        h.publish_text(h.userdata, "totk.eq.bow.stat", buf);

        // Page 1 Gear: Shield with Guard & Fuse bonus
        h.publish_text(h.userdata, "totk.eq.shield.name", state_.eq_shield_name.c_str());
        h.publish_text(h.userdata, "totk.eq.shield.icon", state_.eq_shield_icon.c_str());
        int shd_base = totk_combat::GetEquipBasePerformance(state_.eq_shield_actor.c_str());
        int shd_fuse = totk_combat::GetAttachmentDamage(state_.eq_shield_fuse_actor.c_str());
        int shd_total = shd_base + shd_fuse;
        if (shd_total > 0) {
            if (shd_fuse > 0) {
                std::snprintf(buf, sizeof(buf), "Garde %d (+%d)  |  Dur. %lld",
                              shd_total, shd_fuse, static_cast<long long>(state_.eq_shield_life));
            } else {
                std::snprintf(buf, sizeof(buf), "Garde %d  |  Dur. %lld",
                              shd_total, static_cast<long long>(state_.eq_shield_life));
            }
        } else {
            std::snprintf(buf, sizeof(buf), "Dur. %lld", static_cast<long long>(state_.eq_shield_life));
        }
        h.publish_text(h.userdata, "totk.eq.shield.stat", buf);"""

if old_p1_gear not in code:
    import re
    m = re.search(r'// Page 1 Gear: Weapon.*?h\.publish_text\(h\.userdata, "totk\.eq\.shield\.stat", buf\);', code, re.DOTALL)
    assert m is not None, "Failed to find p1_gear regex"
    old_p1_gear = m.group(0)

new_p1_gear = """        // Page 1 Gear: Weapon with separate Name, Attack power, and Durability gauge
        if (!state_.eq_weapon_fuse_actor.empty()) {
            const auto* finfo = FindItemInfo(state_.eq_weapon_fuse_actor.c_str());
            const char* fname = (finfo && finfo->name_fr[0]) ? finfo->name_fr : state_.eq_weapon_fuse_actor.c_str();
            std::snprintf(buf, sizeof(buf), "%s [%s]", state_.eq_weapon_name.c_str(), fname);
            h.publish_text(h.userdata, "totk.eq.weapon.name", buf);
            std::snprintf(buf, sizeof(buf), "PUISSANCE : %lld (+%d)", static_cast<long long>(state_.eq_weapon_power),
                          totk_combat::GetAttachmentDamage(state_.eq_weapon_fuse_actor.c_str()));
        } else {
            h.publish_text(h.userdata, "totk.eq.weapon.name", state_.eq_weapon_name.c_str());
            std::snprintf(buf, sizeof(buf), "PUISSANCE : %lld", static_cast<long long>(state_.eq_weapon_power));
        }
        h.publish_text(h.userdata, "totk.eq.weapon.stat", buf);
        h.publish_text(h.userdata, "totk.eq.weapon.icon", state_.eq_weapon_icon.c_str());
        h.publish_i64(h.userdata, "totk.eq.weapon.has_fuse", !state_.eq_weapon_fuse_actor.empty() ? 1 : 0);
        h.publish_text(h.userdata, "totk.eq.weapon.fuse_icon", state_.eq_weapon_fuse_icon.c_str());
        h.publish_i64(h.userdata, "totk.eq.weapon.dur_pct", state_.eq_weapon_dur_pct);
        h.publish_i64(h.userdata, "totk.eq.weapon.is_breaking", state_.eq_weapon_is_breaking);
        if (state_.eq_weapon_is_breaking) {
            std::snprintf(buf, sizeof(buf), "DUR. %lld/%lld (CRITIQUE !)", static_cast<long long>(state_.eq_weapon_life), static_cast<long long>(state_.eq_weapon_max_life));
        } else {
            std::snprintf(buf, sizeof(buf), "DUR. %lld/%lld", static_cast<long long>(state_.eq_weapon_life), static_cast<long long>(state_.eq_weapon_max_life));
        }
        h.publish_text(h.userdata, "totk.eq.weapon.dur_text", buf);

        // Page 1 Gear: Bow
        h.publish_text(h.userdata, "totk.eq.bow.name", state_.eq_bow_name.c_str());
        h.publish_text(h.userdata, "totk.eq.bow.icon", state_.eq_bow_icon.c_str());
        std::snprintf(buf, sizeof(buf), "PUISSANCE : %lld  |  FLÈCHES : %lld", static_cast<long long>(state_.eq_bow_power), static_cast<long long>(state_.arrows));
        h.publish_text(h.userdata, "totk.eq.bow.stat", buf);
        h.publish_i64(h.userdata, "totk.eq.bow.dur_pct", state_.eq_bow_dur_pct);
        h.publish_i64(h.userdata, "totk.eq.bow.is_breaking", state_.eq_bow_is_breaking);
        if (state_.eq_bow_is_breaking) {
            std::snprintf(buf, sizeof(buf), "DUR. %lld/%lld (CRITIQUE !)", static_cast<long long>(state_.eq_bow_life), static_cast<long long>(state_.eq_bow_max_life));
        } else {
            std::snprintf(buf, sizeof(buf), "DUR. %lld/%lld", static_cast<long long>(state_.eq_bow_life), static_cast<long long>(state_.eq_bow_max_life));
        }
        h.publish_text(h.userdata, "totk.eq.bow.dur_text", buf);

        // Page 1 Gear: Shield
        if (!state_.eq_shield_fuse_actor.empty()) {
            const auto* finfo = FindItemInfo(state_.eq_shield_fuse_actor.c_str());
            const char* fname = (finfo && finfo->name_fr[0]) ? finfo->name_fr : state_.eq_shield_fuse_actor.c_str();
            std::snprintf(buf, sizeof(buf), "%s [%s]", state_.eq_shield_name.c_str(), fname);
            h.publish_text(h.userdata, "totk.eq.shield.name", buf);
            std::snprintf(buf, sizeof(buf), "GARDE : %lld (+%d)", static_cast<long long>(state_.eq_shield_guard),
                          totk_combat::GetAttachmentDamage(state_.eq_shield_fuse_actor.c_str()));
        } else {
            h.publish_text(h.userdata, "totk.eq.shield.name", state_.eq_shield_name.c_str());
            std::snprintf(buf, sizeof(buf), "GARDE : %lld", static_cast<long long>(state_.eq_shield_guard));
        }
        h.publish_text(h.userdata, "totk.eq.shield.stat", buf);
        h.publish_text(h.userdata, "totk.eq.shield.icon", state_.eq_shield_icon.c_str());
        h.publish_i64(h.userdata, "totk.eq.shield.has_fuse", !state_.eq_shield_fuse_actor.empty() ? 1 : 0);
        h.publish_text(h.userdata, "totk.eq.shield.fuse_icon", state_.eq_shield_fuse_icon.c_str());
        h.publish_i64(h.userdata, "totk.eq.shield.dur_pct", state_.eq_shield_dur_pct);
        h.publish_i64(h.userdata, "totk.eq.shield.is_breaking", state_.eq_shield_is_breaking);
        if (state_.eq_shield_is_breaking) {
            std::snprintf(buf, sizeof(buf), "DUR. %lld/%lld (CRITIQUE !)", static_cast<long long>(state_.eq_shield_life), static_cast<long long>(state_.eq_shield_max_life));
        } else {
            std::snprintf(buf, sizeof(buf), "DUR. %lld/%lld", static_cast<long long>(state_.eq_shield_life), static_cast<long long>(state_.eq_shield_max_life));
        }
        h.publish_text(h.userdata, "totk.eq.shield.dur_text", buf);"""

code = code.replace(old_p1_gear, new_p1_gear)

# 8. Update s_inv_keys and continuous scroll array publishing
old_keys_def = """        static const auto s_inv_keys = []() {
            struct InvKeys {
                char vis[32];
                char icon[32];
                char name[32];
                char val[32];
                char eq[32];
                char sel[32];
            };
            std::array<InvKeys, 120> arr{};
            for (size_t i = 0; i < 120; ++i) {
                std::snprintf(arr[i].vis,  sizeof(arr[i].vis),  "totk.inv.item.%zu.vis", i);
                std::snprintf(arr[i].icon, sizeof(arr[i].icon), "totk.inv.item.%zu.icon", i);
                std::snprintf(arr[i].name, sizeof(arr[i].name), "totk.inv.item.%zu.name", i);
                std::snprintf(arr[i].val,  sizeof(arr[i].val),  "totk.inv.item.%zu.val", i);
                std::snprintf(arr[i].eq,   sizeof(arr[i].eq),   "totk.inv.item.%zu.eq", i);
                std::snprintf(arr[i].sel,  sizeof(arr[i].sel),  "totk.inv.item.%zu.sel", i);
            }
            return arr;
        }();"""

new_keys_def = """        static const auto s_inv_keys = []() {
            struct InvKeys {
                char vis[32];
                char icon[32];
                char name[32];
                char val[32];
                char eq[32];
                char sel[32];
                char has_fuse[32];
                char fuse_icon[32];
                char dur_pct[32];
                char is_breaking[32];
                char dur_text[32];
            };
            std::array<InvKeys, 120> arr{};
            for (size_t i = 0; i < 120; ++i) {
                std::snprintf(arr[i].vis,         sizeof(arr[i].vis),         "totk.inv.item.%zu.vis", i);
                std::snprintf(arr[i].icon,        sizeof(arr[i].icon),        "totk.inv.item.%zu.icon", i);
                std::snprintf(arr[i].name,        sizeof(arr[i].name),        "totk.inv.item.%zu.name", i);
                std::snprintf(arr[i].val,         sizeof(arr[i].val),         "totk.inv.item.%zu.val", i);
                std::snprintf(arr[i].eq,          sizeof(arr[i].eq),          "totk.inv.item.%zu.eq", i);
                std::snprintf(arr[i].sel,         sizeof(arr[i].sel),         "totk.inv.item.%zu.sel", i);
                std::snprintf(arr[i].has_fuse,    sizeof(arr[i].has_fuse),    "totk.inv.item.%zu.has_fuse", i);
                std::snprintf(arr[i].fuse_icon,   sizeof(arr[i].fuse_icon),   "totk.inv.item.%zu.fuse_icon", i);
                std::snprintf(arr[i].dur_pct,     sizeof(arr[i].dur_pct),     "totk.inv.item.%zu.dur_pct", i);
                std::snprintf(arr[i].is_breaking, sizeof(arr[i].is_breaking), "totk.inv.item.%zu.is_breaking", i);
                std::snprintf(arr[i].dur_text,    sizeof(arr[i].dur_text),    "totk.inv.item.%zu.dur_text", i);
            }
            return arr;
        }();"""

assert old_keys_def in code, "Failed to find old_keys_def"
code = code.replace(old_keys_def, new_keys_def)

# 9. Update loop publishing s_inv_keys
old_pub_loop = """        // Continuous Scroll Array: publish up to 120 items
        for (size_t i = 0; i < 120; ++i) {
            const auto& k = s_inv_keys[i];
            if (i < items.size()) {
                const auto& it = items[i];
                h.publish_i64(h.userdata, k.vis, 1);
                h.publish_text(h.userdata, k.icon, it.icon.c_str());
                h.publish_text(h.userdata, k.name, it.name_fr.c_str());
                if (tab == 0) {
                    if (it.fuse_power > 0) {
                        std::snprintf(buf, sizeof(buf), "ATQ %d (+%d)  |  Dur. %d", it.total_power, it.fuse_power, it.value);
                    } else if (it.total_power > 0) {
                        std::snprintf(buf, sizeof(buf), "ATQ %d  |  Dur. %d", it.total_power, it.value);
                    } else {
                        std::snprintf(buf, sizeof(buf), "Durabilité : %d", it.value);
                    }
                } else if (tab == 1) {
                    if (it.total_power > 0) {
                        std::snprintf(buf, sizeof(buf), "ATQ %d  |  Dur. %d", it.total_power, it.value);
                    } else {
                        std::snprintf(buf, sizeof(buf), "Durabilité : %d", it.value);
                    }
                } else if (tab == 2) {
                    if (it.fuse_power > 0) {
                        std::snprintf(buf, sizeof(buf), "Garde %d (+%d)  |  Dur. %d", it.total_power, it.fuse_power, it.value);
                    } else if (it.total_power > 0) {
                        std::snprintf(buf, sizeof(buf), "Garde %d  |  Dur. %d", it.total_power, it.value);
                    } else {
                        std::snprintf(buf, sizeof(buf), "Durabilité : %d", it.value);
                    }
                } else if (tab == 3) {
                    std::snprintf(buf, sizeof(buf), "Armure");
                } else if (tab == 4) {
                    int mat_fuse = totk_combat::GetAttachmentDamage(it.actor.c_str());
                    if (mat_fuse > 0) {
                        std::snprintf(buf, sizeof(buf), "x%d  |  +%d ATQ", it.value, mat_fuse);
                    } else {
                        std::snprintf(buf, sizeof(buf), "x%d", it.value);
                    }
                } else {
                    std::snprintf(buf, sizeof(buf), "x%d", it.value);
                }
                h.publish_text(h.userdata, k.val, buf);
                h.publish_i64(h.userdata, k.eq, it.equipped ? 1 : 0);
                h.publish_i64(h.userdata, k.sel, (static_cast<s64>(i) == state_.inv_selected) ? 1 : 0);
            } else {
                h.publish_i64(h.userdata, k.vis, 0);
                h.publish_i64(h.userdata, k.eq, 0);
                h.publish_i64(h.userdata, k.sel, 0);
            }
        }"""

if old_pub_loop not in code:
    import re
    m = re.search(r'// Continuous Scroll Array: publish up to 120 items.*?h\.publish_i64\(h\.userdata, k\.sel, 0\);\s+\}', code, re.DOTALL)
    assert m is not None, "Failed to find pub_loop regex"
    old_pub_loop = m.group(0)

new_pub_loop = """        // Continuous Scroll Array: publish up to 120 items
        for (size_t i = 0; i < 120; ++i) {
            const auto& k = s_inv_keys[i];
            if (i < items.size()) {
                const auto& it = items[i];
                h.publish_i64(h.userdata, k.vis, 1);
                h.publish_text(h.userdata, k.icon, it.icon.c_str());
                h.publish_text(h.userdata, k.name, it.name_fr.c_str());
                if (tab == 0) {
                    if (it.fuse_power > 0) {
                        std::snprintf(buf, sizeof(buf), "ATQ %d (+%d)", it.total_power, it.fuse_power);
                    } else if (it.total_power > 0) {
                        std::snprintf(buf, sizeof(buf), "ATQ %d", it.total_power);
                    } else {
                        buf[0] = '\\0';
                    }
                } else if (tab == 1) {
                    if (it.total_power > 0) {
                        std::snprintf(buf, sizeof(buf), "ATQ %d", it.total_power);
                    } else {
                        buf[0] = '\\0';
                    }
                } else if (tab == 2) {
                    if (it.fuse_power > 0) {
                        std::snprintf(buf, sizeof(buf), "GARDE %d (+%d)", it.total_power, it.fuse_power);
                    } else if (it.total_power > 0) {
                        std::snprintf(buf, sizeof(buf), "GARDE %d", it.total_power);
                    } else {
                        buf[0] = '\\0';
                    }
                } else if (tab == 3) {
                    std::snprintf(buf, sizeof(buf), "Armure");
                } else if (tab == 4) {
                    int mat_fuse = totk_combat::GetAttachmentDamage(it.actor.c_str());
                    if (mat_fuse > 0) {
                        std::snprintf(buf, sizeof(buf), "x%d  |  +%d ATQ", it.value, mat_fuse);
                    } else {
                        std::snprintf(buf, sizeof(buf), "x%d", it.value);
                    }
                } else {
                    std::snprintf(buf, sizeof(buf), "x%d", it.value);
                }
                h.publish_text(h.userdata, k.val, buf);
                h.publish_i64(h.userdata, k.eq, it.equipped ? 1 : 0);
                h.publish_i64(h.userdata, k.sel, (static_cast<s64>(i) == state_.inv_selected) ? 1 : 0);
                h.publish_i64(h.userdata, k.has_fuse, it.has_fuse ? 1 : 0);
                h.publish_text(h.userdata, k.fuse_icon, it.fuse_icon.c_str());
                h.publish_i64(h.userdata, k.dur_pct, it.dur_pct);
                h.publish_i64(h.userdata, k.is_breaking, it.is_breaking ? 1 : 0);
                char dur_buf[64]{};
                if (tab <= 2) {
                    if (it.is_breaking) {
                        std::snprintf(dur_buf, sizeof(dur_buf), "DUR. %d/%d (CRITIQUE!)", it.cur_life, it.max_life);
                    } else {
                        std::snprintf(dur_buf, sizeof(dur_buf), "DUR. %d/%d", it.cur_life, it.max_life);
                    }
                }
                h.publish_text(h.userdata, k.dur_text, dur_buf);
            } else {
                h.publish_i64(h.userdata, k.vis, 0);
                h.publish_i64(h.userdata, k.eq, 0);
                h.publish_i64(h.userdata, k.sel, 0);
                h.publish_i64(h.userdata, k.has_fuse, 0);
                h.publish_i64(h.userdata, k.dur_pct, 0);
                h.publish_i64(h.userdata, k.is_breaking, 0);
                h.publish_text(h.userdata, k.dur_text, "");
            }
        }"""

code = code.replace(old_pub_loop, new_pub_loop)

# 10. Update details panel publishing in PublishAll
old_detail_pub = """            if (tab == 0) {
                if (it.fuse_power > 0) {
                    std::snprintf(buf, sizeof(buf), "Puissance : %d (Base %d + Amalgame +%d)  |  Durabilité : %d%s",
                                  it.total_power, it.base_power, it.fuse_power, it.value, it.equipped ? "  [ÉQUIPÉ]" : "");
                } else {
                    std::snprintf(buf, sizeof(buf), "Puissance d'attaque : %d  |  Durabilité : %d%s",
                                  it.total_power, it.value, it.equipped ? "  [ÉQUIPÉ]" : "");
                }
            } else if (tab == 1) {
                std::snprintf(buf, sizeof(buf), "Puissance d'attaque : %d  |  Durabilité : %d%s",
                              it.total_power, it.value, it.equipped ? "  [ÉQUIPÉ]" : "");
            } else if (tab == 2) {
                if (it.fuse_power > 0) {
                    std::snprintf(buf, sizeof(buf), "Garde : %d (Base %d + Amalgame +%d)  |  Durabilité : %d%s",
                                  it.total_power, it.base_power, it.fuse_power, it.value, it.equipped ? "  [ÉQUIPÉ]" : "");
                } else {
                    std::snprintf(buf, sizeof(buf), "Garde au bouclier : %d  |  Durabilité : %d%s",
                                  it.total_power, it.value, it.equipped ? "  [ÉQUIPÉ]" : "");
                }
            } else if (tab == 4) {
                int mat_fuse = totk_combat::GetAttachmentDamage(it.actor.c_str());
                if (mat_fuse > 0) {
                    std::snprintf(buf, sizeof(buf), "Quantité : x%d  |  Bonus Amalgame : +%d ATQ  |  Prix : %d Rubis",
                                  it.value, mat_fuse, it.price);
                } else {
                    std::snprintf(buf, sizeof(buf), "Quantité : x%d  |  Prix : %d Rubis", it.value, it.price);
                }
            } else {
                std::snprintf(buf, sizeof(buf), "Quantité : x%d  |  Prix : %d Rubis", it.value, it.price);
            }
            h.publish_text(h.userdata, "totk.inv.detail.stat", buf);

            if (!it.fuse_name.empty()) {
                std::snprintf(buf, sizeof(buf), "[AMALGAME : %s (+%d PUISSANCE)]\\n%s",
                              it.fuse_name.c_str(), it.fuse_power, it.desc_fr.c_str());
                h.publish_text(h.userdata, "totk.inv.detail.desc", buf);
            } else {
                h.publish_text(h.userdata, "totk.inv.detail.desc", it.desc_fr.c_str());
            }

            if (tab <= 2) {
                h.publish_text(h.userdata, "totk.inv.detail.equip_label",
                               it.equipped ? "ÉQUIPÉ DANS LE JEU ✓" : "ÉQUIPER CET OBJET");
            } else {
                h.publish_text(h.userdata, "totk.inv.detail.equip_label", "OBJET EN SACOCHE");
            }"""

if old_detail_pub not in code:
    import re
    m = re.search(r'if \(tab == 0\) \{.*?h\.publish_text\(h\.userdata, "totk\.inv\.detail\.equip_label", "OBJET EN SACOCHE"\);\s+\}', code, re.DOTALL)
    assert m is not None, "Failed to find detail_pub regex"
    old_detail_pub = m.group(0)

new_detail_pub = """            h.publish_i64(h.userdata, "totk.inv.detail.has_fuse", it.has_fuse ? 1 : 0);
            h.publish_text(h.userdata, "totk.inv.detail.fuse_icon", it.fuse_icon.c_str());
            if (tab == 0) {
                if (it.fuse_power > 0) {
                    std::snprintf(buf, sizeof(buf), "Puissance : %d (Base %d + Amalgame +%d)  |  Durabilité : %d/%d%s",
                                  it.total_power, it.base_power, it.fuse_power, it.cur_life, it.max_life, it.equipped ? "  [ÉQUIPÉ]" : "");
                } else {
                    std::snprintf(buf, sizeof(buf), "Puissance d'attaque : %d  |  Durabilité : %d/%d%s",
                                  it.total_power, it.cur_life, it.max_life, it.equipped ? "  [ÉQUIPÉ]" : "");
                }
            } else if (tab == 1) {
                std::snprintf(buf, sizeof(buf), "Puissance d'attaque : %d  |  Durabilité : %d/%d%s",
                              it.total_power, it.cur_life, it.max_life, it.equipped ? "  [ÉQUIPÉ]" : "");
            } else if (tab == 2) {
                if (it.fuse_power > 0) {
                    std::snprintf(buf, sizeof(buf), "Garde : %d (Base %d + Amalgame +%d)  |  Durabilité : %d/%d%s",
                                  it.total_power, it.base_power, it.fuse_power, it.cur_life, it.max_life, it.equipped ? "  [ÉQUIPÉ]" : "");
                } else {
                    std::snprintf(buf, sizeof(buf), "Garde au bouclier : %d  |  Durabilité : %d/%d%s",
                                  it.total_power, it.cur_life, it.max_life, it.equipped ? "  [ÉQUIPÉ]" : "");
                }
            } else if (tab == 4) {
                int mat_fuse = totk_combat::GetAttachmentDamage(it.actor.c_str());
                if (mat_fuse > 0) {
                    std::snprintf(buf, sizeof(buf), "Quantité : x%d  |  Bonus Amalgame : +%d ATQ  |  Prix : %d Rubis",
                                  it.value, mat_fuse, it.price);
                } else {
                    std::snprintf(buf, sizeof(buf), "Quantité : x%d  |  Prix : %d Rubis", it.value, it.price);
                }
            } else {
                std::snprintf(buf, sizeof(buf), "Quantité : x%d  |  Prix : %d Rubis", it.value, it.price);
            }
            h.publish_text(h.userdata, "totk.inv.detail.stat", buf);

            if (!it.fuse_name.empty()) {
                std::snprintf(buf, sizeof(buf), "[AMALGAME : %s (+%d PUISSANCE)]\\n%s",
                              it.fuse_name.c_str(), it.fuse_power, it.desc_fr.c_str());
                h.publish_text(h.userdata, "totk.inv.detail.desc", buf);
            } else {
                h.publish_text(h.userdata, "totk.inv.detail.desc", it.desc_fr.c_str());
            }

            if (tab <= 2) {
                h.publish_text(h.userdata, "totk.inv.detail.equip_label",
                               it.equipped ? "ÉQUIPÉ DANS LE JEU [OK]" : "ÉQUIPER CET OBJET");
            } else {
                h.publish_text(h.userdata, "totk.inv.detail.equip_label", "OBJET EN SACOCHE");
            }"""

code = code.replace(old_detail_pub, new_detail_pub)

with open(cpp_path, "w", encoding="utf-8") as f:
    f.write(code)

print("Updated 0100F2C0115B6000.cpp successfully!")
