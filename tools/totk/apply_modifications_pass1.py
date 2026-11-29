import sys

with open('eden-duo-companions/native/modules/0100F2C0115B6000.cpp', 'r', encoding='utf-8') as f:
    code = f.read()

# 1. PouchEntry: add slot_idx
old_pe = '''struct PouchEntry {
    std::string actor;'''
new_pe = '''struct PouchEntry {
    s32 slot_idx{0};
    std::string actor;'''
if old_pe in code:
    code = code.replace(old_pe, new_pe, 1)
    print("1. PouchEntry slot_idx added")
else:
    print("1. PouchEntry already has slot_idx or not found")

# 2. TotkState: triggers and warp state machine
old_st = '''    s32 pulse_menu_trigger{0};
    s32 pulse_dright_trigger{0};'''
new_st = '''    s32 pulse_menu_timer{0};
    s32 warp_seq_step{0};
    s32 warp_seq_tick{0};'''
if old_st in code:
    code = code.replace(old_st, new_st, 1)
    print("2. TotkState triggers replaced")
else:
    print("2. TotkState triggers already replaced or not found")

# 3. Add IsValidFuseActor before PopulatePouchCategory
old_pfc = '''    void PopulatePouchCategory(const EdenDsmodHostApi& h, u64 ds, int cat,'''
new_pfc = '''    static inline bool IsValidFuseActor(const std::string& s) {
        if (s.empty()) return false;
        if (s == "None" || s == "Default" || s == "Invalid") return false;
        if (s.rfind("Item_", 0) == 0 || s.rfind("SpObj_", 0) == 0 || s.rfind("Weapon_", 0) == 0 ||
            s.rfind("Enemy_", 0) == 0 || s.rfind("Obj_", 0) == 0 || s.rfind("Animal_", 0) == 0) {
            return true;
        }
        return false;
    }

    void PopulatePouchCategory(const EdenDsmodHostApi& h, u64 ds, int cat,'''
if old_pfc in code and "IsValidFuseActor" not in code:
    code = code.replace(old_pfc, new_pfc, 1)
    print("3. IsValidFuseActor helper added")
else:
    print("3. IsValidFuseActor already exists or not found")

# 4. In PopulatePouchCategory: store slot_idx and validate fuse
old_loop_start = '''        for (size_t i = 0; i < names.size(); ++i) {
            const std::string& actor = names[i];
            if (actor.empty()) {
                continue;
            }
            const auto* info = FindItemInfo(actor.c_str());
            PouchEntry e;
            e.actor = actor;'''
new_loop_start = '''        for (size_t i = 0; i < names.size(); ++i) {
            const std::string& actor = names[i];
            if (actor.empty()) {
                continue;
            }
            const auto* info = FindItemInfo(actor.c_str());
            PouchEntry e;
            e.slot_idx = static_cast<s32>(i);
            e.actor = actor;'''
if old_loop_start in code:
    code = code.replace(old_loop_start, new_loop_start, 1)
    print("4. slot_idx saved in PopulatePouchCategory")
else:
    print("4. slot_idx already saved or not found")

old_fuse_assign = '''            if (i < fuses.size() && !fuses[i].empty()) {
                e.fuse_actor = fuses[i];
                const auto* finfo = FindItemInfo(fuses[i].c_str());
                e.fuse_name = GetFriendlyActorNameFr(fuses[i], finfo);
                e.fuse_power = totk_combat::GetAttachmentDamage(fuses[i].c_str());
            }'''
new_fuse_assign = '''            if (i < fuses.size() && !fuses[i].empty() && IsValidFuseActor(fuses[i])) {
                e.fuse_actor = fuses[i];
                const auto* finfo = FindItemInfo(fuses[i].c_str());
                e.fuse_name = GetFriendlyActorNameFr(fuses[i], finfo);
                e.fuse_power = totk_combat::GetAttachmentDamage(fuses[i].c_str());
            } else {
                e.fuse_actor.clear();
                e.fuse_name.clear();
                e.fuse_power = 0;
            }'''
if old_fuse_assign in code:
    code = code.replace(old_fuse_assign, new_fuse_assign, 1)
    print("5. fuse validation added in PopulatePouchCategory")
else:
    print("5. fuse validation already added or not found")

# 5. PopulatePouchCategory calls: do NOT pass fallback schemas for fuses
old_wpn_pop = '''            PopulatePouchCategory(h, ds, 0,
                                  totk_mem::kHashPouchWeaponName,   totk_mem::kHashPouchWeaponNameAlt, 22, "Weapon_",
                                  totk_mem::kHashPouchWeaponLife,   totk_mem::kHashPouchWeaponLifeAlt, 78,
                                  totk_mem::kHashPouchWeaponFuse,   totk_mem::kHashPouchWeaponFuseAlt, 21,
                                  "");'''
new_wpn_pop = '''            PopulatePouchCategory(h, ds, 0,
                                  totk_mem::kHashPouchWeaponName,   totk_mem::kHashPouchWeaponNameAlt, 22, "Weapon_",
                                  totk_mem::kHashPouchWeaponLife,   totk_mem::kHashPouchWeaponLifeAlt, 78,
                                  totk_mem::kHashPouchWeaponFuse,   totk_mem::kHashPouchWeaponFuseAlt, -1,
                                  "");'''
if old_wpn_pop in code:
    code = code.replace(old_wpn_pop, new_wpn_pop, 1)
    print("6. Weapon fuse schema fallback removed (-1)")
else:
    print("6. Weapon fuse schema already -1 or not found")

old_shd_pop = '''            PopulatePouchCategory(h, ds, 2,
                                  totk_mem::kHashPouchShieldName,   totk_mem::kHashPouchShieldNameAlt, 18, "Weapon_Shield",
                                  totk_mem::kHashPouchShieldLife,   totk_mem::kHashPouchShieldLifeAlt, 67,
                                  totk_mem::kHashPouchShieldFuse,   0, 17,
                                  "");'''
new_shd_pop = '''            PopulatePouchCategory(h, ds, 2,
                                  totk_mem::kHashPouchShieldName,   totk_mem::kHashPouchShieldNameAlt, 18, "Weapon_Shield",
                                  totk_mem::kHashPouchShieldLife,   totk_mem::kHashPouchShieldLifeAlt, 67,
                                  totk_mem::kHashPouchShieldFuse,   0, -1,
                                  "");'''
if old_shd_pop in code:
    code = code.replace(old_shd_pop, new_shd_pop, 1)
    print("7. Shield fuse schema fallback removed (-1)")
else:
    print("7. Shield fuse schema already -1 or not found")

with open('eden-duo-companions/native/modules/0100F2C0115B6000.cpp', 'w', encoding='utf-8') as f:
    f.write(code)

print("Pass 1 finished successfully!")
