import os

cpp_path = r'eden-duo-companions/native/modules/0100F2C0115B6000.cpp'
with open(cpp_path, 'r', encoding='utf-8') as f:
    code = f.read()

# 1. Update ApplyPlayerTeleportInRam
old_tp = """inline void ApplyPlayerTeleportInRam(const EdenDsmodHostApi& h, u64 ds, u64 cached_mgr_addr,
                                     const std::array<float, 3>& old_xyz,
                                     const std::array<float, 3>& target_xyz,
                                     bool trigger_warp_flag = false) {
    if (!h.write_memory) return;
    bool w1 = false, w2 = false, w3 = false;
    if (ds >= 0x100000) {
        w1 = WriteVec3(h, ds, kHashCurrentPos, kHashCurrentPosAlt, target_xyz);
        w2 = WriteVec3(h, ds, kHashSavePos, kHashSavePosAlt, target_xyz);
        w3 = WriteVec3(h, ds, 0x8773f02dU, 0x6ac2686bU, target_xyz);
    }
    if (h.log) {
        char dbg_tp[160];
        std::snprintf(dbg_tp, sizeof(dbg_tp), "[TOTK_TP] Teleport in RAM: ds=0x%llx, w1=%d, w2=%d, w3=%d to (%.1f, %.1f, %.1f)",
            static_cast<unsigned long long>(ds), w1 ? 1 : 0, w2 ? 1 : 0, w3 ? 1 : 0,
            target_xyz[0], target_xyz[1], target_xyz[2]);
        h.log(h.userdata, EDEN_DSMOD_LOG_INFO, dbg_tp);
    }
}"""

new_tp = """inline void ApplyPlayerTeleportInRam(const EdenDsmodHostApi& h, u64 ds, u64 cached_mgr_addr,
                                     const std::array<float, 3>& old_xyz,
                                     const std::array<float, 3>& target_xyz,
                                     bool trigger_warp_flag = false) {
    if (!h.write_memory) return;
    bool w1 = false, w2 = false, w3 = false;
    if (ds >= 0x100000) {
        w1 = WriteVec3(h, ds, kHashCurrentPos, kHashCurrentPosAlt, target_xyz);
        w2 = WriteVec3(h, ds, kHashSavePos, kHashSavePosAlt, target_xyz);
        w3 = WriteVec3(h, ds, 0x8773f02dU, 0x6ac2686bU, target_xyz);
    }
    // Update PlayerActor 3D transform directly in Havok/Physics RAM
    if (h.main_base) {
        u64 p1 = 0, p2 = 0, player_actor = 0;
        if (ReadGuestU64(h, h.main_base + 0x4559628ULL, p1) && p1 >= 0x100000) {
            if (ReadGuestU64(h, p1 + 0x0ULL, p2) && p2 >= 0x100000) {
                if (ReadGuestU64(h, p2 + 0x60ULL, player_actor) && player_actor >= 0x100000) {
                    u64 tr = 0;
                    if (ReadGuestU64(h, player_actor + 0x220ULL, tr) && tr >= 0x100000) {
                        u64 pos_obj = 0;
                        if (ReadGuestU64(h, tr + 0xe0ULL, pos_obj) && pos_obj >= 0x100000) {
                            WriteGuest(h, pos_obj + 0x0ULL, target_xyz);
                        }
                        WriteGuest(h, tr + 0xe0ULL, target_xyz);
                    }
                }
            }
        }
        // Also update Map UI cursor & center to shrine coordinates
        u64 map_obj = 0;
        if (ReadGuestU64(h, h.main_base + 0x43156a0ULL, map_obj) && map_obj >= 0x100000) {
            const float tx = target_xyz[0];
            const float tz = target_xyz[2];
            WriteGuest(h, map_obj + 0x2c8ULL, tx);
            WriteGuest(h, map_obj + 0x2ccULL, tz);
            WriteGuest(h, map_obj + 0x2d8ULL, tx);
            WriteGuest(h, map_obj + 0x2dcULL, tz);
        }
    }
    if (h.log) {
        char dbg_tp[160];
        std::snprintf(dbg_tp, sizeof(dbg_tp), "[TOTK_TP] Teleport in RAM: ds=0x%llx, w1=%d, w2=%d, w3=%d to (%.1f, %.1f, %.1f)",
            static_cast<unsigned long long>(ds), w1 ? 1 : 0, w2 ? 1 : 0, w3 ? 1 : 0,
            target_xyz[0], target_xyz[1], target_xyz[2]);
        h.log(h.userdata, EDEN_DSMOD_LOG_INFO, dbg_tp);
    }
}"""

assert old_tp in code, "old_tp not found in code"
code = code.replace(old_tp, new_tp)

# 2. Update pulse_menu_timer in CompanionState struct
old_pulse_timer = """    std::string eq_armor_actor[3];
    s32 pulse_menu_timer{0};
    s32 warp_seq_step{0};
    s32 warp_seq_tick{0};"""

new_pulse_timer = """    std::string eq_armor_actor[3];
    s32 equip_seq_step{0};
    s32 equip_seq_tick{0};
    s32 warp_seq_step{0};
    s32 warp_seq_tick{0};"""

assert old_pulse_timer in code, "old_pulse_timer not found in code"
code = code.replace(old_pulse_timer, new_pulse_timer)

# 3. Update EquipPouchItem
old_equip = """    void EquipPouchItem(const EdenDsmodHostApi& h, int tab, size_t item_idx) {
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
    }"""

new_equip = """    void EquipPouchItem(const EdenDsmodHostApi& h, int tab, size_t item_idx) {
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

assert old_equip in code, "old_equip not found in code"
code = code.replace(old_equip, new_equip)

# 4. Replace pulse handling using exact indices
pulse_start_str = "if (state_.pulse_menu_timer > 0) {"
pulse_start_idx = code.find(pulse_start_str)
assert pulse_start_idx != -1, "pulse_start_str not found"

pulse_end_str = 'h.publish_i64(h.userdata, "totk.pulse_gate", pulse_gate);'
pulse_end_idx = code.find(pulse_end_str, pulse_start_idx)
assert pulse_end_idx != -1, "pulse_end_str not found"

new_publish_pulse = """if (state_.equip_seq_step > 0) {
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
                if (totk_mem::ReadGuestU64(h, h.main_base + 0x43156a0ULL, map_obj) && map_obj >= 0x100000) {
                    const float tx = state_.teleport_target_xyz[0];
                    const float tz = state_.teleport_target_xyz[2];
                    totk_mem::WriteGuest(h, map_obj + 0x2c8ULL, tx); // cursor X
                    totk_mem::WriteGuest(h, map_obj + 0x2ccULL, tz); // cursor Z
                    totk_mem::WriteGuest(h, map_obj + 0x2d8ULL, tx); // map center X
                    totk_mem::WriteGuest(h, map_obj + 0x2dcULL, tz); // map center Z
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
        }

        """

code = code[:pulse_start_idx] + new_publish_pulse + code[pulse_end_idx:]

with open(cpp_path, 'w', encoding='utf-8') as f:
    f.write(code)

print("SUCCESS: 0100F2C0115B6000.cpp successfully updated!")
