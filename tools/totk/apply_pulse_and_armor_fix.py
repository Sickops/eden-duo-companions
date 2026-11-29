import sys

with open('eden-duo-companions/native/modules/0100F2C0115B6000.cpp', 'r', encoding='utf-8') as f:
    code = f.read()

# 1. State triggers
old_decl = '    std::string eq_armor_actor[3];\n'
new_decl = '    std::string eq_armor_actor[3];\n    s32 pulse_menu_trigger{0};\n    s32 pulse_dright_trigger{0};\n'
if old_decl in code:
    code = code.replace(old_decl, new_decl, 1)
    print("Step 1: Added state triggers")
else:
    print("Step 1: ALREADY DONE or not found")

# 2. EquipPouchItem tab == 0
old_wpn_write = 'totk_mem::WriteIntArrayElement(h, ds, 0xb80e3dbbU, 0, 0, s32_idx, 80);'
new_wpn_write = 'totk_mem::WriteIntArrayElement(h, ds, 0xb80e3dbbU, 0, 0, s32_idx, 80);\n                state_.pulse_menu_trigger = 1;'
if old_wpn_write in code and 'state_.pulse_menu_trigger = 1;' not in code.split(old_wpn_write)[1][:100]:
    code = code.replace(old_wpn_write, new_wpn_write, 1)
    print("Step 2: Weapon equip pulse added")

# 3. EquipPouchItem tab == 1
old_bow_write = 'totk_mem::WriteIntArrayElement(h, ds, 0x2cf18d2bU, 0, 0, s32_idx, 51);'
new_bow_write = 'totk_mem::WriteIntArrayElement(h, ds, 0x2cf18d2bU, 0, 0, s32_idx, 51);\n                state_.pulse_menu_trigger = 1;'
if old_bow_write in code and 'state_.pulse_menu_trigger = 1;' not in code.split(old_bow_write)[1][:100]:
    code = code.replace(old_bow_write, new_bow_write, 1)
    print("Step 3: Bow equip pulse added")

# 4. EquipPouchItem tab == 2
old_shd_write = 'totk_mem::WriteIntArrayElement(h, ds, 0x350ad90eU, 0, 0, s32_idx, 68);'
new_shd_write = 'totk_mem::WriteIntArrayElement(h, ds, 0x350ad90eU, 0, 0, s32_idx, 68);\n                state_.pulse_menu_trigger = 1;'
if old_shd_write in code and 'state_.pulse_menu_trigger = 1;' not in code.split(old_shd_write)[1][:100]:
    code = code.replace(old_shd_write, new_shd_write, 1)
    print("Step 4: Shield equip pulse added")

# 5. EquipPouchItem tab == 3 (armor hash order and trigger)
old_arm_block = '''            if (ds >= 0x100000 && h.write_memory) {
                static constexpr u32 kArmorIdxHashes[3] = {0x94ce9bbfU, 0xc88d0a1eU, 0x632017b5U};
                static constexpr int kArmorSchemas[3] = {43, 44, 45};
                bool ok = totk_mem::WriteIntArrayElement(h, ds, kArmorIdxHashes[part], 0, 0, s32_idx, kArmorSchemas[part]);'''

new_arm_block = '''            if (ds >= 0x100000 && h.write_memory) {
                // Head=44 (0xc88d0a1e), Upper=45 (0x632017b5), Lower=43 (0x94ce9bbf)
                static constexpr u32 kArmorIdxHashes[3] = {0xc88d0a1eU, 0x632017b5U, 0x94ce9bbfU};
                static constexpr int kArmorSchemas[3] = {44, 45, 43};
                bool ok = totk_mem::WriteIntArrayElement(h, ds, kArmorIdxHashes[part], 0, 0, s32_idx, kArmorSchemas[part]);
                state_.pulse_menu_trigger = 1;'''
if old_arm_block in code:
    code = code.replace(old_arm_block, new_arm_block, 1)
    print("Step 5: Armor hash order updated and pulse added in EquipPouchItem")

# 6. ReadLiveGameMemory armor reader hashes and schemas
old_read_arm = '''        // Active Armor (Head=43, Upper=44, Lower=45)
        static constexpr u32 kArmorIdxHashes[3] = {0x94ce9bbfU, 0xc88d0a1eU, 0x632017b5U};
        static constexpr int kArmorSchemas[3] = {43, 44, 45};'''

new_read_arm = '''        // Active Armor: Head=44 (0xc88d0a1e), Upper=45 (0x632017b5), Lower=43 (0x94ce9bbf)
        static constexpr u32 kArmorIdxHashes[3] = {0xc88d0a1eU, 0x632017b5U, 0x94ce9bbfU};
        static constexpr int kArmorSchemas[3] = {44, 45, 43};'''
if old_read_arm in code:
    code = code.replace(old_read_arm, new_read_arm, 1)
    print("Step 6: Armor hash order updated in ReadLiveGameMemory")

# 7. PublishAll - publish pulse flags
publish_target = 'h.publish_i64(h.userdata, "totk.live_connected", state_.live_connected ? 1 : 0);'
pulse_pub = '''// Controller Pulse Simulation for Equipment & Refresh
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
        }

        '''
if publish_target in code and '"totk.pulse_menu"' not in code:
    code = code.replace(publish_target, pulse_pub + publish_target, 1)
    print("Step 7: Added pulse publishing in PublishAll")

with open('eden-duo-companions/native/modules/0100F2C0115B6000.cpp', 'w', encoding='utf-8') as f:
    f.write(code)

print("ALL STEPS COMPLETED!")
