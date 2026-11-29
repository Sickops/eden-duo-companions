import re

cpp_file = 'eden-duo-companions/native/modules/0100F2C0115B6000.cpp'
with open(cpp_file, 'r', encoding='utf-8') as f:
    code = f.read()

# 1. Update EquipPouchItem
old_equip_func = """    void EquipPouchItem(const EdenDsmodHostApi& h, int tab, size_t item_idx) {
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
                // 1. Write active slot index (IntArray 80)
                totk_mem::WriteIntArrayElement(h, ds, 0xb80e3dbbU, 0, 0, s32_idx, 80);
                // 2. Update BoolArray 534 (0x95328ec8) for every slot so game engine marks it equipped
                for (size_t k = 0; k < items.size(); ++k) {
                    totk_mem::WriteBoolArrayElement(h, ds, 0x95328ec8U, static_cast<size_t>(items[k].slot_idx), (k == item_idx));
                }
                // 3. Update direct weapon actor name
                totk_mem::WriteString64(h, ds, totk_mem::kHashEquipWeaponName, totk_mem::kHashEquipWeaponAlt, it.actor);
                // 4. Trigger virtual Plus pulse sequence to force in-game 3D gear reload
                state_.equip_seq_step = 1;
                state_.equip_seq_tick = 0;
                if (h.log) {
                    char lbuf[160];
                    std::snprintf(lbuf, sizeof(lbuf), "[TOTK_EQUIP_WPN] slot=%d actor=%s fuse=%s",
                                  s32_idx, it.actor.c_str(), it.fuse_actor.c_str());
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
                // 1. Write active slot index (IntArray 51)
                totk_mem::WriteIntArrayElement(h, ds, 0x2cf18d2bU, 0, 0, s32_idx, 51);
                // 2. Update BoolArray 522 (0x6dd16f26)
                for (size_t k = 0; k < items.size(); ++k) {
                    totk_mem::WriteBoolArrayElement(h, ds, 0x6dd16f26U, static_cast<size_t>(items[k].slot_idx), (k == item_idx));
                }
                // 3. Update direct bow actor name
                totk_mem::WriteString64(h, ds, totk_mem::kHashEquipBowName, totk_mem::kHashEquipBowAlt, it.actor);
                // 4. Trigger virtual Plus pulse sequence
                state_.equip_seq_step = 1;
                state_.equip_seq_tick = 0;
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
                // 1. Write active slot index (IntArray 68)
                totk_mem::WriteIntArrayElement(h, ds, 0x350ad90eU, 0, 0, s32_idx, 68);
                // 2. Update BoolArray 529 (0x09ebd0e6)
                for (size_t k = 0; k < items.size(); ++k) {
                    totk_mem::WriteBoolArrayElement(h, ds, 0x09ebd0e6U, static_cast<size_t>(items[k].slot_idx), (k == item_idx));
                }
                // 3. Update direct shield actor name
                totk_mem::WriteString64(h, ds, totk_mem::kHashEquipShieldName, totk_mem::kHashEquipShieldAlt, it.actor);
                // 4. Trigger virtual Plus pulse sequence
                state_.equip_seq_step = 1;
                state_.equip_seq_tick = 0;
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
                // 1. Write active slot index
                totk_mem::WriteIntArrayElement(h, ds, kArmorIdxHashes[part], 0, 0, s32_idx, kArmorSchemas[part]);
                // 2. Update BoolArray 519 (0x6a7d536b) for all armor items
                for (size_t k = 0; k < items.size(); ++k) {
                    const auto* kinfo = FindItemInfo(items[k].actor.c_str());
                    if (GetArmorSlotKind(items[k].actor, kinfo) == part) {
                        totk_mem::WriteBoolArrayElement(h, ds, 0x6a7d536bU, static_cast<size_t>(items[k].slot_idx), (k == item_idx));
                    }
                }
                // 3. Write direct armor string
                totk_mem::WriteString64(h, ds, kHashEquipArmor[part], 0, it.actor);
                // 4. Trigger virtual Plus pulse sequence
                state_.equip_seq_step = 1;
                state_.equip_seq_tick = 0;
                if (h.log) {
                    char lbuf[160];
                    std::snprintf(lbuf, sizeof(lbuf), "[TOTK_EQUIP_ARMOR] part=%d slot=%d actor=%s",
                                  part, s32_idx, it.actor.c_str());
                    h.log(h.userdata, EDEN_DSMOD_LOG_INFO, lbuf);
                }
            }
        }
    }"""

new_equip_func = """    void EquipPouchItem(const EdenDsmodHostApi& h, int tab, size_t item_idx) {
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
                // 1. Write active slot index (IntArray 80) to BOTH elements 0 and 1
                totk_mem::WriteIntArrayElement(h, ds, 0xb80e3dbbU, 0, 0, s32_idx, 80);
                totk_mem::WriteIntArrayElement(h, ds, 0xb80e3dbbU, 0, 1, s32_idx, 80);
                // 2. Update BoolArray 534 (0x95328ec8) for every slot so game engine marks it equipped
                for (size_t k = 0; k < items.size(); ++k) {
                    totk_mem::WriteBoolArrayElement(h, ds, 0x95328ec8U, static_cast<size_t>(items[k].slot_idx), (k == item_idx));
                }
                // 3. Update direct weapon actor name
                totk_mem::WriteString64(h, ds, totk_mem::kHashEquipWeaponName, totk_mem::kHashEquipWeaponAlt, it.actor);
                // 4. Trigger virtual Plus pulse sequence to force in-game 3D gear reload
                state_.equip_seq_step = 1;
                state_.equip_seq_tick = 0;
                TOTK_LOG("[TOTK_EQUIP] Weapon slot=%d actor=%s fuse=%s", s32_idx, it.actor.c_str(), it.fuse_actor.c_str());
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
                // 1. Write active slot index (IntArray 51) to BOTH elements 0 and 1
                totk_mem::WriteIntArrayElement(h, ds, 0x2cf18d2bU, 0, 0, s32_idx, 51);
                totk_mem::WriteIntArrayElement(h, ds, 0x2cf18d2bU, 0, 1, s32_idx, 51);
                // 2. Update BoolArray 522 (0x6dd16f26)
                for (size_t k = 0; k < items.size(); ++k) {
                    totk_mem::WriteBoolArrayElement(h, ds, 0x6dd16f26U, static_cast<size_t>(items[k].slot_idx), (k == item_idx));
                }
                // 3. Update direct bow actor name
                totk_mem::WriteString64(h, ds, totk_mem::kHashEquipBowName, totk_mem::kHashEquipBowAlt, it.actor);
                // 4. Trigger virtual Plus pulse sequence
                state_.equip_seq_step = 1;
                state_.equip_seq_tick = 0;
                TOTK_LOG("[TOTK_EQUIP] Bow slot=%d actor=%s", s32_idx, it.actor.c_str());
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
                // 1. Write active slot index (IntArray 68) to BOTH elements 0 and 1
                totk_mem::WriteIntArrayElement(h, ds, 0x350ad90eU, 0, 0, s32_idx, 68);
                totk_mem::WriteIntArrayElement(h, ds, 0x350ad90eU, 0, 1, s32_idx, 68);
                // 2. Update BoolArray 529 (0x09ebd0e6)
                for (size_t k = 0; k < items.size(); ++k) {
                    totk_mem::WriteBoolArrayElement(h, ds, 0x09ebd0e6U, static_cast<size_t>(items[k].slot_idx), (k == item_idx));
                }
                // 3. Update direct shield actor name
                totk_mem::WriteString64(h, ds, totk_mem::kHashEquipShieldName, totk_mem::kHashEquipShieldAlt, it.actor);
                // 4. Trigger virtual Plus pulse sequence
                state_.equip_seq_step = 1;
                state_.equip_seq_tick = 0;
                TOTK_LOG("[TOTK_EQUIP] Shield slot=%d actor=%s fuse=%s", s32_idx, it.actor.c_str(), it.fuse_actor.c_str());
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
                // 1. Write active slot index to BOTH elements 0 and 1
                totk_mem::WriteIntArrayElement(h, ds, kArmorIdxHashes[part], 0, 0, s32_idx, kArmorSchemas[part]);
                totk_mem::WriteIntArrayElement(h, ds, kArmorIdxHashes[part], 0, 1, s32_idx, kArmorSchemas[part]);
                // 2. Update BoolArray 519 (0x6a7d536b) for all armor items
                for (size_t k = 0; k < items.size(); ++k) {
                    const auto* kinfo = FindItemInfo(items[k].actor.c_str());
                    if (GetArmorSlotKind(items[k].actor, kinfo) == part) {
                        totk_mem::WriteBoolArrayElement(h, ds, 0x6a7d536bU, static_cast<size_t>(items[k].slot_idx), (k == item_idx));
                    }
                }
                // 3. Write direct armor string
                totk_mem::WriteString64(h, ds, kHashEquipArmor[part], 0, it.actor);
                // 4. Trigger virtual Plus pulse sequence
                state_.equip_seq_step = 1;
                state_.equip_seq_tick = 0;
                TOTK_LOG("[TOTK_EQUIP] Armor part=%d slot=%d actor=%s", part, s32_idx, it.actor.c_str());
            }
        }
    }"""

if old_equip_func in code:
    code = code.replace(old_equip_func, new_equip_func, 1)
    print("Updated EquipPouchItem successfully!")
else:
    print("ERROR: old_equip_func not matched")

# 2. Update pulse sequence in PublishAll
old_publish = """        // Controller Pulse Simulation for Equipment & Fast Travel Warp
        s64 pulse_gate = 0;
        s64 pulse_menu = 0;
        s64 pulse_minus = 0;
        s64 pulse_a = 0;

        if (state_.equip_seq_step > 0) {
            state_.equip_seq_tick++;
            if (state_.equip_seq_step == 1) {
                // Step 1: Open Pause Menu (Plus) - hold for 4 frames
                if (state_.equip_seq_tick <= 4) {
                    pulse_gate = 1;
                    pulse_menu = 1;
                } else if (state_.equip_seq_tick >= 25) {
                    // Menu is open and pouch is loaded, advance to Step 2 to close
                    state_.equip_seq_step = 2;
                    state_.equip_seq_tick = 0;
                }
            } else if (state_.equip_seq_step == 2) {
                // Step 2: Close Pause Menu (Plus) - hold for 4 frames
                if (state_.equip_seq_tick <= 4) {
                    pulse_gate = 1;
                    pulse_menu = 1;
                } else if (state_.equip_seq_tick >= 10) {
                    state_.equip_seq_step = 0;
                    state_.equip_seq_tick = 0;
                }
            }
        } else if (state_.warp_seq_step > 0) {
            state_.warp_seq_tick++;

            // Every frame while map sequence is active: enforce cursor & map center on target shrine!
            if (h.main_base && h.write_memory) {
                u64 map_obj = 0;
                if (ReadGuest(h, h.main_base + 0x43156a0ULL, map_obj) && map_obj >= 0x100000) {
                    const float tx = state_.teleport_target_xyz[0];
                    const float tz = state_.teleport_target_xyz[2];
                    WriteGuest(h, map_obj + 0x2c8ULL, tx); // cursor X
                    WriteGuest(h, map_obj + 0x2ccULL, tz); // cursor Z
                    WriteGuest(h, map_obj + 0x2d8ULL, tx); // map center X
                    WriteGuest(h, map_obj + 0x2dcULL, tz); // map center Z
                }
            }

            if (state_.warp_seq_step == 1) {
                // Step 1: Open Purah Pad Map (Minus) - hold for 4 frames
                if (state_.warp_seq_tick <= 4) {
                    pulse_gate = 1;
                    pulse_minus = 1;
                } else if (state_.warp_seq_tick >= 65) {
                    // Map is fully open and centered on the shrine, advance to Step 2
                    state_.warp_seq_step = 2;
                    state_.warp_seq_tick = 0;
                }
            } else if (state_.warp_seq_step == 2) {
                // Step 2: Select Shrine / Tower under cursor (A) - hold for 4 frames
                if (state_.warp_seq_tick <= 4) {
                    pulse_gate = 1;
                    pulse_a = 1;
                } else if (state_.warp_seq_tick >= 30) {
                    // Prompt "Voyager vers..." is open, advance to Step 3
                    state_.warp_seq_step = 3;
                    state_.warp_seq_tick = 0;
                }
            } else if (state_.warp_seq_step == 3) {
                // Step 3: Choose "Voyager" (A) - hold for 4 frames
                if (state_.warp_seq_tick <= 4) {
                    pulse_gate = 1;
                    pulse_a = 1;
                } else if (state_.warp_seq_tick >= 25) {
                    // Confirmation "Oui / Non" is open, advance to Step 4
                    state_.warp_seq_step = 4;
                    state_.warp_seq_tick = 0;
                }
            } else if (state_.warp_seq_step == 4) {
                // Step 4: Confirm "Oui" (A) - hold for 4 frames
                if (state_.warp_seq_tick <= 4) {
                    pulse_gate = 1;
                    pulse_a = 1;
                } else if (state_.warp_seq_tick >= 20) {
                    state_.warp_seq_step = 0;
                    state_.warp_seq_tick = 0;
                }
            }
        }"""

new_publish = """        // Controller Pulse Simulation for Equipment & Fast Travel Warp
        s64 pulse_gate = 0;
        s64 pulse_menu = 0;
        s64 pulse_minus = 0;
        s64 pulse_a = 0;

        if (state_.equip_seq_step > 0) {
            state_.equip_seq_tick++;
            if (state_.equip_seq_step == 1) {
                // Step 1: Open Pause Menu (Plus) - 1 frame pulse
                if (state_.equip_seq_tick == 1) {
                    pulse_gate = 1;
                    pulse_menu = 1;
                    TOTK_LOG("[TOTK_SEQ] Step 1: Plus Menu Open pulse");
                } else if (state_.equip_seq_tick >= 25) {
                    // Menu is open and pouch is loaded, advance to Step 2 to close
                    state_.equip_seq_step = 2;
                    state_.equip_seq_tick = 0;
                }
            } else if (state_.equip_seq_step == 2) {
                // Step 2: Close Pause Menu (Plus) - 1 frame pulse
                if (state_.equip_seq_tick == 1) {
                    pulse_gate = 1;
                    pulse_menu = 1;
                    TOTK_LOG("[TOTK_SEQ] Step 2: Plus Menu Close pulse");
                } else if (state_.equip_seq_tick >= 15) {
                    state_.equip_seq_step = 0;
                    state_.equip_seq_tick = 0;
                    TOTK_LOG("[TOTK_SEQ] Equip sequence finished!");
                }
            }
        } else if (state_.warp_seq_step > 0) {
            state_.warp_seq_tick++;

            // Every frame while map sequence is active: enforce cursor & map center on target shrine!
            u64 map_obj = 0;
            if (h.main_base && h.write_memory) {
                if (ReadGuest(h, h.main_base + 0x43156a0ULL, map_obj) && map_obj >= 0x100000) {
                    const float tx = state_.teleport_target_xyz[0];
                    const float tz = state_.teleport_target_xyz[2];
                    WriteGuest(h, map_obj + 0x2c8ULL, tx); // cursor X
                    WriteGuest(h, map_obj + 0x2ccULL, tz); // cursor Z
                    WriteGuest(h, map_obj + 0x2d8ULL, tx); // map center X
                    WriteGuest(h, map_obj + 0x2dcULL, tz); // map center Z
                }
            }

            if (state_.warp_seq_step == 1) {
                // Step 1: Open Purah Pad Map (Minus) - 1 frame pulse
                if (state_.warp_seq_tick == 1) {
                    pulse_gate = 1;
                    pulse_minus = 1;
                    TOTK_LOG("[TOTK_WARP] Step 1: Open Map (Minus), target=(%.1f, %.1f), map_obj=0x%llx",
                             state_.teleport_target_xyz[0], state_.teleport_target_xyz[2], (unsigned long long)map_obj);
                } else if (state_.warp_seq_tick >= 65) {
                    // Map is fully open and centered on the shrine, advance to Step 2
                    state_.warp_seq_step = 2;
                    state_.warp_seq_tick = 0;
                }
            } else if (state_.warp_seq_step == 2) {
                // Step 2: Select Shrine / Tower under cursor (A) - 1 frame pulse
                if (state_.warp_seq_tick == 1) {
                    pulse_gate = 1;
                    pulse_a = 1;
                    TOTK_LOG("[TOTK_WARP] Step 2: Select Shrine under cursor (A)");
                } else if (state_.warp_seq_tick >= 30) {
                    // Prompt "Voyager vers..." is open, advance to Step 3
                    state_.warp_seq_step = 3;
                    state_.warp_seq_tick = 0;
                }
            } else if (state_.warp_seq_step == 3) {
                // Step 3: Choose "Voyager" (A) - 1 frame pulse
                if (state_.warp_seq_tick == 1) {
                    pulse_gate = 1;
                    pulse_a = 1;
                    TOTK_LOG("[TOTK_WARP] Step 3: Choose Voyager (A)");
                } else if (state_.warp_seq_tick >= 25) {
                    // Confirmation "Oui / Non" is open, advance to Step 4
                    state_.warp_seq_step = 4;
                    state_.warp_seq_tick = 0;
                }
            } else if (state_.warp_seq_step == 4) {
                // Step 4: Confirm "Oui" (A) - 1 frame pulse
                if (state_.warp_seq_tick == 1) {
                    pulse_gate = 1;
                    pulse_a = 1;
                    TOTK_LOG("[TOTK_WARP] Step 4: Confirm Oui (A)");
                } else if (state_.warp_seq_tick >= 20) {
                    state_.warp_seq_step = 0;
                    state_.warp_seq_tick = 0;
                    TOTK_LOG("[TOTK_WARP] Warp sequence finished!");
                }
            }
        }"""

if old_publish in code:
    code = code.replace(old_publish, new_publish, 1)
    print("Updated PublishAll pulse simulation successfully!")
else:
    print("ERROR: old_publish not matched")

# 3. Update HandleAction map_teleport
old_act_tp = """                char tbuf[96];
                std::snprintf(tbuf, sizeof(tbuf), "T\\xc3\\x89L\\xc3\\x89PORTATION: %s", sp.name.c_str());
                state_.teleport_status_text = tbuf;
                state_.teleport_target_xyz = target_xyz;
                state_.pos_x = target_xyz[0];
                state_.pos_y = target_xyz[1];
                state_.pos_z = target_xyz[2];
                state_.teleport_hold_ticks = 180;

                // Start the virtual teleport sequence
                state_.warp_seq_step = 1;
                state_.warp_seq_tick = 0;

                if (has_host_) {
                    char log_msg[128];
                    std::snprintf(log_msg, sizeof(log_msg), "[TOTK] Teleport to %s (%.1f, %.1f, %.1f)", sp.name.c_str(), target_xyz[0], target_xyz[1], target_xyz[2]);
                    if (last_host_.log) last_host_.log(last_host_.userdata, EDEN_DSMOD_LOG_INFO, log_msg);
                    PublishAll(last_host_);
                }"""

new_act_tp = """                char tbuf[96];
                std::snprintf(tbuf, sizeof(tbuf), "T\\xc3\\x89L\\xc3\\x89PORTATION: %s", sp.name.c_str());
                state_.teleport_status_text = tbuf;
                state_.teleport_target_xyz = target_xyz;
                state_.pos_x = target_xyz[0];
                state_.pos_y = target_xyz[1];
                state_.pos_z = target_xyz[2];
                state_.teleport_hold_ticks = 180;

                // Start the virtual teleport sequence
                state_.warp_seq_step = 1;
                state_.warp_seq_tick = 0;

                TOTK_LOG("[TOTK_ACTION] map_teleport to %s (%.1f, %.1f, %.1f)", sp.name.c_str(), target_xyz[0], target_xyz[1], target_xyz[2]);
                if (has_host_) {
                    PublishAll(last_host_);
                }"""

if old_act_tp in code:
    code = code.replace(old_act_tp, new_act_tp, 1)
    print("Updated HandleAction map_teleport successfully!")
else:
    print("ERROR: old_act_tp not matched")

with open(cpp_file, 'w', encoding='utf-8') as f:
    f.write(code)

print("Saved updated 0100F2C0115B6000.cpp")
