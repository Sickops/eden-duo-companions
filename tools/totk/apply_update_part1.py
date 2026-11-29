import os
import sys

cpp_path = r'D:\Projet IA\Gemini\Mod dual screen zelda totk\eden-duo-companions\native\modules\0100F2C0115B6000.cpp'
with open(cpp_path, 'r', encoding='utf-8') as f:
    content = f.read()

# 1. Add #include "totk_combat_data.h"
if '#include "totk_combat_data.h"' not in content:
    content = content.replace(
        '#include "totk_data.h"',
        '#include "totk_data.h"\n#include "totk_combat_data.h"'
    )
    print("Added include totk_combat_data.h")

# 2. Replace WriteIntArrayElement stub with real implementation
write_int_old = """inline bool WriteIntArrayElement(const EdenDsmodHostApi& /*h*/, u64 /*ds*/, u32 /*hash1*/, u32 /*hash2*/, size_t /*element_idx*/, s32 /*val*/) {
    // Disabled to protect user save data integrity
    return false;
}"""

write_int_new = """inline bool WriteIntArrayElement(const EdenDsmodHostApi& h, u64 ds, u32 hash1, u32 hash2, size_t element_idx, s32 val, int schema_idx = -1) {
    if (!h.write_memory || ds < 0x100000) return false;
    for (u64 slot : {0x488ULL, 0x480ULL, 0x128ULL, 0x120ULL, 0x118ULL, 0x420ULL, 0x2a0ULL}) {
        u32 count = 0, cap = 0;
        u64 arr = 0, buckets = 0;
        bool valid = false;
        if (ReadGuest(h, ds + slot + 0x08, count) &&
            ReadGuest(h, ds + slot + 0x10, arr) &&
            ReadGuest(h, ds + slot + 0x18, buckets) &&
            ReadGuest(h, ds + slot + 0x24, cap) &&
            count > 0 && count <= 65536 && arr >= 0x100000) {
            valid = true;
        } else if (ReadGuest(h, ds + slot + 0x10, count) &&
                   ReadGuest(h, ds + slot + 0x18, arr) &&
                   ReadGuest(h, ds + slot + 0x20, buckets) &&
                   ReadGuest(h, ds + slot + 0x2c, cap) &&
                   count > 0 && count <= 65536 && arr >= 0x100000) {
            valid = true;
        }
        if (!valid) continue;

        auto write_elem = [&](u64 entry_addr) -> bool {
            for (u64 ptr_off : {0x28ULL, 0x20ULL, 0x18ULL, 0x78ULL}) {
                u64 data_ptr = 0;
                if (!ReadGuest(h, entry_addr + ptr_off, data_ptr) || data_ptr < 0x100000) {
                    continue;
                }
                u32 len = 0;
                if (!ReadGuest(h, entry_addr + ptr_off - 8, len) || len == 0 || len > 1000) {
                    len = 100;
                }
                if (element_idx < len) {
                    return WriteGuest(h, data_ptr + static_cast<u64>(element_idx) * sizeof(s32), val);
                }
            }
            return false;
        };

        // 1. Direct Schema Index via Bucket Lookup
        if (schema_idx >= 0 && buckets >= 0x100000 && cap > 0) {
            const u32 start_probe = static_cast<u32>(schema_idx) % cap;
            for (u32 step = 0; step < cap && step < 512; ++step) {
                const u32 cur_bidx = (start_probe + step) % cap;
                u32 b_schema = 0, b_entry_idx = 0;
                if (!ReadGuest(h, buckets + static_cast<u64>(cur_bidx) * 8, b_schema) ||
                    !ReadGuest(h, buckets + static_cast<u64>(cur_bidx) * 8 + 4, b_entry_idx)) {
                    break;
                }
                if (b_schema == static_cast<u32>(schema_idx)) {
                    if (b_entry_idx < count) {
                        for (u64 stride : {0x40ULL, 0x48ULL, 0x38ULL, 0x30ULL, 0x50ULL}) {
                            const u64 entry_addr = arr + static_cast<u64>(b_entry_idx) * stride;
                            if (write_elem(entry_addr)) return true;
                        }
                    }
                    break;
                }
                if (b_schema == 0) break;
            }
        }

        // 2. Direct Index fallback
        if (schema_idx >= 0 && static_cast<u32>(schema_idx) < count) {
            for (u64 stride : {0x40ULL, 0x48ULL, 0x38ULL, 0x30ULL, 0x50ULL}) {
                const u64 entry_addr = arr + static_cast<u64>(schema_idx) * stride;
                if (write_elem(entry_addr)) return true;
            }
        }

        // 3. Hash Lookup via Buckets
        u32 idx = 0, bcount = 0;
        u64 barr = 0;
        if (hash1 != 0 && LookupSlotDual(h, ds, slot, hash1, hash2, idx, barr, bcount)) {
            for (u64 stride : {0x40ULL, 0x48ULL, 0x38ULL, 0x30ULL, 0x50ULL}) {
                const u64 entry_addr = barr + static_cast<u64>(idx) * stride;
                if (write_elem(entry_addr)) return true;
            }
        }
    }
    return false;
}"""

if write_int_old in content:
    content = content.replace(write_int_old, write_int_new)
    print("Replaced WriteIntArrayElement")
else:
    print("WriteIntArrayElement anchor not found!")

# 3. Replace WriteString64 stub with real implementation
write_str_old = """inline bool WriteString64(const EdenDsmodHostApi& /*h*/, u64 /*ds*/, u32 /*hash1*/, u32 /*hash2*/, const std::string& /*str*/) {
    // Disabled to protect user save data integrity
    return false;
}"""

write_str_new = """inline bool WriteString64(const EdenDsmodHostApi& h, u64 ds, u32 hash1, u32 hash2, const std::string& str) {
    if (!h.write_memory || ds < 0x100000 || str.empty() || str.size() > 63) return false;
    for (u64 slot : {0x608ULL, 0x600ULL, 0x5a8ULL, 0x540ULL, 0x660ULL, 0x780ULL}) {
        u32 idx = 0, count = 0;
        u64 arr = 0;
        if (LookupSlotDual(h, ds, slot, hash1, hash2, idx, arr, count)) {
            for (u64 stride : {0x90ULL, 0x80ULL, 0x70ULL, 0x108ULL, 0x60ULL, 0x50ULL}) {
                const u64 entry_addr = arr + static_cast<u64>(idx) * stride;

                // 1. Check heap string pointers
                for (u64 ptr_off : {0x68ULL, 0x78ULL, 0x18ULL, 0x28ULL, 0x0ULL}) {
                    u64 raw_ptr = 0;
                    if (ReadGuest(h, entry_addr + ptr_off, raw_ptr) && raw_ptr >= 0x100000 && (raw_ptr & 0xff00000000000000ULL) == 0) {
                        std::array<char, 64> sbuf{};
                        if (ReadGuestBytes(h, raw_ptr, sbuf.data(), sizeof(sbuf) - 1)) {
                            if (std::isalnum(static_cast<unsigned char>(sbuf[0]))) {
                                char wbuf[64]{};
                                std::strncpy(wbuf, str.c_str(), sizeof(wbuf) - 1);
                                return WriteGuestBytes(h, raw_ptr, wbuf, sizeof(wbuf));
                            }
                        }
                    }
                }

                // 2. Check inline string buffer
                std::array<uint8_t, 0x90> buf{};
                if (ReadGuestBytes(h, entry_addr, buf.data(), buf.size())) {
                    for (size_t off = 0x18; off + 0x50 <= 0x90; off += 8) {
                        u64 ptr = 0;
                        s32 cap = 0;
                        std::memcpy(&ptr, buf.data() + off, 8);
                        std::memcpy(&cap, buf.data() + off + 8, 4);
                        if (cap == 64 && ptr == entry_addr + off + 0x10) {
                            char wbuf[64]{};
                            std::strncpy(wbuf, str.c_str(), sizeof(wbuf) - 1);
                            return WriteGuestBytes(h, entry_addr + off + 0x10, wbuf, sizeof(wbuf));
                        }
                    }
                    const char* s = reinterpret_cast<const char*>(buf.data() + 0x18);
                    if (std::isalnum(static_cast<unsigned char>(s[0]))) {
                        char wbuf[64]{};
                        std::strncpy(wbuf, str.c_str(), sizeof(wbuf) - 1);
                        return WriteGuestBytes(h, entry_addr + 0x18, wbuf, sizeof(wbuf));
                    }
                }
            }
        }
    }
    return false;
}"""

if write_str_old in content:
    content = content.replace(write_str_old, write_str_new)
    print("Replaced WriteString64")
else:
    print("WriteString64 anchor not found!")

# 4. Update PouchEntry
pouch_old = """struct PouchEntry {
    std::string actor;
    std::string name_fr;
    std::string desc_fr;
    std::string icon;
    std::string fuse_name;
    s32 value{0};
    s32 recover{0};
    s32 price{0};
    bool equipped{false};
};"""

pouch_new = """struct PouchEntry {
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

if pouch_old in content:
    content = content.replace(pouch_old, pouch_new)
    print("Updated PouchEntry")
else:
    print("PouchEntry anchor not found!")

# 5. Update TotkState equipped fields
state_old = """    // Equipped Gear
    std::string eq_weapon_name{"\xc3\x89p\xc3\xa9e de l\xc3\xa9gende"};
    std::string eq_weapon_icon{"module:totk:icon/Weapon_Sword_070"};
    s64 eq_weapon_life{40};
    std::string eq_bow_name{"Arc de l'aigle"};
    std::string eq_bow_icon{"module:totk:icon/Weapon_Bow_038"};
    s64 eq_bow_life{60};
    std::string eq_shield_name{"Bouclier d'Hylia"};
    std::string eq_shield_icon{"module:totk:icon/Weapon_Shield_030"};
    s64 eq_shield_life{800};"""

# Check alternative state representation (if raw characters or escaped)
idx_state = content.find('std::string eq_weapon_name')
if idx_state != -1:
    line_start = content.rfind('\n', 0, idx_state)
    shield_end = content.find('s64 eq_shield_life{800};', idx_state)
    if shield_end != -1:
        shield_line_end = content.find('\n', shield_end)
        old_block = content[line_start:shield_line_end]
        new_block = """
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
        content = content[:line_start] + new_block + content[shield_line_end:]
        print("Updated TotkState block")

# 6. Update PopulatePouchCategory
idx_pop = content.find('if (i < fuses.size() && !fuses[i].empty()) {')
if idx_pop != -1:
    idx_end = content.find('entries.push_back(std::move(e));', idx_pop)
    if idx_end != -1:
        idx_end_line = content.find('\n', idx_end)
        old_pop_block = content[idx_pop:idx_end_line]
        new_pop_block = """if (i < fuses.size() && !fuses[i].empty()) {
                e.fuse_actor = fuses[i];
                const auto* finfo = FindItemInfo(fuses[i].c_str());
                e.fuse_name = (finfo && finfo->name_fr[0]) ? finfo->name_fr : fuses[i];
                e.fuse_power = totk_combat::GetAttachmentDamage(fuses[i].c_str());
            }
            e.base_power = totk_combat::GetEquipBasePerformance(actor.c_str());
            e.total_power = e.base_power + e.fuse_power;
            e.recover = info ? info->recover : 0;
            e.price = info ? info->price : 0;
            e.equipped = (!equipped_actor.empty() && actor == equipped_actor);
            entries.push_back(std::move(e));"""
        content = content[:idx_pop] + new_pop_block + content[idx_end_line:]
        print("Updated PopulatePouchCategory block")

# 7. Add EquipPouchItem method right above ReadLiveGameMemory
equip_method = """    void EquipPouchItem(const EdenDsmodHostApi& h, int tab, size_t item_idx) {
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
    }

"""

if "void EquipPouchItem" not in content:
    content = content.replace("    void ReadLiveGameMemory(const EdenDsmodHostApi& h) {", equip_method + "    void ReadLiveGameMemory(const EdenDsmodHostApi& h) {")
    print("Added EquipPouchItem method")

with open(cpp_path, 'w', encoding='utf-8') as f:
    f.write(content)
print("Part 1 complete!")
