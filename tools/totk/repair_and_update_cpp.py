import os

cpp_path = r"eden-duo-companions/native/modules/0100F2C0115B6000.cpp"
with open(cpp_path, "r", encoding="utf-8", errors="ignore") as f:
    text = f.read()

# Find the split point right after PopulatePouchCategory ends
# and right before the quest sorting loop in PublishAll
pouch_cat_end_marker = "state_.pouch[cat] = std::move(entries);\n        }\n    }"
idx_pouch_end = text.find(pouch_cat_end_marker)
assert idx_pouch_end != -1, "Failed to find pouch_cat_end_marker"
prefix = text[:idx_pouch_end + len(pouch_cat_end_marker)]

quest_loop_marker = "const uint8_t qcat = static_cast<uint8_t>(std::clamp<s64>(state_.quest_tab, 0, 3));"
idx_quest_loop = text.find(quest_loop_marker)
assert idx_quest_loop != -1, "Failed to find quest_loop_marker"
suffix = text[idx_quest_loop:]

middle_block = """

    void EquipPouchItem(const EdenDsmodHostApi& h, int tab, size_t item_idx) {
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
    }

    void ReadLiveGameMemory(const EdenDsmodHostApi& h) {
        const u64 ds = totk_mem::FindDataStore(h, state_.cached_mgr_addr);
        if (!ds) {
            state_.live_connected = false;
            return;
        }
        state_.live_connected = true;

        // 1. Position
        std::array<float, 3> xyz{};
        bool got_pos = totk_mem::ReadVec3(h, ds, totk_mem::kHashCurrentPos, totk_mem::kHashCurrentPosAlt, xyz);
        if (!got_pos || (std::abs(xyz[0]) < 0.1f && std::abs(xyz[1]) < 0.1f && std::abs(xyz[2]) < 0.1f)) {
            got_pos = totk_mem::ReadVec3(h, ds, totk_mem::kHashSavePos, totk_mem::kHashSavePosAlt, xyz);
        }
        if (!got_pos || (std::abs(xyz[0]) < 0.1f && std::abs(xyz[1]) < 0.1f && std::abs(xyz[2]) < 0.1f)) {
            got_pos = totk_mem::ReadVec3(h, ds, 0x8773f02dU, 0x6ac2686bU, xyz);
        }
        if (got_pos) {
            state_.player_spawned = true;
            state_.pos_x = xyz[0];
            state_.pos_y = xyz[1];
            state_.pos_z = xyz[2];
            if (xyz[1] > 200.0f) state_.player_layer = 0;
            else if (xyz[1] < -100.0f) state_.player_layer = 2;
            else state_.player_layer = 1;
            if (!state_.manual_layer) state_.map_layer = state_.player_layer;

            double dx = state_.pos_x - state_.prev_x;
            double dz = state_.pos_z - state_.prev_z;
            if (dx * dx + dz * dz > 0.04) {
                state_.heading = std::atan2(dx, -dz) * 180.0 / 3.14159265358979323846;
                state_.prev_x = state_.pos_x;
                state_.prev_z = state_.pos_z;
            }
        }

        // 2. Hearts (Life, MaxLife)
        s32 life = 0, max_life = 0;
        if (totk_mem::ReadInt(h, ds, totk_mem::kHashLife, totk_mem::kHashLifeAlt, life, &state_.life_val_addr)) {
            state_.hearts = std::max<s64>(1, life / 4);
        }
        if (totk_mem::ReadInt(h, ds, totk_mem::kHashMaxLife, totk_mem::kHashMaxLifeAlt, max_life, &state_.max_life_val_addr)) {
            state_.max_hearts = std::clamp<s64>(max_life / 4, 3, 40);
        }

        // 3. Stamina & Energy (Battery)
        float stamina = 0.0f, max_stamina = 0.0f;
        if (totk_mem::ReadFloat(h, ds, totk_mem::kHashStamina, totk_mem::kHashStaminaAlt, stamina)) {
            totk_mem::ReadFloat(h, ds, totk_mem::kHashMaxStamina, totk_mem::kHashMaxStaminaAlt, max_stamina);
            if (max_stamina < 1000.0f) max_stamina = 1000.0f;
            state_.stamina_wheels = std::clamp<s64>(static_cast<s64>(std::round(max_stamina / 1000.0f)), 1, 3);
            state_.stamina_pct = std::clamp<s64>(static_cast<s64>((stamina / max_stamina) * 100.0f), 0, 100);
        }

        float energy = 0.0f, max_energy = 0.0f;
        if (totk_mem::ReadFloat(h, ds, totk_mem::kHashEnergy, totk_mem::kHashEnergyAlt, energy)) {
            totk_mem::ReadFloat(h, ds, totk_mem::kHashMaxEnergy, totk_mem::kHashMaxEnergyAlt, max_energy);
            state_.battery_energy_val = energy;
            if (max_energy <= 0.0f) max_energy = 16.0f;
            state_.battery_cells = std::clamp<s64>(static_cast<s64>(energy), 0, 16);
        }

        // 4. Rupees
        s32 rupees = 0;
        if (totk_mem::ReadInt(h, ds, totk_mem::kHashCurrentRupee, totk_mem::kHashRupeeAlt, rupees, &state_.rupee_val_addr)) {
            state_.rupees = std::max<s64>(0, rupees);
        }

        // 5. Equipped Gear Names
        std::string eq_wpn, eq_bow, eq_shd;
        if (totk_mem::ReadString64(h, ds, totk_mem::kHashEquipWeaponName, totk_mem::kHashEquipWeaponAlt, eq_wpn) && !eq_wpn.empty()) {
            state_.eq_weapon_actor = eq_wpn;
            const auto* info = FindItemInfo(eq_wpn.c_str());
            state_.eq_weapon_name = (info && info->name_fr[0]) ? info->name_fr : eq_wpn;
            state_.eq_weapon_icon = GetItemIconPath(eq_wpn.c_str(), info, 0);
        }
        s32 wpn_life = 0;
        if (totk_mem::ReadInt(h, ds, totk_mem::kHashEquipWeaponLife, 0, wpn_life) && wpn_life > 0) {
            state_.eq_weapon_life = wpn_life > 100 ? wpn_life / 100 : wpn_life;
        }
        if (totk_mem::ReadString64(h, ds, totk_mem::kHashEquipBowName, totk_mem::kHashEquipBowAlt, eq_bow) && !eq_bow.empty()) {
            state_.eq_bow_actor = eq_bow;
            const auto* info = FindItemInfo(eq_bow.c_str());
            state_.eq_bow_name = (info && info->name_fr[0]) ? info->name_fr : eq_bow;
            state_.eq_bow_icon = GetItemIconPath(eq_bow.c_str(), info, 1);
        }
        s32 bow_life = 0;
        if (totk_mem::ReadInt(h, ds, totk_mem::kHashEquipBowLife, 0, bow_life) && bow_life > 0) {
            state_.eq_bow_life = bow_life > 100 ? bow_life / 100 : bow_life;
        }
        if (totk_mem::ReadString64(h, ds, totk_mem::kHashEquipShieldName, totk_mem::kHashEquipShieldAlt, eq_shd) && !eq_shd.empty()) {
            state_.eq_shield_actor = eq_shd;
            const auto* info = FindItemInfo(eq_shd.c_str());
            state_.eq_shield_name = (info && info->name_fr[0]) ? info->name_fr : eq_shd;
            state_.eq_shield_icon = GetItemIconPath(eq_shd.c_str(), info, 2);
        }
        s32 shd_life = 0;
        if (totk_mem::ReadInt(h, ds, totk_mem::kHashEquipShieldLife, 0, shd_life) && shd_life > 0) {
            state_.eq_shield_life = shd_life > 100 ? shd_life / 100 : shd_life;
        }

        // 6. Arrows count
        std::vector<s32> arrow_stocks;
        if (totk_mem::ReadIntArray(h, ds, totk_mem::kHashPouchArrowStock, 0, arrow_stocks, 8) && !arrow_stocks.empty()) {
            s64 total_arrows = 0;
            for (s32 st : arrow_stocks) {
                if (st > 0 && st < 9999) total_arrows += st;
            }
            state_.arrows = total_arrows;
        }

        // 7. Pouch Inventory Arrays (rate-limited to 1Hz)
        if ((state_.pouch_poll_tick++ % 60) == 0) {
            PopulatePouchCategory(h, ds, 0,
                                  totk_mem::kHashPouchWeaponName,   totk_mem::kHashPouchWeaponNameAlt, 22, "Weapon_",
                                  totk_mem::kHashPouchWeaponLife,   totk_mem::kHashPouchWeaponLifeAlt, 78,
                                  totk_mem::kHashPouchWeaponFuse,   totk_mem::kHashPouchWeaponFuseAlt, 21,
                                  eq_wpn);
            PopulatePouchCategory(h, ds, 1,
                                  totk_mem::kHashPouchBowName,      totk_mem::kHashPouchBowNameAlt,    12, "Weapon_Bow",
                                  totk_mem::kHashPouchBowLife,      totk_mem::kHashPouchBowLifeAlt,    50,
                                  0, 0, -1,
                                  eq_bow);
            PopulatePouchCategory(h, ds, 2,
                                  totk_mem::kHashPouchShieldName,   totk_mem::kHashPouchShieldNameAlt, 18, "Weapon_Shield",
                                  totk_mem::kHashPouchShieldLife,   totk_mem::kHashPouchShieldLifeAlt, 67,
                                  totk_mem::kHashPouchShieldFuse,   0, 17,
                                  eq_shd);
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

        // Real-time Equipped Gear Resolution with Stickiness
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
        }

        for (const auto& m : state_.pouch[4]) {
            if (m.actor == "Item_Ore_L") {
                state_.zonaite = m.value;
                break;
            }
        }

        // 8. Active ability sync from game
        s32 cur_ability_val = 0;
        if (totk_mem::ReadEnum(h, ds, totk_mem::kHashAbility, cur_ability_val, &state_.ability_val_addr)) {
            for (size_t a = 0; a < totk_mem::kAbilityValues.size(); ++a) {
                if (totk_mem::kAbilityValues[a] == cur_ability_val) {
                    state_.active_ability = static_cast<s64>(a);
                    break;
                }
            }
        }

        // 9. Round-robin lazy quest step poller
        for (int qstep = 0; qstep < 2; ++qstep) {
            const size_t qi = state_.quest_poll_cursor;
            state_.quest_poll_cursor = (state_.quest_poll_cursor + 1) % totk_data::kQuestCount;
            const auto& q = totk_data::kQuests[qi];
            if (!q.id || q.id[0] == '\\0') continue;

            char step_key[80];
            std::snprintf(step_key, sizeof(step_key), "Step_%s", q.id);
            const u32 step_hash = totk_mem::MurmurHash3_32(step_key);
            s32 step_val = 0;
            if (totk_mem::ReadEnum(h, ds, step_hash, step_val)) {
                if (step_val == 1275749364 || step_val == 5 || step_val == 6) {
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
            }
        }
    }

    void PublishAll(const EdenDsmodHostApi& h) {
        if (!h.publish_i64 || !h.publish_f64 || !h.publish_text) {
            return;
        }

        h.publish_i64(h.userdata, "totk.live_connected", state_.live_connected ? 1 : 0);
        h.publish_i64(h.userdata, "totk.player_spawned", state_.player_spawned ? 1 : 0);

        // Map telemetry
        h.publish_f64(h.userdata, "totk.map.x", state_.pos_x);
        h.publish_f64(h.userdata, "totk.map.y", state_.pos_z);
        h.publish_f64(h.userdata, "totk.map.z", state_.pos_y);
        h.publish_f64(h.userdata, "totk.map.heading", state_.heading);
        h.publish_i64(h.userdata, "totk.map.layer", state_.map_layer);
        h.publish_i64(h.userdata, "totk.map.player_layer", state_.player_layer);
        h.publish_i64(h.userdata, "totk.map.valid", state_.player_spawned ? 1 : 0);

        static const char* const kLayerTex[3] = {
            "module:totk:map/sky",
            "module:totk:map/surface",
            "module:totk:map/depths",
        };
        h.publish_text(h.userdata, "totk.map.layer_tex", kLayerTex[std::clamp<size_t>(static_cast<size_t>(state_.map_layer), 0, 2)]);

        // Player Vitals
        h.publish_i64(h.userdata, "totk.hearts", state_.hearts);
        h.publish_i64(h.userdata, "totk.max_hearts", state_.max_hearts);
        h.publish_i64(h.userdata, "totk.extra_hearts", state_.extra_hearts);
        h.publish_i64(h.userdata, "totk.gloom_hearts", state_.gloom_hearts);
        h.publish_i64(h.userdata, "totk.stamina_wheels", state_.stamina_wheels);
        h.publish_i64(h.userdata, "totk.stamina_pct", state_.stamina_pct);
        h.publish_i64(h.userdata, "totk.battery_cells", state_.battery_cells);
        h.publish_i64(h.userdata, "totk.rupees", state_.rupees);
        h.publish_i64(h.userdata, "totk.zonaite", state_.zonaite);
        h.publish_i64(h.userdata, "totk.poes", state_.poes);
        h.publish_i64(h.userdata, "totk.arrows", state_.arrows);

        char buf[256];
        std::snprintf(buf, sizeof(buf), "%lld", static_cast<long long>(state_.rupees));
        h.publish_text(h.userdata, "totk.rupees_text", buf);
        std::snprintf(buf, sizeof(buf), "%lld", static_cast<long long>(state_.zonaite));
        h.publish_text(h.userdata, "totk.zonaite_text", buf);
        std::snprintf(buf, sizeof(buf), "%lld", static_cast<long long>(state_.arrows));
        h.publish_text(h.userdata, "totk.arrows_text", buf);

        std::snprintf(buf, sizeof(buf), "%lld / %lld", static_cast<long long>(state_.hearts), static_cast<long long>(state_.max_hearts));
        h.publish_text(h.userdata, "totk.hearts_text", buf);
        std::snprintf(buf, sizeof(buf), "%lld%% (%lld roues)", static_cast<long long>(state_.stamina_pct), static_cast<long long>(state_.stamina_wheels));
        h.publish_text(h.userdata, "totk.stamina_text", buf);
        std::snprintf(buf, sizeof(buf), "%lld / 16 cellules", static_cast<long long>(state_.battery_cells));
        h.publish_text(h.userdata, "totk.battery_text", buf);

        // Heart pips 0..39
        for (int i = 0; i < 40; ++i) {
            char key_src[32], key_vis[32];
            std::snprintf(key_src, sizeof(key_src), "totk.heart.%d.src", i);
            std::snprintf(key_vis, sizeof(key_vis), "totk.heart.%d.vis", i);
            const s64 total_shown = std::min<s64>(40, state_.max_hearts + state_.extra_hearts);
            if (i < total_shown) {
                h.publish_i64(h.userdata, key_vis, 1);
                if (i < state_.hearts) {
                    h.publish_text(h.userdata, key_src, "module:totk:ui/icon_heart");
                } else if (i < state_.max_hearts) {
                    h.publish_text(h.userdata, key_src, "module:totk:ui/icon_heart_empty");
                } else if (i < state_.max_hearts + state_.extra_hearts) {
                    h.publish_text(h.userdata, key_src, "module:totk:ui/icon_heart_gold");
                } else {
                    h.publish_text(h.userdata, key_src, "module:totk:ui/icon_heart_empty");
                }
            } else {
                h.publish_i64(h.userdata, key_vis, 0);
                h.publish_text(h.userdata, key_src, "module:totk:ui/icon_heart_empty");
            }
        }

        // Page 1 Gear: Weapon with separate Name, Attack power, and Durability gauge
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
        h.publish_text(h.userdata, "totk.eq.shield.dur_text", buf);

        h.publish_i64(h.userdata, "totk.ability", state_.active_ability);
        static const char* const kAbilityNames[6] = {
            "EMPRISE", "AMALGAME", "INFILTRATION", "RÉTROSPECTIVE", "DUPLICATA", "APPAREIL PHOTO"
        };
        h.publish_text(h.userdata, "totk.ability_name", kAbilityNames[std::clamp<size_t>(static_cast<size_t>(state_.active_ability), 0, 5)]);
        for (int a = 0; a < 6; ++a) {
            char ksel[32];
            std::snprintf(ksel, sizeof(ksel), "totk.ability.%d.sel", a);
            h.publish_i64(h.userdata, ksel, (state_.active_ability == a) ? 1 : 0);
        }

        // Inventory UI State
        static const auto s_inv_keys = []() {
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
        }();

        const int tab = static_cast<int>(std::clamp<s64>(state_.inv_tab, 0, 6));
        const auto& items = state_.pouch[tab];
        h.publish_i64(h.userdata, "totk.inv.tab", tab);
        h.publish_i64(h.userdata, "totk.inv.count", static_cast<s64>(items.size()));

        if (items.empty()) {
            std::snprintf(buf, sizeof(buf), "Poche vide");
        } else {
            std::snprintf(buf, sizeof(buf), "%zu / %zu objets",
                          std::min<size_t>(items.size(), static_cast<size_t>(state_.inv_selected + 1)),
                          items.size());
        }
        h.publish_text(h.userdata, "totk.inv.page_text", buf);
        h.publish_text(h.userdata, "totk.inv.scroll_text", buf);

        // Continuous Scroll Array: publish up to 120 items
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
        }

        // Details Panel for Selected Item
        const size_t sel_item_idx = static_cast<size_t>(std::clamp<s64>(state_.inv_selected, 0,
            static_cast<s64>(items.size() > 0 ? items.size() - 1 : 0)));
        if (sel_item_idx < items.size()) {
            const auto& it = items[sel_item_idx];
            h.publish_i64(h.userdata, "totk.inv.detail.has_fuse", it.has_fuse ? 1 : 0);
            h.publish_text(h.userdata, "totk.inv.detail.fuse_icon", it.fuse_icon.c_str());
            if (!it.fuse_name.empty()) {
                std::snprintf(buf, sizeof(buf), "%s [Amalgame : %s]", it.name_fr.c_str(), it.fuse_name.c_str());
            } else {
                std::snprintf(buf, sizeof(buf), "%s", it.name_fr.c_str());
            }
            h.publish_text(h.userdata, "totk.inv.detail.name", buf);
            h.publish_text(h.userdata, "totk.inv.detail.icon", it.icon.c_str());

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
            }
        } else if (!items.empty()) {
            const auto& it = items[0];
            h.publish_text(h.userdata, "totk.inv.detail.name", it.name_fr.c_str());
            h.publish_text(h.userdata, "totk.inv.detail.icon", it.icon.c_str());
            h.publish_text(h.userdata, "totk.inv.detail.desc", it.desc_fr.c_str());
            h.publish_text(h.userdata, "totk.inv.detail.stat", "");
            h.publish_text(h.userdata, "totk.inv.detail.equip_label", "ÉQUIPER");
        }

        """

full_code = prefix + middle_block + suffix
with open(cpp_path, "w", encoding="utf-8") as f:
    f.write(full_code)

print("Repaired and reconstructed 0100F2C0115B6000.cpp successfully!")
