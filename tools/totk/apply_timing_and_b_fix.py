import re

cpp_path = 'eden-duo-companions/native/modules/0100F2C0115B6000.cpp'
with open(cpp_path, 'r', encoding='utf-8') as f:
    code = f.read()

# Replace the entire pulse block in PublishAll
old_pulse_pattern = re.compile(
    r'        // Controller Pulse Simulation for Equipment & Fast Travel Warp.*?'
    r'h\.publish_i64\(h\.userdata, "totk\.pulse_a", pulse_a\);',
    re.DOTALL
)

new_pulse_block = """        // Controller Pulse Simulation for Equipment & Fast Travel Warp
        s64 pulse_gate = 0;
        s64 pulse_menu = 0;
        s64 pulse_minus = 0;
        s64 pulse_a = 0;
        s64 pulse_b = 0;

        if (state_.equip_seq_step > 0) {
            state_.equip_seq_tick++;
            if (state_.equip_seq_step == 1) {
                // Step 1: Open Pause Menu (Plus) - hold for 4 frames
                if (state_.equip_seq_tick <= 4) {
                    pulse_gate = 1;
                    pulse_menu = 1;
                    if (state_.equip_seq_tick == 1) {
                        TOTK_LOG("[TOTK_SEQ] Step 1: Plus Menu Open pulse");
                    }
                } else if (state_.equip_seq_tick >= 55) {
                    // Menu is fully open, animation finished, pouch reloaded -> close it
                    state_.equip_seq_step = 2;
                    state_.equip_seq_tick = 0;
                }
            } else if (state_.equip_seq_step == 2) {
                // Step 2: Close Pause Menu (Both Plus and B for guaranteed exit) - hold for 4 frames
                if (state_.equip_seq_tick <= 4) {
                    pulse_gate = 1;
                    pulse_menu = 1;
                    pulse_b = 1;
                    if (state_.equip_seq_tick == 1) {
                        TOTK_LOG("[TOTK_SEQ] Step 2: Plus & B Menu Close pulse");
                    }
                } else if (state_.equip_seq_tick >= 30) {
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

            // Continuous position pin to shrine coordinates during map opening
            const u64 ds = totk_mem::FindDataStore(h, state_.cached_mgr_addr);
            if (state_.warp_seq_step == 1 && ds >= 0x100000 && h.write_memory) {
                totk_mem::ApplyPlayerTeleportInRam(h, ds, state_.cached_mgr_addr, state_.teleport_target_xyz, state_.teleport_target_xyz);
            }

            if (state_.warp_seq_step == 1) {
                // Step 1: Open Purah Pad Map (Minus) - hold for 4 frames
                if (state_.warp_seq_tick <= 4) {
                    pulse_gate = 1;
                    pulse_minus = 1;
                    if (state_.warp_seq_tick == 1) {
                        TOTK_LOG("[TOTK_WARP] Step 1: Open Map (Minus), target=(%.1f, %.1f), map_obj=0x%llx",
                                 state_.teleport_target_xyz[0], state_.teleport_target_xyz[2], (unsigned long long)map_obj);
                    }
                } else if (state_.warp_seq_tick >= 120) {
                    // Map is fully open and centered on the shrine, advance to Step 2
                    state_.warp_seq_step = 2;
                    state_.warp_seq_tick = 0;
                }
            } else if (state_.warp_seq_step == 2) {
                // Step 2: Select Shrine / Tower under cursor (A) - hold for 4 frames
                if (state_.warp_seq_tick <= 4) {
                    pulse_gate = 1;
                    pulse_a = 1;
                    if (state_.warp_seq_tick == 1) {
                        TOTK_LOG("[TOTK_WARP] Step 2: Select Shrine under cursor (A)");
                    }
                } else if (state_.warp_seq_tick >= 45) {
                    // Prompt "Voyager vers ce point ?" is open, advance to Step 3
                    state_.warp_seq_step = 3;
                    state_.warp_seq_tick = 0;
                }
            } else if (state_.warp_seq_step == 3) {
                // Step 3: Choose "Voyager" (A) - hold for 4 frames
                if (state_.warp_seq_tick <= 4) {
                    pulse_gate = 1;
                    pulse_a = 1;
                    if (state_.warp_seq_tick == 1) {
                        TOTK_LOG("[TOTK_WARP] Step 3: Choose Voyager (A)");
                    }
                } else if (state_.warp_seq_tick >= 35) {
                    state_.warp_seq_step = 4;
                    state_.warp_seq_tick = 0;
                }
            } else if (state_.warp_seq_step == 4) {
                // Step 4: Confirm (A) if second prompt exists - hold for 4 frames
                if (state_.warp_seq_tick <= 4) {
                    pulse_gate = 1;
                    pulse_a = 1;
                    if (state_.warp_seq_tick == 1) {
                        TOTK_LOG("[TOTK_WARP] Step 4: Confirm Oui (A)");
                    }
                } else if (state_.warp_seq_tick >= 25) {
                    state_.warp_seq_step = 0;
                    state_.warp_seq_tick = 0;
                    TOTK_LOG("[TOTK_WARP] Warp sequence finished!");
                }
            }
        }

        h.publish_i64(h.userdata, "totk.pulse_gate", pulse_gate);
        h.publish_i64(h.userdata, "totk.pulse_menu", pulse_menu);
        h.publish_i64(h.userdata, "totk.pulse_minus", pulse_minus);
        h.publish_i64(h.userdata, "totk.pulse_a", pulse_a);
        h.publish_i64(h.userdata, "totk.pulse_b", pulse_b);"""

m = old_pulse_pattern.search(code)
if m:
    code = code[:m.start()] + new_pulse_block + code[m.end():]
    print("Replaced pulse simulation block successfully!")
else:
    print("ERROR: old_pulse_pattern not matched")

with open(cpp_path, 'w', encoding='utf-8') as f:
    f.write(code)

print("Saved updated 0100F2C0115B6000.cpp")
