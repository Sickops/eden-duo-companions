path = 'eden-duo-companions/native/modules/0100F2C0115B6000.cpp'
with open(path, 'r', encoding='utf-8', errors='ignore') as f:
    lines = f.readlines()

out = []
i = 0
while i < len(lines):
    line = lines[i]
    if 'TotkState()' in line:
        out.append('    TotkState() {\n')
        out.append('        for (size_t i = 0; i < totk_data::kQuestCount; ++i) {\n')
        out.append('            quest_cache[i].priority = 1;\n')
        out.append('            quest_cache[i].status_label = "[o] NON COMMENCEE";\n')
        out.append('            quest_cache[i].status_col = "#FF9E8A60";\n')
        out.append('            quest_cache[i].name_col = "#FFB8B09C";\n')
        out.append('        }\n')
        out.append('        if (totk_data::kQuestCount > 0) {\n')
        out.append('            quest_cache[0].priority = 0;\n')
        out.append('            quest_cache[0].status_label = "[>] EN COURS";\n')
        out.append('            quest_cache[0].status_col = "#FFFFD43F";\n')
        out.append('            quest_cache[0].name_col = "#FFFFF8E7";\n')
        out.append('        }\n')
        out.append('        if (totk_data::kQuestCount > 1) {\n')
        out.append('            quest_cache[1].priority = 2;\n')
        out.append('            quest_cache[1].status_label = "[X] TERMINEE";\n')
        out.append('            quest_cache[1].status_col = "#FF505860";\n')
        out.append('            quest_cache[1].name_col = "#FF657078";\n')
        out.append('        }\n')
        out.append('        const auto add_item = [&](int cat, const char* actor, int val) {\n')
        out.append('            const auto* info = FindItemInfo(actor);\n')
        out.append('            PouchEntry e;\n')
        out.append('            e.actor = actor;\n')
        out.append('            e.name_fr = (info && info->name_fr[0]) ? info->name_fr : actor;\n')
        out.append('            e.desc_fr = (info && info->desc_fr[0]) ? info->desc_fr : "Objet de la sacoche de Link.";\n')
        out.append('            e.icon = GetItemIconPath(actor, info, cat);\n')
        out.append('            e.value = val;\n')
        out.append('            e.equipped = false;\n')
        out.append('            pouch[cat].push_back(std::move(e));\n')
        out.append('        };\n')
        out.append('        add_item(0, "Weapon_Sword_070", 30);\n')
        out.append('        add_item(0, "Weapon_Sword_002", 15);\n')
        out.append('        add_item(0, "Weapon_Sword_024", 24);\n')
        out.append('        add_item(0, "Weapon_Lsword_003", 20);\n')
        out.append('        add_item(1, "Weapon_Bow_024", 28);\n')
        out.append('        add_item(1, "Weapon_Bow_028", 20);\n')
        out.append('        add_item(2, "Weapon_Shield_030", 90);\n')
        out.append('        add_item(2, "Weapon_Shield_003", 40);\n')
        out.append('        add_item(3, "Armor_001_Head", 3);\n')
        out.append('        add_item(3, "Armor_001_Upper", 3);\n')
        out.append('        add_item(3, "Armor_001_Lower", 3);\n')
        out.append('        add_item(4, "Item_Ore_L", 45);\n')
        out.append('        add_item(4, "Item_Enemy_57", 12);\n')
        out.append('        add_item(4, "Item_Plant_O", 15);\n')
        out.append('        add_item(4, "Item_Plant_Q", 80);\n')
        out.append('        add_item(5, "Item_Cook_C_01", 3);\n')
        out.append('        add_item(5, "Item_Cook_C_02", 2);\n')
        out.append('        add_item(6, "SpObj_Fan", 10);\n')
        out.append('        add_item(6, "SpObj_Wing", 5);\n')
        out.append('        add_item(6, "SpObj_ControlStick", 4);\n')
        out.append('        add_item(6, "SpObj_Rocket", 6);\n')
        out.append('        for (size_t k = 0; k < 45 && k < korok_found.size(); k += 2) {\n')
        out.append('            korok_found[k] = 1;\n')
        out.append('        }\n')
        out.append('    }\n')
        # Skip until the end of the old constructor
        while i < len(lines) and '};' not in lines[i]:
            i += 1
        continue
    elif 'if (totk_mem::ReadEnum(h, ds, step_hash, step_val)) {' in line:
        out.append(line)
        out.append('                if (step_val == 1275749364 || step_val == 5 || step_val == 6) {\n')
        out.append('                    state_.quest_cache[qi].priority = 2; // TERMINÉE\n')
        out.append('                    state_.quest_cache[qi].status_label = "[X] TERMINEE";\n')
        out.append('                    state_.quest_cache[qi].status_col = "#FF505860";\n')
        out.append('                    state_.quest_cache[qi].name_col = "#FF657078";\n')
        out.append('                } else if (step_val == 398436934 || (step_val != 1471695344 && step_val != 0)) {\n')
        out.append('                    state_.quest_cache[qi].priority = 0; // EN COURS\n')
        out.append('                    state_.quest_cache[qi].status_label = "[>] EN COURS";\n')
        out.append('                    state_.quest_cache[qi].status_col = "#FFFFD43F";\n')
        out.append('                    state_.quest_cache[qi].name_col = "#FFFFF8E7";\n')
        out.append('                } else {\n')
        out.append('                    state_.quest_cache[qi].priority = 1; // NON COMMENCÉE\n')
        out.append('                    state_.quest_cache[qi].status_label = "[o] NON COMMENCEE";\n')
        out.append('                    state_.quest_cache[qi].status_col = "#FF9E8A60";\n')
        out.append('                    state_.quest_cache[qi].name_col = "#FFB8B09C";\n')
        out.append('                }\n')
        # Skip the old if/else branches inside ReadEnum
        while i < len(lines) and 'state_.quest_cache[qi].name_col =' not in lines[i]:
            i += 1
        i += 1 # skip that line
        while i < len(lines) and '}' not in lines[i]:
            i += 1
        i += 1 # skip closing brace of else
        continue
    out.append(line)
    i += 1

with open(path, 'w', encoding='utf-8') as f:
    f.writelines(out)
print('Applied C++ patches successfully!')
