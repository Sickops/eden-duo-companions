import re

cpp_path = 'eden-duo-companions/native/modules/0100F2C0115B6000.cpp'
with open(cpp_path, 'r', encoding='utf-8') as f:
    code = f.read()

# 1. Add last_active_wi, last_active_bi, last_active_si to TotkState
if 's32 last_active_wi{-2};' not in code:
    code = code.replace(
        's64 inv_selected{0};',
        's64 inv_selected{0};\n    s32 last_active_wi{-2};\n    s32 last_active_bi{-2};\n    s32 last_active_si{-2};'
    )
    print("Added last_active gear tracking fields to TotkState")
else:
    print("last_active fields already present")

# 2. Add real-time gear tracking in ReadLiveGameMemory
# Find where active_wi pouch matching ends
old_wpn_code = """        if (active_wpn_entry) {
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
        }"""

new_wpn_code = old_wpn_code + """
        if (active_wi != state_.last_active_wi) {
            state_.last_active_wi = active_wi;
            if (state_.inv_tab == 0) {
                for (size_t k = 0; k < state_.pouch[0].size(); ++k) {
                    if (state_.pouch[0][k].equipped) {
                        state_.inv_selected = static_cast<s64>(k);
                        if (state_.inv_selected < state_.inv_scroll) {
                            state_.inv_scroll = state_.inv_selected;
                            state_.inv_page = state_.inv_scroll / 4;
                        } else if (state_.inv_selected >= state_.inv_scroll + 4) {
                            state_.inv_scroll = state_.inv_selected - 3;
                            state_.inv_page = state_.inv_scroll / 4;
                        }
                        break;
                    }
                }
            }
        }"""

if old_wpn_code in code:
    code = code.replace(old_wpn_code, new_wpn_code, 1)
    print("Added weapon real-time selection auto-follow")
else:
    print("ERROR: old_wpn_code not found")

# Bow tracking
old_bow_code = """        } else if (active_bi < 0) {
            state_.eq_bow_actor.clear();
            state_.eq_bow_name = "Aucun arc";
            state_.eq_bow_icon = "module:totk:icon/Weapon_Bow_038";
            state_.eq_bow_life = 0;
            state_.eq_bow_max_life = 0;
            state_.eq_bow_dur_pct = 0;
            state_.eq_bow_is_breaking = 0;
            state_.eq_bow_power = 0;
        }"""

new_bow_code = old_bow_code + """
        if (active_bi != state_.last_active_bi) {
            state_.last_active_bi = active_bi;
            if (state_.inv_tab == 1) {
                for (size_t k = 0; k < state_.pouch[1].size(); ++k) {
                    if (state_.pouch[1][k].equipped) {
                        state_.inv_selected = static_cast<s64>(k);
                        if (state_.inv_selected < state_.inv_scroll) {
                            state_.inv_scroll = state_.inv_selected;
                            state_.inv_page = state_.inv_scroll / 4;
                        } else if (state_.inv_selected >= state_.inv_scroll + 4) {
                            state_.inv_scroll = state_.inv_selected - 3;
                            state_.inv_page = state_.inv_scroll / 4;
                        }
                        break;
                    }
                }
            }
        }"""

if old_bow_code in code:
    code = code.replace(old_bow_code, new_bow_code, 1)
    print("Added bow real-time selection auto-follow")
else:
    print("ERROR: old_bow_code not found")

# Shield tracking
old_shd_code = """        } else if (active_si < 0) {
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
        }"""

new_shd_code = old_shd_code + """
        if (active_si != state_.last_active_si) {
            state_.last_active_si = active_si;
            if (state_.inv_tab == 2) {
                for (size_t k = 0; k < state_.pouch[2].size(); ++k) {
                    if (state_.pouch[2][k].equipped) {
                        state_.inv_selected = static_cast<s64>(k);
                        if (state_.inv_selected < state_.inv_scroll) {
                            state_.inv_scroll = state_.inv_selected;
                            state_.inv_page = state_.inv_scroll / 4;
                        } else if (state_.inv_selected >= state_.inv_scroll + 4) {
                            state_.inv_scroll = state_.inv_selected - 3;
                            state_.inv_page = state_.inv_scroll / 4;
                        }
                        break;
                    }
                }
            }
        }"""

if old_shd_code in code:
    code = code.replace(old_shd_code, new_shd_code, 1)
    print("Added shield real-time selection auto-follow")
else:
    print("ERROR: old_shd_code not found")

# 3. Remove 1Hz log spam
old_spam = """        // Periodic equip debug log (1Hz)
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
        }"""

if old_spam in code:
    code = code.replace(old_spam, "// Eliminated 1Hz log spam per zero-spam constraint", 1)
    print("Removed 1Hz TOTK_LIVE_GEAR log spam successfully!")
else:
    print("ERROR: old_spam not found")

# 4. Enforce shrine position during warp_seq_step 1 in PublishAll
old_warp_step1 = """            if (state_.warp_seq_step == 1) {
                // Step 1: Open Purah Pad Map (Minus) - 1 frame pulse
                if (state_.warp_seq_tick == 1) {"""

new_warp_step1 = """            // Continuous position pin to shrine coordinates during map opening
            const u64 ds = totk_mem::FindDataStore(h, state_.cached_mgr_addr);
            if (state_.warp_seq_step == 1 && ds >= 0x100000 && h.write_memory) {
                totk_mem::ApplyPlayerTeleportInRam(h, ds, state_.cached_mgr_addr, state_.teleport_target_xyz, state_.teleport_target_xyz);
            }

            if (state_.warp_seq_step == 1) {
                // Step 1: Open Purah Pad Map (Minus) - 1 frame pulse
                if (state_.warp_seq_tick == 1) {"""

if old_warp_step1 in code:
    code = code.replace(old_warp_step1, new_warp_step1, 1)
    print("Added continuous position pin during map opening")
else:
    print("ERROR: old_warp_step1 not found")

with open(cpp_path, 'w', encoding='utf-8') as f:
    f.write(code)

print("Saved updated 0100F2C0115B6000.cpp successfully!")
