cpp_path = r'eden-duo-companions/native/modules/0100F2C0115B6000.cpp'
with open(cpp_path, 'r', encoding='utf-8') as f:
    lines = f.readlines()

start_idx = None
end_idx = None
for i, line in enumerate(lines):
    if 'Step_%s' in line:
        start_idx = i - 1
    if start_idx is not None and 'void PublishAll(const EdenDsmodHostApi& h)' in line:
        end_idx = i
        break

print(f'Replacing lines {start_idx} to {end_idx}')
replacement = '''            char step_key[80];
            std::snprintf(step_key, sizeof(step_key), "Step_%s", q.id);
            const u32 step_hash = totk_mem::MurmurHash3_32(step_key);
            s32 step_val = 0;
            if (totk_mem::ReadEnum(h, ds, step_hash, step_val)) {
                if (step_val == 1275749364 || step_val == 5 || step_val == 6) {
                    state_.quest_cache[qi].priority = 2; // TERMINÉE
                    state_.quest_cache[qi].status_label = "✓ TERMINÉE";
                    state_.quest_cache[qi].status_col = "#FF607078";
                    state_.quest_cache[qi].name_col = "#FF7E8C96";
                } else if (step_val == 398436934 || (step_val != 1471695344 && step_val != 0)) {
                    state_.quest_cache[qi].priority = 0; // EN COURS
                    state_.quest_cache[qi].status_label = "★ EN COURS";
                    state_.quest_cache[qi].status_col = "#FFFFD43F";
                    state_.quest_cache[qi].name_col = "#FFFFFFFF";
                } else {
                    state_.quest_cache[qi].priority = 1; // NON COMMENCÉE
                    state_.quest_cache[qi].status_label = "○ NON COMMENCÉE";
                    state_.quest_cache[qi].status_col = "#FF7A8490";
                    state_.quest_cache[qi].name_col = "#FFD0C8B8";
                }
            } else {
                state_.quest_cache[qi].priority = 1; // NON COMMENCÉE
                state_.quest_cache[qi].status_label = "○ NON COMMENCÉE";
                state_.quest_cache[qi].status_col = "#FF7A8490";
                state_.quest_cache[qi].name_col = "#FFD0C8B8";
            }
        }
    }

'''

lines[start_idx:end_idx] = [replacement]
with open(cpp_path, 'w', encoding='utf-8') as f:
    f.writelines(lines)
print('Successfully fixed lines in 0100F2C0115B6000.cpp')
