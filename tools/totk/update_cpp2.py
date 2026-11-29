import re

cpp_path = r'eden-duo-companions/native/modules/0100F2C0115B6000.cpp'
with open(cpp_path, 'r', encoding='utf-8') as f:
    content = f.read()

# 1. Update inv_select
old_inv = """        if (std::strcmp(action, "inv_select") == 0 || std::strcmp(action, "inv_equip") == 0 || std::strcmp(action, "inv_equip_selected") == 0) {
            const int tab = static_cast<int>(std::clamp<s64>(state_.inv_tab, 0, 6));
            const size_t total_items = state_.pouch[tab].size();
            if (std::strcmp(action, "inv_equip_selected") == 0) {
                // Keep current selection
            } else if (arg >= 0 && static_cast<size_t>(arg) < total_items) {
                state_.inv_selected = arg;
            } else if (arg >= 0 && arg < 8) {
                const s64 mapped_idx = state_.inv_scroll + arg;
                state_.inv_selected = std::clamp<s64>(mapped_idx, 0, total_items > 0 ? static_cast<s64>(total_items - 1) : 0);
            }
            if (has_host_) PublishAll(last_host_);
            return true;
        }"""

new_inv = """        if (std::strcmp(action, "inv_select") == 0 || std::strcmp(action, "inv_equip") == 0 || std::strcmp(action, "inv_equip_selected") == 0) {
            const int tab = static_cast<int>(std::clamp<s64>(state_.inv_tab, 0, 6));
            const size_t total_items = state_.pouch[tab].size();
            if (std::strcmp(action, "inv_equip_selected") == 0) {
                // Keep current selection
            } else if (arg >= 0 && arg < 8) {
                const s64 mapped_idx = state_.inv_scroll + arg;
                state_.inv_selected = std::clamp<s64>(mapped_idx, 0, total_items > 0 ? static_cast<s64>(total_items - 1) : 0);
            } else if (arg >= 8 && static_cast<size_t>(arg) < total_items) {
                state_.inv_selected = arg;
            }
            if (has_host_) PublishAll(last_host_);
            return true;
        }"""

# 2. Update quest_select
old_quest = """        if (std::strcmp(action, "quest_select") == 0) {
            if (arg >= 0) {
                state_.quest_selected = arg;
            }
            if (has_host_) PublishAll(last_host_);
            return true;
        }"""

new_quest = """        if (std::strcmp(action, "quest_select") == 0) {
            if (arg >= 0 && arg < 6) {
                state_.quest_selected = state_.quest_scroll + arg;
            } else if (arg >= 6) {
                state_.quest_selected = arg;
            }
            if (has_host_) PublishAll(last_host_);
            return true;
        }"""

# 3. Update slot selection checks in PublishAll
old_inv_sel = 'h.publish_i64(h.userdata, ksel, (static_cast<s64>(s) == state_.inv_selected || static_cast<s64>(idx) == state_.inv_selected) ? 1 : 0);'
new_inv_sel = 'h.publish_i64(h.userdata, ksel, (static_cast<s64>(idx) == state_.inv_selected) ? 1 : 0);'

old_quest_sel = 'h.publish_i64(h.userdata, ksel, (static_cast<s64>(s) == state_.quest_selected || static_cast<s64>(qi) == state_.quest_selected) ? 1 : 0);'
new_quest_sel = 'h.publish_i64(h.userdata, ksel, (static_cast<s64>(qi) == state_.quest_selected) ? 1 : 0);'

assert old_inv in content, 'old_inv not found'
assert old_quest in content, 'old_quest not found'
assert old_inv_sel in content, 'old_inv_sel not found'
assert old_quest_sel in content, 'old_quest_sel not found'

content = content.replace(old_inv, new_inv, 1)
content = content.replace(old_quest, new_quest, 1)
content = content.replace(old_inv_sel, new_inv_sel, 1)
content = content.replace(old_quest_sel, new_quest_sel, 1)

with open(cpp_path, 'w', encoding='utf-8') as f:
    f.write(content)

print('Updated 0100F2C0115B6000.cpp successfully!')
