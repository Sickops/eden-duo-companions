import os
import sys

cpp_path = r'D:\Projet IA\Gemini\Mod dual screen zelda totk\eden-duo-companions\native\modules\0100F2C0115B6000.cpp'
with open(cpp_path, 'r', encoding='utf-8') as f:
    content = f.read()

# 1. Update ReadLiveGameMemory section for equipped gear and arrays
gear_read_target = '// 5. Equipped Gear'
idx_gear = content.find(gear_read_target)
idx_gear_end = content.find('// 6. Arrows count', idx_gear)
if idx_gear != -1 and idx_gear_end != -1:
    new_gear_block = """// 5. Equipped Gear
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

        """
    content = content[:idx_gear] + new_gear_block + content[idx_gear_end:]
    print("Updated ReadLiveGameMemory Gear block")

# 2. Update Real-time Equipped Gear Resolution from EquipIndex IntArrays
idx_res = content.find('// Real-time Equipped Gear Resolution from EquipIndex IntArrays')
idx_res_end = content.find('for (const auto& m : state_.pouch[4]) {', idx_res)
if idx_res != -1 and idx_res_end != -1:
    new_res_block = """// Real-time Equipped Gear Resolution from EquipIndex IntArrays
        std::vector<s32> eq_wpn_arr, eq_bow_arr, eq_shd_arr;
        if (totk_mem::ReadIntArray(h, ds, 0xb80e3dbb, 0, eq_wpn_arr, 4, 80) && !eq_wpn_arr.empty()) {
            s32 wi = eq_wpn_arr[0];
            if (wi >= 0 && wi < static_cast<s32>(state_.pouch[0].size())) {
                for (size_t k = 0; k < state_.pouch[0].size(); ++k) state_.pouch[0][k].equipped = (static_cast<s32>(k) == wi);
                const auto& it = state_.pouch[0][wi];
                state_.eq_weapon_actor = it.actor;
                state_.eq_weapon_name = it.name_fr;
                state_.eq_weapon_icon = it.icon;
                state_.eq_weapon_life = it.value;
                state_.eq_weapon_fuse_actor = it.fuse_actor;
            }
        }
        if (totk_mem::ReadIntArray(h, ds, 0x2cf18d2b, 0, eq_bow_arr, 4, 51) && !eq_bow_arr.empty()) {
            s32 bi = eq_bow_arr[0];
            if (bi >= 0 && bi < static_cast<s32>(state_.pouch[1].size())) {
                for (size_t k = 0; k < state_.pouch[1].size(); ++k) state_.pouch[1][k].equipped = (static_cast<s32>(k) == bi);
                const auto& it = state_.pouch[1][bi];
                state_.eq_bow_actor = it.actor;
                state_.eq_bow_name = it.name_fr;
                state_.eq_bow_icon = it.icon;
                state_.eq_bow_life = it.value;
            }
        }
        if (totk_mem::ReadIntArray(h, ds, 0x350ad90e, 0, eq_shd_arr, 4, 68) && !eq_shd_arr.empty()) {
            s32 si = eq_shd_arr[0];
            if (si >= 0 && si < static_cast<s32>(state_.pouch[2].size())) {
                for (size_t k = 0; k < state_.pouch[2].size(); ++k) state_.pouch[2][k].equipped = (static_cast<s32>(k) == si);
                const auto& it = state_.pouch[2][si];
                state_.eq_shield_actor = it.actor;
                state_.eq_shield_name = it.name_fr;
                state_.eq_shield_icon = it.icon;
                state_.eq_shield_life = it.value;
                state_.eq_shield_fuse_actor = it.fuse_actor;
            }
        }

        """
    content = content[:idx_res] + new_res_block + content[idx_res_end:]
    print("Updated EquipIndex IntArrays resolution block")

# 3. Update Page 1 Gear Publishing (Weapon, Bow durability + arrows, Shield)
idx_p1 = content.find('h.publish_text(h.userdata, "totk.eq.weapon.name"')
idx_p1_end = content.find('h.publish_i64(h.userdata, "totk.ability"', idx_p1)
if idx_p1 != -1 and idx_p1_end != -1:
    new_p1_block = """// Page 1 Gear: Weapon with Attack power & Fuse bonus
        h.publish_text(h.userdata, "totk.eq.weapon.name", state_.eq_weapon_name.c_str());
        h.publish_text(h.userdata, "totk.eq.weapon.icon", state_.eq_weapon_icon.c_str());
        int wpn_base = totk_combat::GetEquipBasePerformance(state_.eq_weapon_actor.c_str());
        int wpn_fuse = totk_combat::GetAttachmentDamage(state_.eq_weapon_fuse_actor.c_str());
        int wpn_total = wpn_base + wpn_fuse;
        if (wpn_total > 0) {
            if (wpn_fuse > 0) {
                std::snprintf(buf, sizeof(buf), "ATQ %d (+%d)  |  Dur. %lld",
                              wpn_total, wpn_fuse, static_cast<long long>(state_.eq_weapon_life));
            } else {
                std::snprintf(buf, sizeof(buf), "ATQ %d  |  Dur. %lld",
                              wpn_total, static_cast<long long>(state_.eq_weapon_life));
            }
        } else {
            std::snprintf(buf, sizeof(buf), "Dur. %lld", static_cast<long long>(state_.eq_weapon_life));
        }
        h.publish_text(h.userdata, "totk.eq.weapon.stat", buf);

        // Page 1 Gear: Bow with Durability + Arrows
        h.publish_text(h.userdata, "totk.eq.bow.name", state_.eq_bow_name.c_str());
        h.publish_text(h.userdata, "totk.eq.bow.icon", state_.eq_bow_icon.c_str());
        int bow_base = totk_combat::GetEquipBasePerformance(state_.eq_bow_actor.c_str());
        if (state_.eq_bow_life > 0) {
            if (bow_base > 0) {
                std::snprintf(buf, sizeof(buf), "ATQ %d  |  Dur. %lld  |  x%lld Fl\\xc3\\xa8ches",
                              bow_base, static_cast<long long>(state_.eq_bow_life), static_cast<long long>(state_.arrows));
            } else {
                std::snprintf(buf, sizeof(buf), "Dur. %lld  |  x%lld Fl\\xc3\\xa8ches",
                              static_cast<long long>(state_.eq_bow_life), static_cast<long long>(state_.arrows));
            }
        } else {
            std::snprintf(buf, sizeof(buf), "x%lld Fl\\xc3\\xa8ches", static_cast<long long>(state_.arrows));
        }
        h.publish_text(h.userdata, "totk.eq.bow.stat", buf);

        // Page 1 Gear: Shield with Guard & Fuse bonus
        h.publish_text(h.userdata, "totk.eq.shield.name", state_.eq_shield_name.c_str());
        h.publish_text(h.userdata, "totk.eq.shield.icon", state_.eq_shield_icon.c_str());
        int shd_base = totk_combat::GetEquipBasePerformance(state_.eq_shield_actor.c_str());
        int shd_fuse = totk_combat::GetAttachmentDamage(state_.eq_shield_fuse_actor.c_str());
        int shd_total = shd_base + shd_fuse;
        if (shd_total > 0) {
            if (shd_fuse > 0) {
                std::snprintf(buf, sizeof(buf), "Garde %d (+%d)  |  Dur. %lld",
                              shd_total, shd_fuse, static_cast<long long>(state_.eq_shield_life));
            } else {
                std::snprintf(buf, sizeof(buf), "Garde %d  |  Dur. %lld",
                              shd_total, static_cast<long long>(state_.eq_shield_life));
            }
        } else {
            std::snprintf(buf, sizeof(buf), "Dur. %lld", static_cast<long long>(state_.eq_shield_life));
        }
        h.publish_text(h.userdata, "totk.eq.shield.stat", buf);

        """
    content = content[:idx_p1] + new_p1_block + content[idx_p1_end:]
    print("Updated Page 1 Gear Publishing block")

# 4. Update Inventory Publishing block (continuous scroll keys + details)
idx_inv = content.find('const int tab = static_cast<int>(std::clamp<s64>(state_.inv_tab, 0, 6));')
idx_inv_end = content.find('const uint8_t qcat = static_cast<uint8_t>', idx_inv)
if idx_inv != -1 and idx_inv_end != -1:
    new_inv_block = """static const auto s_inv_keys = []() {
            struct InvKeys {
                char vis[32];
                char icon[32];
                char name[32];
                char val[32];
                char eq[32];
                char sel[32];
            };
            std::array<InvKeys, 120> arr{};
            for (size_t i = 0; i < 120; ++i) {
                std::snprintf(arr[i].vis,  sizeof(arr[i].vis),  "totk.inv.item.%zu.vis", i);
                std::snprintf(arr[i].icon, sizeof(arr[i].icon), "totk.inv.item.%zu.icon", i);
                std::snprintf(arr[i].name, sizeof(arr[i].name), "totk.inv.item.%zu.name", i);
                std::snprintf(arr[i].val,  sizeof(arr[i].val),  "totk.inv.item.%zu.val", i);
                std::snprintf(arr[i].eq,   sizeof(arr[i].eq),   "totk.inv.item.%zu.eq", i);
                std::snprintf(arr[i].sel,  sizeof(arr[i].sel),  "totk.inv.item.%zu.sel", i);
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
                        std::snprintf(buf, sizeof(buf), "ATQ %d (+%d)  |  Dur. %d", it.total_power, it.fuse_power, it.value);
                    } else if (it.total_power > 0) {
                        std::snprintf(buf, sizeof(buf), "ATQ %d  |  Dur. %d", it.total_power, it.value);
                    } else {
                        std::snprintf(buf, sizeof(buf), "Durabilit\\xc3\\xa9 : %d", it.value);
                    }
                } else if (tab == 1) {
                    if (it.total_power > 0) {
                        std::snprintf(buf, sizeof(buf), "ATQ %d  |  Dur. %d", it.total_power, it.value);
                    } else {
                        std::snprintf(buf, sizeof(buf), "Durabilit\\xc3\\xa9 : %d", it.value);
                    }
                } else if (tab == 2) {
                    if (it.fuse_power > 0) {
                        std::snprintf(buf, sizeof(buf), "Garde %d (+%d)  |  Dur. %d", it.total_power, it.fuse_power, it.value);
                    } else if (it.total_power > 0) {
                        std::snprintf(buf, sizeof(buf), "Garde %d  |  Dur. %d", it.total_power, it.value);
                    } else {
                        std::snprintf(buf, sizeof(buf), "Durabilit\\xc3\\xa9 : %d", it.value);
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
            } else {
                h.publish_i64(h.userdata, k.vis, 0);
                h.publish_i64(h.userdata, k.eq, 0);
                h.publish_i64(h.userdata, k.sel, 0);
            }
        }

        // Backward compatibility for legacy slot.0..7
        for (size_t s = 0; s < 8; ++s) {
            char kvis[32], kicon[32], kname[32], kval[32], keq[32], ksel[32];
            std::snprintf(kvis, sizeof(kvis), "totk.inv.slot.%zu.vis", s);
            std::snprintf(kicon, sizeof(kicon), "totk.inv.slot.%zu.icon", s);
            std::snprintf(kname, sizeof(kname), "totk.inv.slot.%zu.name", s);
            std::snprintf(kval, sizeof(kval), "totk.inv.slot.%zu.val", s);
            std::snprintf(keq, sizeof(keq), "totk.inv.slot.%zu.eq", s);
            std::snprintf(ksel, sizeof(ksel), "totk.inv.slot.%zu.sel", s);
            if (s < items.size()) {
                const auto& it = items[s];
                h.publish_i64(h.userdata, kvis, 1);
                h.publish_text(h.userdata, kicon, it.icon.c_str());
                h.publish_text(h.userdata, kname, it.name_fr.c_str());
                if (tab <= 2 && it.fuse_power > 0) {
                    std::snprintf(buf, sizeof(buf), "ATQ %d (+%d) | Dur. %d", it.total_power, it.fuse_power, it.value);
                } else if (tab <= 2 && it.total_power > 0) {
                    std::snprintf(buf, sizeof(buf), "ATQ %d | Dur. %d", it.total_power, it.value);
                } else {
                    std::snprintf(buf, sizeof(buf), "x%d", it.value);
                }
                h.publish_text(h.userdata, kval, buf);
                h.publish_i64(h.userdata, keq, it.equipped ? 1 : 0);
                h.publish_i64(h.userdata, ksel, (static_cast<s64>(s) == state_.inv_selected) ? 1 : 0);
            } else {
                h.publish_i64(h.userdata, kvis, 0);
                h.publish_i64(h.userdata, keq, 0);
                h.publish_i64(h.userdata, ksel, 0);
            }
        }

        // Details Panel for Selected Item
        const size_t sel_item_idx = static_cast<size_t>(std::clamp<s64>(state_.inv_selected, 0,
            static_cast<s64>(items.size() > 0 ? items.size() - 1 : 0)));
        if (sel_item_idx < items.size()) {
            const auto& it = items[sel_item_idx];
            if (!it.fuse_name.empty()) {
                std::snprintf(buf, sizeof(buf), "%s [Amalgame : %s]", it.name_fr.c_str(), it.fuse_name.c_str());
                h.publish_text(h.userdata, "totk.inv.detail.name", buf);
            } else {
                h.publish_text(h.userdata, "totk.inv.detail.name", it.name_fr.c_str());
            }
            h.publish_text(h.userdata, "totk.inv.detail.icon", it.icon.c_str());

            if (tab == 0) {
                if (it.fuse_power > 0) {
                    std::snprintf(buf, sizeof(buf), "Puissance : %d (Base %d + Amalgame +%d)  |  Durabilit\\xc3\\xa9 : %d%s",
                                  it.total_power, it.base_power, it.fuse_power, it.value, it.equipped ? "  [\\xc3\\x89QUIP\\xc3\\x89]" : "");
                } else {
                    std::snprintf(buf, sizeof(buf), "Puissance d'attaque : %d  |  Durabilit\\xc3\\xa9 : %d%s",
                                  it.total_power, it.value, it.equipped ? "  [\\xc3\\x89QUIP\\xc3\\x89]" : "");
                }
            } else if (tab == 1) {
                std::snprintf(buf, sizeof(buf), "Puissance d'attaque : %d  |  Durabilit\\xc3\\xa9 : %d%s",
                              it.total_power, it.value, it.equipped ? "  [\\xc3\\x89QUIP\\xc3\\x89]" : "");
            } else if (tab == 2) {
                if (it.fuse_power > 0) {
                    std::snprintf(buf, sizeof(buf), "Garde : %d (Base %d + Amalgame +%d)  |  Durabilit\\xc3\\xa9 : %d%s",
                                  it.total_power, it.base_power, it.fuse_power, it.value, it.equipped ? "  [\\xc3\\x89QUIP\\xc3\\x89]" : "");
                } else {
                    std::snprintf(buf, sizeof(buf), "Garde au bouclier : %d  |  Durabilit\\xc3\\xa9 : %d%s",
                                  it.total_power, it.value, it.equipped ? "  [\\xc3\\x89QUIP\\xc3\\x89]" : "");
                }
            } else if (tab == 4) {
                int mat_fuse = totk_combat::GetAttachmentDamage(it.actor.c_str());
                if (mat_fuse > 0) {
                    std::snprintf(buf, sizeof(buf), "Quantit\\xc3\\xa9 : x%d  |  Bonus Amalgame : +%d ATQ  |  Prix : %d Rubis",
                                  it.value, mat_fuse, it.price);
                } else {
                    std::snprintf(buf, sizeof(buf), "Quantit\\xc3\\xa9 : x%d  |  Prix : %d Rubis", it.value, it.price);
                }
            } else {
                std::snprintf(buf, sizeof(buf), "Quantit\\xc3\\xa9 : x%d  |  Prix : %d Rubis", it.value, it.price);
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
                               it.equipped ? "\\xc3\\x89QUIP\\xc3\\x89 DANS LE JEU \\xe2\\x9c\\x93" : "\\xc3\\x89QUIPER CET OBJET");
            } else {
                h.publish_text(h.userdata, "totk.inv.detail.equip_label", "OBJET EN SACOCHE");
            }
        } else if (!items.empty()) {
            const auto& it = items[0];
            h.publish_text(h.userdata, "totk.inv.detail.name", it.name_fr.c_str());
            h.publish_text(h.userdata, "totk.inv.detail.icon", it.icon.c_str());
            h.publish_text(h.userdata, "totk.inv.detail.desc", it.desc_fr.c_str());
            h.publish_text(h.userdata, "totk.inv.detail.stat", "");
            h.publish_text(h.userdata, "totk.inv.detail.equip_label", "\\xc3\\x89QUIPER");
        }

        """
    content = content[:idx_inv] + new_inv_block + content[idx_inv_end:]
    print("Updated Inventory Publishing block")

# 5. Update HandleAction for inv_equip_selected, inv_equip, inv_equip_{i}, inv_select, inv_sel_{i}
idx_act = content.find('if (std::strcmp(action, "inv_tab") == 0)')
idx_act_end = content.find('if (std::strcmp(action, "quest_tab") == 0)', idx_act)
if idx_act != -1 and idx_act_end != -1:
    new_act_block = """if (std::strcmp(action, "inv_tab") == 0) {
            state_.inv_tab = std::clamp<s64>(arg, 0, 6);
            state_.inv_scroll = 0;
            state_.inv_page = 0;
            state_.inv_selected = 0;
            if (has_host_) PublishAll(last_host_);
            return true;
        }
        if (std::strcmp(action, "inv_page_delta") == 0 || std::strcmp(action, "inv_scroll_delta") == 0) {
            const int tab = static_cast<int>(std::clamp<s64>(state_.inv_tab, 0, 6));
            const size_t total_items = state_.pouch[tab].size();
            const s64 max_scroll = (total_items > 4) ? static_cast<s64>(total_items - 4) : 0;
            const s64 step = (arg > 0) ? 1 : ((arg < 0) ? -1 : 0);
            state_.inv_scroll = std::clamp<s64>(state_.inv_scroll + step, 0, max_scroll);
            state_.inv_page = state_.inv_scroll / 4;
            if (has_host_) PublishAll(last_host_);
            return true;
        }
        if (std::strcmp(action, "inv_equip_selected") == 0) {
            const int tab = static_cast<int>(std::clamp<s64>(state_.inv_tab, 0, 6));
            if (!state_.pouch[tab].empty()) {
                const size_t sel = static_cast<size_t>(std::clamp<s64>(state_.inv_selected, 0,
                    static_cast<s64>(state_.pouch[tab].size() - 1)));
                if (has_host_) {
                    EquipPouchItem(last_host_, tab, sel);
                    PublishAll(last_host_);
                }
            }
            return true;
        }
        if (std::strcmp(action, "inv_equip") == 0) {
            const int tab = static_cast<int>(std::clamp<s64>(state_.inv_tab, 0, 6));
            if (!state_.pouch[tab].empty()) {
                const size_t idx = (arg >= 0 && static_cast<size_t>(arg) < state_.pouch[tab].size())
                    ? static_cast<size_t>(arg)
                    : static_cast<size_t>(std::clamp<s64>(state_.inv_selected, 0, static_cast<s64>(state_.pouch[tab].size() - 1)));
                state_.inv_selected = static_cast<s64>(idx);
                if (has_host_) {
                    EquipPouchItem(last_host_, tab, idx);
                    PublishAll(last_host_);
                }
            }
            return true;
        }
        if (std::strncmp(action, "inv_equip_", 10) == 0) {
            const s64 target_idx = std::atoll(action + 10);
            const int tab = static_cast<int>(std::clamp<s64>(state_.inv_tab, 0, 6));
            if (target_idx >= 0 && static_cast<size_t>(target_idx) < state_.pouch[tab].size()) {
                state_.inv_selected = target_idx;
                if (has_host_) {
                    EquipPouchItem(last_host_, tab, static_cast<size_t>(target_idx));
                    PublishAll(last_host_);
                }
            }
            return true;
        }
        if (std::strcmp(action, "inv_select") == 0) {
            const int tab = static_cast<int>(std::clamp<s64>(state_.inv_tab, 0, 6));
            const size_t total_items = state_.pouch[tab].size();
            if (arg >= 0 && static_cast<size_t>(arg) < total_items) {
                state_.inv_selected = arg;
            }
            if (has_host_) PublishAll(last_host_);
            return true;
        }
        if (std::strncmp(action, "inv_sel_", 8) == 0) {
            const s64 target_idx = std::atoll(action + 8);
            const int tab = static_cast<int>(std::clamp<s64>(state_.inv_tab, 0, 6));
            const size_t total_items = state_.pouch[tab].size();
            if (target_idx >= 0 && static_cast<size_t>(target_idx) < total_items) {
                state_.inv_selected = target_idx;
            }
            if (has_host_) PublishAll(last_host_);
            return true;
        }
        """
    content = content[:idx_act] + new_act_block + content[idx_act_end:]
    print("Updated HandleAction inventory block")

with open(cpp_path, 'w', encoding='utf-8') as f:
    f.write(content)
print("Part 2 complete!")
