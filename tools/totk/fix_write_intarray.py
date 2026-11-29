cpp_path = r'eden-duo-companions/native/modules/0100F2C0115B6000.cpp'
with open(cpp_path, 'r', encoding='utf-8') as f:
    text = f.read()

# Replace WriteIntArrayElement
old_write_fn = '''inline bool WriteIntArrayElement(const EdenDsmodHostApi& h, u64 ds, u32 hash1, u32 hash2, size_t element_idx, s32 val, int schema_idx = -1) {
    if (!h.write_memory || ds < 0x100000) return false;
    for (u64 slot : {0x128ULL, 0x120ULL, 0x488ULL, 0x480ULL, 0x118ULL, 0x420ULL, 0x2a0ULL}) {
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
                    len = 256;
                }
                if (element_idx < len) {
                    return WriteGuest(h, data_ptr + static_cast<u64>(element_idx) * sizeof(s32), val);
                }
            }
            return false;
        };

        // 1. Primary Hash Lookup via Buckets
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
}'''

new_write_fn = '''inline bool WriteIntArrayElement(const EdenDsmodHostApi& h, u64 ds, u32 hash1, u32 hash2, size_t element_idx, s32 val, int schema_idx = -1) {
    if (!h.write_memory || ds < 0x100000) return false;
    for (u64 slot : {0x128ULL, 0x120ULL, 0x488ULL, 0x480ULL, 0x118ULL, 0x420ULL, 0x2a0ULL}) {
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
                    len = 256;
                }
                if (element_idx < len) {
                    bool ok = WriteGuest(h, data_ptr + static_cast<u64>(element_idx) * sizeof(s32), val);
                    if (ok && h.log) {
                        char log_w[160];
                        std::snprintf(log_w, sizeof(log_w), "[TOTK_WRITE_OK] slot=0x%llx entry=0x%llx ptr=0x%llx idx=%zu val=%d",
                                      static_cast<unsigned long long>(slot),
                                      static_cast<unsigned long long>(entry_addr),
                                      static_cast<unsigned long long>(data_ptr),
                                      element_idx, val);
                        h.log(h.userdata, EDEN_DSMOD_LOG_INFO, log_w);
                    }
                    return ok;
                }
            }
            return false;
        };

        // 1. Primary Hash Lookup via Buckets
        u32 idx = 0, bcount = 0;
        u64 barr = 0;
        if (hash1 != 0 && LookupSlotDual(h, ds, slot, hash1, hash2, idx, barr, bcount)) {
            for (u64 stride : {0x40ULL, 0x48ULL, 0x38ULL, 0x30ULL, 0x50ULL}) {
                const u64 entry_addr = barr + static_cast<u64>(idx) * stride;
                if (write_elem(entry_addr)) return true;
            }
        }

        // Only use schema_idx fallback on the IntArray table (0x128 / 0x120)
        if (slot != 0x128ULL && slot != 0x120ULL) continue;

        // 2. Direct Schema Index via Bucket Lookup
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

        // 3. Direct Index fallback
        if (schema_idx >= 0 && static_cast<u32>(schema_idx) < count) {
            for (u64 stride : {0x40ULL, 0x48ULL, 0x38ULL, 0x30ULL, 0x50ULL}) {
                const u64 entry_addr = arr + static_cast<u64>(schema_idx) * stride;
                if (write_elem(entry_addr)) return true;
            }
        }
    }
    return false;
}'''

assert old_write_fn in text
text = text.replace(old_write_fn, new_write_fn)

# Add logging into EquipPouchItem
old_equip_part = '''            if (ds >= 0x100000 && h.write_memory) {
                totk_mem::WriteIntArrayElement(h, ds, 0xb80e3dbbU, 0, 0, s32_idx, 80);
            }'''

new_equip_part = '''            if (ds >= 0x100000 && h.write_memory) {
                bool ok = totk_mem::WriteIntArrayElement(h, ds, 0xb80e3dbbU, 0, 0, s32_idx, 80);
                if (h.log) {
                    char lbuf[128];
                    std::snprintf(lbuf, sizeof(lbuf), "[TOTK_EQUIP_WPN] idx=%d actor=%s -> ok=%d", s32_idx, it.actor.c_str(), ok ? 1 : 0);
                    h.log(h.userdata, EDEN_DSMOD_LOG_INFO, lbuf);
                }
            }'''

assert old_equip_part in text
text = text.replace(old_equip_part, new_equip_part)

old_armor_part = '''            if (ds >= 0x100000 && h.write_memory) {
                static constexpr u32 kArmorIdxHashes[3] = {0x94ce9bbfU, 0xc88d0a1eU, 0x632017b5U};
                static constexpr int kArmorSchemas[3] = {43, 44, 45};
                totk_mem::WriteIntArrayElement(h, ds, kArmorIdxHashes[part], 0, 0, s32_idx, kArmorSchemas[part]);
            }'''

new_armor_part = '''            if (ds >= 0x100000 && h.write_memory) {
                static constexpr u32 kArmorIdxHashes[3] = {0x94ce9bbfU, 0xc88d0a1eU, 0x632017b5U};
                static constexpr int kArmorSchemas[3] = {43, 44, 45};
                bool ok = totk_mem::WriteIntArrayElement(h, ds, kArmorIdxHashes[part], 0, 0, s32_idx, kArmorSchemas[part]);
                if (h.log) {
                    char lbuf[128];
                    std::snprintf(lbuf, sizeof(lbuf), "[TOTK_EQUIP_ARMOR] part=%d idx=%d actor=%s schema=%d -> ok=%d", part, s32_idx, it.actor.c_str(), kArmorSchemas[part], ok ? 1 : 0);
                    h.log(h.userdata, EDEN_DSMOD_LOG_INFO, lbuf);
                }
            }'''

assert old_armor_part in text
text = text.replace(old_armor_part, new_armor_part)

with open(cpp_path, 'w', encoding='utf-8') as f:
    f.write(text)

print("Updated WriteIntArrayElement and EquipPouchItem logging successfully!")
