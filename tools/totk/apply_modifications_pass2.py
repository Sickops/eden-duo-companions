import sys

with open('eden-duo-companions/native/modules/0100F2C0115B6000.cpp', 'r', encoding='utf-8') as f:
    code = f.read()

# 1. Replace EquipPouchItem
old_equip = '''    void EquipPouchItem(const EdenDsmodHostApi& h, int tab, size_t item_idx) {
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
                bool ok = totk_mem::WriteIntArrayElement(h, ds, 0xb80e3dbbU, 0, 0, s32_idx, 80);
                state_.pulse_menu_trigger = 1;
                state_.pulse_dright_trigger = 1;
                if (h.log) {
                    char lbuf[128];
                    std::snprintf(lbuf, sizeof(lbuf), "[TOTK_EQUIP_WPN] idx=%d actor=%s -> ok=%d", s32_idx, it.actor.c_str(), ok ? 1 : 0);
                    h.log(h.userdata, EDEN_DSMOD_LOG_INFO, lbuf);
                }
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
                state_.pulse_menu_trigger = 1;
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
                state_.pulse_menu_trigger = 1;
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
                // Head=44 (0xc88d0a1e), Upper=45 (0x632017b5), Lower=43 (0x94ce9bbf)
                static constexpr u32 kArmorIdxHashes[3] = {0xc88d0a1eU, 0x632017b5U, 0x94ce9bbfU};
                static constexpr int kArmorSchemas[3] = {44, 45, 43};
                bool ok = totk_mem::WriteIntArrayElement(h, ds, kArmorIdxHashes[part], 0, 0, s32_idx, kArmorSchemas[part]);
                // Also write String64 actor name for complete game engine coverage
                static constexpr u32 kHashEquipArmor[3] = {0xc10af0d8U, 0xecdef5f9U, 0x26a351cdU};
                bool ok_str = totk_mem::WriteString64(h, ds, kHashEquipArmor[part], 0, it.actor);
                state_.pulse_menu_trigger = 1;
                if (h.log) {
                    char lbuf[160];
                    std::snprintf(lbuf, sizeof(lbuf), "[TOTK_EQUIP_ARMOR] part=%d idx=%d actor=%s schema=%d -> int_ok=%d str_ok=%d",
                                  part, s32_idx, it.actor.c_str(), kArmorSchemas[part], ok ? 1 : 0, ok_str ? 1 : 0);
                    h.log(h.userdata, EDEN_DSMOD_LOG_INFO, lbuf);
                }
            }
        }
    }'''

new_equip = '''    void EquipPouchItem(const EdenDsmodHostApi& h, int tab, size_t item_idx) {
        if (tab < 0 || tab > 3) return;
        auto& items = state_.pouch[tab];
        if (item_idx >= items.size()) return;
        const auto& it = items[item_idx];
        if (it.actor.empty()) return;

        const s32 s32_idx = it.slot_idx;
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
                bool ok_idx = totk_mem::WriteIntArrayElement(h, ds, 0xb80e3dbbU, 0, 0, s32_idx, 80);
                bool ok_str = totk_mem::WriteString64(h, ds, totk_mem::kHashEquipWeaponName, totk_mem::kHashEquipWeaponAlt, it.actor);
                state_.pulse_menu_timer = 1;
                if (h.log) {
                    char lbuf[160];
                    std::snprintf(lbuf, sizeof(lbuf), "[TOTK_EQUIP_WPN] slot=%d actor=%s -> int_ok=%d str_ok=%d",
                                  s32_idx, it.actor.c_str(), ok_idx ? 1 : 0, ok_str ? 1 : 0);
                    h.log(h.userdata, EDEN_DSMOD_LOG_INFO, lbuf);
                }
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
                bool ok_idx = totk_mem::WriteIntArrayElement(h, ds, 0x2cf18d2bU, 0, 0, s32_idx, 51);
                bool ok_str = totk_mem::WriteString64(h, ds, totk_mem::kHashEquipBowName, totk_mem::kHashEquipBowAlt, it.actor);
                state_.pulse_menu_timer = 1;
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
                bool ok_idx = totk_mem::WriteIntArrayElement(h, ds, 0x350ad90eU, 0, 0, s32_idx, 68);
                bool ok_str = totk_mem::WriteString64(h, ds, totk_mem::kHashEquipShieldName, totk_mem::kHashEquipShieldAlt, it.actor);
                state_.pulse_menu_timer = 1;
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
                // Head=44 (0xc88d0a1e), Upper=45 (0x632017b5), Lower=43 (0x94ce9bbf)
                static constexpr u32 kArmorIdxHashes[3] = {0xc88d0a1eU, 0x632017b5U, 0x94ce9bbfU};
                static constexpr int kArmorSchemas[3] = {44, 45, 43};
                static constexpr u32 kHashEquipArmor[3] = {0xc10af0d8U, 0xecdef5f9U, 0x26a351cdU};
                bool ok_idx = totk_mem::WriteIntArrayElement(h, ds, kArmorIdxHashes[part], 0, 0, s32_idx, kArmorSchemas[part]);
                bool ok_str = totk_mem::WriteString64(h, ds, kHashEquipArmor[part], 0, it.actor);
                state_.pulse_menu_timer = 1;
                if (h.log) {
                    char lbuf[160];
                    std::snprintf(lbuf, sizeof(lbuf), "[TOTK_EQUIP_ARMOR] part=%d slot=%d actor=%s -> int_ok=%d str_ok=%d",
                                  part, s32_idx, it.actor.c_str(), ok_idx ? 1 : 0, ok_str ? 1 : 0);
                    h.log(h.userdata, EDEN_DSMOD_LOG_INFO, lbuf);
                }
            }
        }
    }'''

if old_equip in code:
    code = code.replace(old_equip, new_equip, 1)
    print("Step 1: Replaced EquipPouchItem")
else:
    print("Step 1: ERROR old_equip not matched")
    sys.exit(1)

# 2. Replace Real-Time Equipped Gear Synchronization in ReadLiveGameMemory
old_gear_sync = '''        // 7. Real-Time Equipped Gear Synchronization (every single frame from game RAM)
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

        // Active Armor: Head=44 (0xc88d0a1e), Upper=45 (0x632017b5), Lower=43 (0x94ce9bbf)
        static constexpr u32 kArmorIdxHashes[3] = {0xc88d0a1eU, 0x632017b5U, 0x94ce9bbfU};
        static constexpr int kArmorSchemas[3] = {44, 45, 43};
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
        }'''

new_gear_sync = '''        // 7. Real-Time Equipped Gear Synchronization (every single frame from game RAM)
        // Active Weapon (IntArray 80, hash 0xb80e3dbb)
        std::vector<s32> eq_wpn_arr;
        s32 active_wi = -1;
        if (totk_mem::ReadIntArray(h, ds, 0xb80e3dbbU, 0, eq_wpn_arr, 4, 80) && !eq_wpn_arr.empty()) {
            active_wi = eq_wpn_arr[0];
        }
        std::string direct_wpn;
        totk_mem::ReadString64(h, ds, totk_mem::kHashEquipWeaponName, totk_mem::kHashEquipWeaponAlt, direct_wpn);

        const PouchEntry* active_wpn_entry = nullptr;
        for (auto& entry : state_.pouch[0]) {
            bool is_eq = false;
            if (active_wi >= 0 && entry.slot_idx == active_wi) {
                is_eq = true;
            } else if (!direct_wpn.empty() && entry.actor == direct_wpn) {
                is_eq = true;
            }
            entry.equipped = is_eq;
            if (is_eq && !active_wpn_entry) {
                active_wpn_entry = &entry;
            }
        }
        if (active_wpn_entry) {
            state_.eq_weapon_actor = active_wpn_entry->actor;
            state_.eq_weapon_name = active_wpn_entry->name_fr;
            state_.eq_weapon_icon = active_wpn_entry->icon;
            state_.eq_weapon_life = active_wpn_entry->cur_life;
            state_.eq_weapon_fuse_actor = active_wpn_entry->fuse_actor;
            state_.eq_weapon_fuse_icon = active_wpn_entry->fuse_icon;
            state_.eq_weapon_max_life = active_wpn_entry->max_life;
            state_.eq_weapon_dur_pct = active_wpn_entry->dur_pct;
            state_.eq_weapon_is_breaking = active_wpn_entry->is_breaking ? 1 : 0;
            state_.eq_weapon_power = active_wpn_entry->total_power;
        } else if (!direct_wpn.empty()) {
            state_.eq_weapon_actor = direct_wpn;
            const auto* info = FindItemInfo(direct_wpn.c_str());
            state_.eq_weapon_name = GetFriendlyActorNameFr(direct_wpn, info);
            state_.eq_weapon_icon = GetItemIconPath(direct_wpn.c_str(), info, 0);
            state_.eq_weapon_power = totk_combat::GetEquipBasePerformance(direct_wpn.c_str());
            state_.eq_weapon_max_life = 30;
            state_.eq_weapon_life = 30;
            state_.eq_weapon_dur_pct = 100;
            state_.eq_weapon_is_breaking = 0;
            state_.eq_weapon_fuse_actor.clear();
            state_.eq_weapon_fuse_icon.clear();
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
        std::string direct_bow;
        totk_mem::ReadString64(h, ds, totk_mem::kHashEquipBowName, totk_mem::kHashEquipBowAlt, direct_bow);

        const PouchEntry* active_bow_entry = nullptr;
        for (auto& entry : state_.pouch[1]) {
            bool is_eq = false;
            if (active_bi >= 0 && entry.slot_idx == active_bi) {
                is_eq = true;
            } else if (!direct_bow.empty() && entry.actor == direct_bow) {
                is_eq = true;
            }
            entry.equipped = is_eq;
            if (is_eq && !active_bow_entry) {
                active_bow_entry = &entry;
            }
        }
        if (active_bow_entry) {
            state_.eq_bow_actor = active_bow_entry->actor;
            state_.eq_bow_name = active_bow_entry->name_fr;
            state_.eq_bow_icon = active_bow_entry->icon;
            state_.eq_bow_life = active_bow_entry->cur_life;
            state_.eq_bow_max_life = active_bow_entry->max_life;
            state_.eq_bow_dur_pct = active_bow_entry->dur_pct;
            state_.eq_bow_is_breaking = active_bow_entry->is_breaking ? 1 : 0;
            state_.eq_bow_power = active_bow_entry->total_power;
        } else if (!direct_bow.empty()) {
            state_.eq_bow_actor = direct_bow;
            const auto* info = FindItemInfo(direct_bow.c_str());
            state_.eq_bow_name = GetFriendlyActorNameFr(direct_bow, info);
            state_.eq_bow_icon = GetItemIconPath(direct_bow.c_str(), info, 1);
            state_.eq_bow_power = totk_combat::GetEquipBasePerformance(direct_bow.c_str());
            state_.eq_bow_max_life = 30;
            state_.eq_bow_life = 30;
            state_.eq_bow_dur_pct = 100;
            state_.eq_bow_is_breaking = 0;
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
        std::string direct_shd;
        totk_mem::ReadString64(h, ds, totk_mem::kHashEquipShieldName, totk_mem::kHashEquipShieldAlt, direct_shd);

        const PouchEntry* active_shd_entry = nullptr;
        for (auto& entry : state_.pouch[2]) {
            bool is_eq = false;
            if (active_si >= 0 && entry.slot_idx == active_si) {
                is_eq = true;
            } else if (!direct_shd.empty() && entry.actor == direct_shd) {
                is_eq = true;
            }
            entry.equipped = is_eq;
            if (is_eq && !active_shd_entry) {
                active_shd_entry = &entry;
            }
        }
        if (active_shd_entry) {
            state_.eq_shield_actor = active_shd_entry->actor;
            state_.eq_shield_name = active_shd_entry->name_fr;
            state_.eq_shield_icon = active_shd_entry->icon;
            state_.eq_shield_life = active_shd_entry->cur_life;
            state_.eq_shield_fuse_actor = active_shd_entry->fuse_actor;
            state_.eq_shield_fuse_icon = active_shd_entry->fuse_icon;
            state_.eq_shield_max_life = active_shd_entry->max_life;
            state_.eq_shield_dur_pct = active_shd_entry->dur_pct;
            state_.eq_shield_is_breaking = active_shd_entry->is_breaking ? 1 : 0;
            state_.eq_shield_guard = active_shd_entry->total_power;
        } else if (!direct_shd.empty()) {
            state_.eq_shield_actor = direct_shd;
            const auto* info = FindItemInfo(direct_shd.c_str());
            state_.eq_shield_name = GetFriendlyActorNameFr(direct_shd, info);
            state_.eq_shield_icon = GetItemIconPath(direct_shd.c_str(), info, 2);
            state_.eq_shield_guard = totk_combat::GetEquipBasePerformance(direct_shd.c_str());
            state_.eq_shield_max_life = 30;
            state_.eq_shield_life = 30;
            state_.eq_shield_dur_pct = 100;
            state_.eq_shield_is_breaking = 0;
            state_.eq_shield_fuse_actor.clear();
            state_.eq_shield_fuse_icon.clear();
        } else if (active_si < 0) {
            state_.eq_shield_actor.clear();
            state_.eq_shield_name = "Aucun bouclier";
            state_.eq_shield_icon = "module:totk:icon/Weapon_Shield_030";
            state_.eq_shield_life = 0;
            state_.eq_shield_max_life = 0;
            state_.eq_shield_dur_pct = 0;
            state_.eq_shield_is_breaking = 0;
            state_.eq_shield_fuse_actor.clear();
            state_.eq_shield_fuse_icon.clear();
            state_.eq_shield_guard = 0;
        }

        // Active Armor: Head=44 (0xc88d0a1e), Upper=45 (0x632017b5), Lower=43 (0x94ce9bbf)
        static constexpr u32 kArmorIdxHashes[3] = {0xc88d0a1eU, 0x632017b5U, 0x94ce9bbfU};
        static constexpr int kArmorSchemas[3] = {44, 45, 43};
        static constexpr u32 kHashEquipArmor[3] = {0xc10af0d8U, 0xecdef5f9U, 0x26a351cdU};
        for (int part = 0; part < 3; ++part) {
            std::vector<s32> eq_arm_arr;
            s32 ai = -1;
            if (totk_mem::ReadIntArray(h, ds, kArmorIdxHashes[part], 0, eq_arm_arr, 4, kArmorSchemas[part]) && !eq_arm_arr.empty()) {
                ai = eq_arm_arr[0];
            }
            std::string direct_arm;
            totk_mem::ReadString64(h, ds, kHashEquipArmor[part], 0, direct_arm);

            std::string matched_actor;
            if (ai >= 0) {
                for (const auto& it : state_.pouch[3]) {
                    if (it.slot_idx == ai) {
                        matched_actor = it.actor;
                        break;
                    }
                }
            }
            if (matched_actor.empty() && !direct_arm.empty()) {
                matched_actor = direct_arm;
            }
            state_.eq_armor_actor[part] = matched_actor;
        }
        for (size_t k = 0; k < state_.pouch[3].size(); ++k) {
            auto& it = state_.pouch[3][k];
            const auto* info = FindItemInfo(it.actor.c_str());
            const int part = GetArmorSlotKind(it.actor, info);
            it.equipped = (!state_.eq_armor_actor[part].empty() && it.actor == state_.eq_armor_actor[part]);
        }'''

if old_gear_sync in code:
    code = code.replace(old_gear_sync, new_gear_sync, 1)
    print("Step 2: Replaced Real-Time Gear Synchronization")
else:
    print("Step 2: ERROR old_gear_sync not matched")
    sys.exit(1)

# 3. Replace PublishAll pulse handling
old_publish = '''        // Controller Pulse Simulation for Equipment & Refresh
        if (state_.pulse_menu_trigger == 1) {
            h.publish_i64(h.userdata, "totk.pulse_menu", 1);
            state_.pulse_menu_trigger = 2;
        } else if (state_.pulse_menu_trigger == 2) {
            h.publish_i64(h.userdata, "totk.pulse_menu", 0);
            state_.pulse_menu_trigger = 0;
        } else {
            h.publish_i64(h.userdata, "totk.pulse_menu", 0);
        }
        if (state_.pulse_dright_trigger == 1) {
            h.publish_i64(h.userdata, "totk.pulse_dright", 1);
            state_.pulse_dright_trigger = 2;
        } else if (state_.pulse_dright_trigger == 2) {
            h.publish_i64(h.userdata, "totk.pulse_dright", 0);
            state_.pulse_dright_trigger = 0;
        } else {
            h.publish_i64(h.userdata, "totk.pulse_dright", 0);
        }'''

new_publish = '''        // Controller Pulse Simulation for Equipment & Fast Travel Warp
        s64 pulse_gate = 0;
        s64 pulse_menu = 0;
        s64 pulse_minus = 0;
        s64 pulse_a = 0;

        if (state_.pulse_menu_timer > 0) {
            pulse_gate = 1;
            pulse_menu = 1;
            state_.pulse_menu_timer--;
        } else if (state_.warp_seq_step > 0) {
            state_.warp_seq_tick++;
            if (state_.warp_seq_step == 1) {
                // Step 1: Open Purah Pad Map (Minus)
                if (state_.warp_seq_tick <= 2) {
                    pulse_gate = 1;
                    pulse_minus = 1;
                } else if (state_.warp_seq_tick >= 65) {
                    // Map is fully open, advance to Step 2
                    state_.warp_seq_step = 2;
                    state_.warp_seq_tick = 0;
                }
            } else if (state_.warp_seq_step == 2) {
                // Step 2: Select Shrine / Tower under cursor (A)
                if (state_.warp_seq_tick <= 2) {
                    pulse_gate = 1;
                    pulse_a = 1;
                } else if (state_.warp_seq_tick >= 30) {
                    // Prompt is open, advance to Step 3
                    state_.warp_seq_step = 3;
                    state_.warp_seq_tick = 0;
                }
            } else if (state_.warp_seq_step == 3) {
                // Step 3: Choose "Téléportation" option (A)
                if (state_.warp_seq_tick <= 2) {
                    pulse_gate = 1;
                    pulse_a = 1;
                } else if (state_.warp_seq_tick >= 30) {
                    // Confirmation is open, advance to Step 4
                    state_.warp_seq_step = 4;
                    state_.warp_seq_tick = 0;
                }
            } else if (state_.warp_seq_step == 4) {
                // Step 4: Confirm "Oui" (A)
                if (state_.warp_seq_tick <= 2) {
                    pulse_gate = 1;
                    pulse_a = 1;
                } else if (state_.warp_seq_tick >= 20) {
                    state_.warp_seq_step = 0;
                    state_.warp_seq_tick = 0;
                }
            }
        }

        h.publish_i64(h.userdata, "totk.pulse_gate", pulse_gate);
        h.publish_i64(h.userdata, "totk.pulse_menu", pulse_menu);
        h.publish_i64(h.userdata, "totk.pulse_minus", pulse_minus);
        h.publish_i64(h.userdata, "totk.pulse_a", pulse_a);'''

if old_publish in code:
    code = code.replace(old_publish, new_publish, 1)
    print("Step 3: Replaced PublishAll pulse simulation")
else:
    print("Step 3: ERROR old_publish not matched")
    sys.exit(1)

# 4. In ActionHandler map_teleport: start warp state machine
old_tp = '''                char tbuf[96];
                std::snprintf(tbuf, sizeof(tbuf), "T\\xc3\\x89L\\xc3\\x89PORT\\xc3\\x89: %s (%.0f m)", sp.name.c_str(), dist);
                state_.teleport_status_text = tbuf;
                state_.teleport_target_xyz = target_xyz;
                state_.pos_x = target_xyz[0];
                state_.pos_y = target_xyz[1];
                state_.pos_z = target_xyz[2];
                state_.teleport_hold_ticks = 180;'''

new_tp = '''                char tbuf[96];
                std::snprintf(tbuf, sizeof(tbuf), "T\\xc3\\x89L\\xc3\\x89PORTATION: %s", sp.name.c_str());
                state_.teleport_status_text = tbuf;
                state_.teleport_target_xyz = target_xyz;
                state_.pos_x = target_xyz[0];
                state_.pos_y = target_xyz[1];
                state_.pos_z = target_xyz[2];
                state_.teleport_hold_ticks = 180;

                // Start the virtual teleport sequence
                state_.warp_seq_step = 1;
                state_.warp_seq_tick = 0;'''

if old_tp in code:
    code = code.replace(old_tp, new_tp, 1)
    print("Step 4: Added warp sequence initiation in map_teleport")
else:
    print("Step 4: ERROR old_tp not matched")
    sys.exit(1)

with open('eden-duo-companions/native/modules/0100F2C0115B6000.cpp', 'w', encoding='utf-8') as f:
    f.write(code)

print("Pass 2 completed successfully!")
