import os

cpp_path = r'D:\Projet IA\Gemini\Mod dual screen zelda totk\eden-duo-companions\native\modules\0100F2C0115B6000.cpp'
with open(cpp_path, 'r', encoding='utf-8') as f:
    content = f.read()

# 1. Add quest continuous scroll publishing
target = 'for (size_t s = 0; s < 6; ++s) {'
idx = content.find(target)
if idx != -1:
    quest_scroll_block = """static const auto s_quest_keys = []() {
            struct QuestKeys {
                char vis[32];
                char name[32];
                char name_col[32];
                char sel[32];
                char status[32];
                char color[32];
                char icon[32];
                char done[32];
                char act[32];
                char rdy[32];
            };
            std::array<QuestKeys, 80> arr{};
            for (size_t i = 0; i < 80; ++i) {
                std::snprintf(arr[i].vis,      sizeof(arr[i].vis),      "totk.quest.item.%zu.vis", i);
                std::snprintf(arr[i].name,     sizeof(arr[i].name),     "totk.quest.item.%zu.name", i);
                std::snprintf(arr[i].name_col, sizeof(arr[i].name_col), "totk.quest.item.%zu.name_col", i);
                std::snprintf(arr[i].sel,      sizeof(arr[i].sel),      "totk.quest.item.%zu.sel", i);
                std::snprintf(arr[i].status,   sizeof(arr[i].status),   "totk.quest.item.%zu.status", i);
                std::snprintf(arr[i].color,    sizeof(arr[i].color),    "totk.quest.item.%zu.color", i);
                std::snprintf(arr[i].icon,     sizeof(arr[i].icon),     "totk.quest.item.%zu.icon", i);
                std::snprintf(arr[i].done,     sizeof(arr[i].done),     "totk.quest.item.%zu.is_done", i);
                std::snprintf(arr[i].act,      sizeof(arr[i].act),      "totk.quest.item.%zu.is_active", i);
                std::snprintf(arr[i].rdy,      sizeof(arr[i].rdy),      "totk.quest.item.%zu.is_ready", i);
            }
            return arr;
        }();

        // Publish all quests for continuous scroll list
        for (size_t qi = 0; qi < 80; ++qi) {
            const auto& k = s_quest_keys[qi];
            if (qi < sorted_quests.size()) {
                const auto& se = sorted_quests[qi];
                const auto& q = totk_data::kQuests[se.idx];
                h.publish_i64(h.userdata, k.vis, 1);
                h.publish_text(h.userdata, k.name, q.name_fr);
                h.publish_text(h.userdata, k.name_col, se.name_col);
                h.publish_text(h.userdata, k.status, se.status_label);
                h.publish_text(h.userdata, k.color, se.status_col);
                h.publish_i64(h.userdata, k.done, (se.priority == 2) ? 1 : 0);
                h.publish_i64(h.userdata, k.act,  (se.priority == 0) ? 1 : 0);
                h.publish_i64(h.userdata, k.rdy,  (se.priority == 1) ? 1 : 0);
                const char* icon_path = (se.priority == 2)
                                            ? "module:totk:ui/marker_korok_found"
                                            : ((se.priority == 0) ? "module:totk:ui/marker_tear" : "module:totk:ui/icon_heart_empty");
                h.publish_text(h.userdata, k.icon, icon_path);
                h.publish_i64(h.userdata, k.sel, (static_cast<s64>(qi) == state_.quest_selected) ? 1 : 0);
            } else {
                h.publish_i64(h.userdata, k.vis, 0);
                h.publish_i64(h.userdata, k.done, 0);
                h.publish_i64(h.userdata, k.act, 0);
                h.publish_i64(h.userdata, k.rdy, 0);
                h.publish_i64(h.userdata, k.sel, 0);
            }
        }

        """
    content = content[:idx] + quest_scroll_block + content[idx:]
    print("Added quest scroll publishing")

# 2. Update HandleAction for quest_select / quest_sel_{i}
idx_qsel = content.find('if (std::strcmp(action, "quest_select") == 0)')
idx_qsel_end = content.find('if (std::strcmp(action, "heal_full") == 0)', idx_qsel)
if idx_qsel != -1 and idx_qsel_end != -1:
    new_qsel_block = """if (std::strcmp(action, "quest_select") == 0) {
            if (arg >= 0) {
                state_.quest_selected = arg;
            }
            if (has_host_) PublishAll(last_host_);
            return true;
        }
        if (std::strncmp(action, "quest_sel_", 10) == 0) {
            state_.quest_selected = std::atoll(action + 10);
            if (has_host_) PublishAll(last_host_);
            return true;
        }
        """
    content = content[:idx_qsel] + new_qsel_block + content[idx_qsel_end:]
    print("Updated HandleAction quest_select")

with open(cpp_path, 'w', encoding='utf-8') as f:
    f.write(content)
print("Quest updates applied to C++!")
