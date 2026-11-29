import sys

cpp_path = r'eden-duo-companions/native/modules/0100F2C0115B6000.cpp'
with open(cpp_path, 'r', encoding='utf-8') as f:
    text = f.read()

# 1. Replace EquipPouchItem
old_equip = '''    void EquipPouchItem(const EdenDsmodHostApi& h, int tab, size_t item_idx) {
        if (tab < 0 || tab > 3) return;
        auto& items = state_.pouch[tab];
        if (item_idx >= items.size()) return;
        const auto& it = items[item_idx];
        if (it.actor.empty()) return;

        const s32 s32_idx = static_cast<s32>(item_idx);

        if (tab == 3) {
            const auto* info = FindItemInfo(it.actor.c_str());
            const int part = GetArmorSlotKind(it.actor, info);
            state_.pending_armor_idx[part] = s32_idx;
            state_.eq_armor_actor[part] = it.actor;
            state_.companion_equipped_armor[part] = it.actor;
            for (size_t k = 0; k < items.size(); ++k) {
                const auto* kinfo = FindItemInfo(items[k].actor.c_str());
                if (GetArmorSlotKind(items[k].actor, kinfo) == part) {
                    items[k].equipped = (k == item_idx);
                }
            }
            return;
        }

        for (size_t k = 0; k < items.size(); ++k) {
            items[k].equipped = (k == item_idx);
        }
        state_.pending_equip_idx[tab] = s32_idx;

        if (tab == 0) {
            state_.companion_equipped_weapon = it.actor;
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
        } else if (tab == 1) {
            state_.companion_equipped_bow = it.actor;
            state_.eq_bow_actor = it.actor;
            state_.eq_bow_name = it.name_fr;
            state_.eq_bow_icon = it.icon;
            state_.eq_bow_life = it.cur_life;
            state_.eq_bow_max_life = it.max_life;
            state_.eq_bow_dur_pct = it.dur_pct;
            state_.eq_bow_is_breaking = it.is_breaking ? 1 : 0;
            state_.eq_bow_power = it.total_power;
        } else if (tab == 2) {
            state_.companion_equipped_shield = it.actor;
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
    }'''

new_equip = '''    void EquipPouchItem(const EdenDsmodHostApi& h, int tab, size_t item_idx) {
        if (tab < 0 || tab > 3) return;
        auto& items = state_.pouch[tab];
        if (item_idx >= items.size()) return;
        const auto& it = items[item_idx];
        if (it.actor.empty()) return;

        const s32 s32_idx = static_cast<s32>(item_idx);
        const u64 ds = totk_mem::FindDataStore(h, state_.cached_mgr_addr);

        if (tab == 0) {
            for (size_t k = 0; k < items.size(); ++k) items[k].equipped = (k == item_idx);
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
                totk_mem::WriteIntArrayElement(h, ds, 0xb80e3dbbU, 0, 0, s32_idx, 80);
            }
        } else if (tab == 1) {
            for (size_t k = 0; k < items.size(); ++k) items[k].equipped = (k == item_idx);
            state_.eq_bow_actor = it.actor;
            state_.eq_bow_name = it.name_fr;
            state_.eq_bow_icon = it.icon;
            state_.eq_bow_life = it.cur_life;
            state_.eq_bow_max_life = it.max_life;
            state_.eq_bow_dur_pct = it.dur_pct;
            state_.eq_bow_is_breaking = it.is_breaking ? 1 : 0;
            state_.eq_bow_power = it.total_power;
            if (ds >= 0x100000 && h.write_memory) {
                totk_mem::WriteIntArrayElement(h, ds, 0x2cf18d2bU, 0, 0, s32_idx, 51);
            }
        } else if (tab == 2) {
            for (size_t k = 0; k < items.size(); ++k) items[k].equipped = (k == item_idx);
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
                totk_mem::WriteIntArrayElement(h, ds, 0x350ad90eU, 0, 0, s32_idx, 68);
            }
        } else if (tab == 3) {
            const auto* info = FindItemInfo(it.actor.c_str());
            const int part = GetArmorSlotKind(it.actor, info);
            state_.eq_armor_actor[part] = it.actor;
            for (size_t k = 0; k < items.size(); ++k) {
                const auto* kinfo = FindItemInfo(items[k].actor.c_str());
                if (GetArmorSlotKind(items[k].actor, kinfo) == part) {
                    items[k].equipped = (k == item_idx);
                }
            }
            if (ds >= 0x100000 && h.write_memory) {
                static constexpr u32 kArmorIdxHashes[3] = {0x94ce9bbfU, 0xc88d0a1eU, 0x632017b5U};
                static constexpr int kArmorSchemas[3] = {43, 44, 45};
                totk_mem::WriteIntArrayElement(h, ds, kArmorIdxHashes[part], 0, 0, s32_idx, kArmorSchemas[part]);
            }
        }
    }'''

if old_equip in text:
    text = text.replace(old_equip, new_equip)
    print("Replaced EquipPouchItem successfully.")
else:
    print("WARNING: old_equip not found!")

# 2. Replace section in ReadLiveGameMemory
start_mark = '        // 5. Equipped Gear Names'
end_mark = '        // 8. Active ability sync from game'
p1 = text.find(start_mark)
p2 = text.find(end_mark)

if p1 != -1 and p2 != -1:
    new_gear_sync = '''        // 5. Arrows count
        std::vector<s32> arrow_stocks;
        if (totk_mem::ReadIntArray(h, ds, totk_mem::kHashPouchArrowStock, 0, arrow_stocks, 8) && !arrow_stocks.empty()) {
            s64 total_arrows = 0;
            for (s32 st : arrow_stocks) {
                if (st > 0 && st < 9999) total_arrows += st;
            }
            state_.arrows = total_arrows;
        }

        // 6. Pouch Inventory Arrays (rate-limited to 1Hz, or immediate if empty)
        if (state_.pouch[0].empty() || (state_.pouch_poll_tick++ % 60) == 0) {
            PopulatePouchCategory(h, ds, 0,
                                  totk_mem::kHashPouchWeaponName,   totk_mem::kHashPouchWeaponNameAlt, 22, "Weapon_",
                                  totk_mem::kHashPouchWeaponLife,   totk_mem::kHashPouchWeaponLifeAlt, 78,
                                  totk_mem::kHashPouchWeaponFuse,   totk_mem::kHashPouchWeaponFuseAlt, 21,
                                  "");
            PopulatePouchCategory(h, ds, 1,
                                  totk_mem::kHashPouchBowName,      totk_mem::kHashPouchBowNameAlt,    12, "Weapon_Bow",
                                  totk_mem::kHashPouchBowLife,      totk_mem::kHashPouchBowLifeAlt,    50,
                                  0, 0, -1,
                                  "");
            PopulatePouchCategory(h, ds, 2,
                                  totk_mem::kHashPouchShieldName,   totk_mem::kHashPouchShieldNameAlt, 18, "Weapon_Shield",
                                  totk_mem::kHashPouchShieldLife,   totk_mem::kHashPouchShieldLifeAlt, 67,
                                  totk_mem::kHashPouchShieldFuse,   0, 17,
                                  "");
            PopulatePouchCategory(h, ds, 3,
                                  totk_mem::kHashPouchArmorName,    0, 9, "Armor_",
                                  0, 0, -1,
                                  0, 0, -1,
                                  "");
            PopulatePouchCategory(h, ds, 4,
                                  totk_mem::kHashPouchMaterialName, 0, 16, "Item_",
                                  totk_mem::kHashPouchMaterialStock,0, 60,
                                  0, 0, -1,
                                  "");
            PopulatePouchCategory(h, ds, 5,
                                  totk_mem::kHashPouchFoodName,     0, 14, "Item_Cook",
                                  totk_mem::kHashPouchFoodStock,    0, 57,
                                  0, 0, -1,
                                  "");
            PopulatePouchCategory(h, ds, 6,
                                  totk_mem::kHashPouchZonaiName,    0, 19, "SpObj_",
                                  totk_mem::kHashPouchZonaiStock,   0, 70,
                                  0, 0, -1,
                                  "");
        }

        // 7. Real-Time Equipped Gear Synchronization (every single frame from game RAM)
        // Active Weapon (IntArray 80, hash 0xb80e3dbb)
        std::vector<s32> eq_wpn_arr;
        s32 active_wi = -1;
        if (totk_mem::ReadIntArray(h, ds, 0xb80e3dbbU, 0, eq_wpn_arr, 4, 80) && !eq_wpn_arr.empty()) {
            active_wi = eq_wpn_arr[0];
        }
        for (size_t k = 0; k < state_.pouch[0].size(); ++k) {
            state_.pouch[0][k].equipped = (static_cast<s32>(k) == active_wi);
        }
        if (active_wi >= 0 && active_wi < static_cast<s32>(state_.pouch[0].size())) {
            const auto& it = state_.pouch[0][active_wi];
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
        } else if (active_wi < 0) {
            state_.eq_weapon_actor.clear();
            state_.eq_weapon_name = "Aucune arme";
            state_.eq_weapon_icon = "module:totk:icon/Weapon_Sword_070";
            state_.eq_weapon_life = 0;
            state_.eq_weapon_max_life = 0;
            state_.eq_weapon_dur_pct = 0;
            state_.eq_weapon_is_breaking = 0;
            state_.eq_weapon_fuse_actor.clear();
            state_.eq_weapon_fuse_icon.clear();
            state_.eq_weapon_power = 0;
        }

        // Active Bow (IntArray 51, hash 0x2cf18d2b)
        std::vector<s32> eq_bow_arr;
        s32 active_bi = -1;
        if (totk_mem::ReadIntArray(h, ds, 0x2cf18d2bU, 0, eq_bow_arr, 4, 51) && !eq_bow_arr.empty()) {
            active_bi = eq_bow_arr[0];
        }
        for (size_t k = 0; k < state_.pouch[1].size(); ++k) {
            state_.pouch[1][k].equipped = (static_cast<s32>(k) == active_bi);
        }
        if (active_bi >= 0 && active_bi < static_cast<s32>(state_.pouch[1].size())) {
            const auto& it = state_.pouch[1][active_bi];
            state_.eq_bow_actor = it.actor;
            state_.eq_bow_name = it.name_fr;
            state_.eq_bow_icon = it.icon;
            state_.eq_bow_life = it.cur_life;
            state_.eq_bow_max_life = it.max_life;
            state_.eq_bow_dur_pct = it.dur_pct;
            state_.eq_bow_is_breaking = it.is_breaking ? 1 : 0;
            state_.eq_bow_power = it.total_power;
        } else if (active_bi < 0) {
            state_.eq_bow_actor.clear();
            state_.eq_bow_name = "Aucun arc";
            state_.eq_bow_icon = "module:totk:icon/Weapon_Bow_038";
            state_.eq_bow_life = 0;
            state_.eq_bow_max_life = 0;
            state_.eq_bow_dur_pct = 0;
            state_.eq_bow_is_breaking = 0;
            state_.eq_bow_power = 0;
        }

        // Active Shield (IntArray 68, hash 0x350ad90e)
        std::vector<s32> eq_shd_arr;
        s32 active_si = -1;
        if (totk_mem::ReadIntArray(h, ds, 0x350ad90eU, 0, eq_shd_arr, 4, 68) && !eq_shd_arr.empty()) {
            active_si = eq_shd_arr[0];
        }
        for (size_t k = 0; k < state_.pouch[2].size(); ++k) {
            state_.pouch[2][k].equipped = (static_cast<s32>(k) == active_si);
        }
        if (active_si >= 0 && active_si < static_cast<s32>(state_.pouch[2].size())) {
            const auto& it = state_.pouch[2][active_si];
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
        } else if (active_si < 0) {
            state_.eq_shield_actor.clear();
            state_.eq_shield_name = "Aucun bouclier";
            state_.eq_shield_icon = "module:totk:icon/Weapon_Shield_030";
            state_.eq_shield_life = 0;
            state_.eq_shield_max_life = 0;
            state_.eq_shield_dur_pct = 0;
            state_.eq_shield_is_breaking = 0;
            state_.eq_shield_guard = 0;
        }

        // Active Armor (Head=43, Upper=44, Lower=45)
        static constexpr u32 kArmorIdxHashes[3] = {0x94ce9bbfU, 0xc88d0a1eU, 0x632017b5U};
        static constexpr int kArmorSchemas[3] = {43, 44, 45};
        for (int part = 0; part < 3; ++part) {
            std::vector<s32> eq_arm_arr;
            s32 ai = -1;
            if (totk_mem::ReadIntArray(h, ds, kArmorIdxHashes[part], 0, eq_arm_arr, 4, kArmorSchemas[part]) && !eq_arm_arr.empty()) {
                ai = eq_arm_arr[0];
            }
            if (ai >= 0 && ai < static_cast<s32>(state_.pouch[3].size())) {
                state_.eq_armor_actor[part] = state_.pouch[3][ai].actor;
            } else {
                state_.eq_armor_actor[part].clear();
            }
        }
        for (size_t k = 0; k < state_.pouch[3].size(); ++k) {
            const auto& it = state_.pouch[3][k];
            const auto* info = FindItemInfo(it.actor.c_str());
            const int part = GetArmorSlotKind(it.actor, info);
            state_.pouch[3][k].equipped = (!state_.eq_armor_actor[part].empty() && it.actor == state_.eq_armor_actor[part]);
        }

        // Zonaite count
        for (const auto& m : state_.pouch[4]) {
            if (m.actor == "Item_Ore_L") {
                state_.zonaite = m.value;
                break;
            }
        }

        // Periodic equip debug log (1Hz)
        if ((state_.pouch_poll_tick % 60) == 0 && h.log) {
            char eq_log[192];
            std::snprintf(eq_log, sizeof(eq_log), "[TOTK_LIVE_GEAR] wpn=%d(%s) bow=%d(%s) shd=%d(%s) head=%s body=%s legs=%s",
                          active_wi, state_.eq_weapon_name.c_str(),
                          active_bi, state_.eq_bow_name.c_str(),
                          active_si, state_.eq_shield_name.c_str(),
                          state_.eq_armor_actor[0].c_str(),
                          state_.eq_armor_actor[1].c_str(),
                          state_.eq_armor_actor[2].c_str());
            h.log(h.userdata, EDEN_DSMOD_LOG_INFO, eq_log);
        }

'''
    text = text[:p1] + new_gear_sync + text[p2:]
    print("Replaced ReadLiveGameMemory gear sync successfully.")
else:
    print("WARNING: start_mark or end_mark not found!")

# 3. Update map_teleport in HandleAction
old_tp_marker = 'totk_mem::ApplyPlayerTeleportInRam(last_host_, ds, state_.cached_mgr_addr, old_xyz, target_xyz, true);'
if old_tp_marker in text:
    # Comment out ApplyPlayerTeleportInRam to avoid havok physics snapback/void fall
    text = text.replace(old_tp_marker, '// Native RAM coordinate overwrite skipped to avoid Havok physics snapback')
    print("Disabled ApplyPlayerTeleportInRam in HandleAction.")

with open(cpp_path, 'w', encoding='utf-8') as f:
    f.write(text)

print("Finished updating 0100F2C0115B6000.cpp!")
