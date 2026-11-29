with open('eden-duo-companions/tools/totk/build_totk_manifest.py', 'r', encoding='utf-8') as f:
    code = f.read()

# 1. Add enforce in manifest dictionary
old_pages = '''        "pages": [
            build_ready_page(),
            build_map_page(),
            build_inventory_page(),
            build_quests_page(),
        ],'''

new_pages = '''        "enforce": [
            {"action": "pulse_menu", "every_ms": 1},
            {"action": "pulse_dright", "every_ms": 1},
        ],
        "pages": [
            build_ready_page(),
            build_map_page(),
            build_inventory_page(),
            build_quests_page(),
        ],'''

if old_pages in code and '"pulse_menu"' not in code:
    code = code.replace(old_pages, new_pages, 1)
    print("Added enforce to manifest")

# 2. Add actions in actions dict
old_actions_end = '''        "quest_prev_page":    {"kind": "module", "action": "quest_scroll_delta", "argument": -1},
        "quest_next_page":    {"kind": "module", "action": "quest_scroll_delta", "argument": 1},
        "quest_scroll_prev":  {"kind": "module", "action": "quest_scroll_delta", "argument": -1},
        "quest_scroll_next":  {"kind": "module", "action": "quest_scroll_delta", "argument": 1},
    }'''

new_actions_end = '''        "quest_prev_page":    {"kind": "module", "action": "quest_scroll_delta", "argument": -1},
        "quest_next_page":    {"kind": "module", "action": "quest_scroll_delta", "argument": 1},
        "quest_scroll_prev":  {"kind": "module", "action": "quest_scroll_delta", "argument": -1},
        "quest_scroll_next":  {"kind": "module", "action": "quest_scroll_delta", "argument": 1},

        "pulse_menu": {
            "kind": "button",
            "button": "Plus",
            "frames": 4,
            "repeat": 2,
            "gap": 18,
            "enabled_bind": "totk.pulse_menu"
        },
        "pulse_dright": {
            "kind": "button",
            "button": "DRight",
            "frames": 6,
            "repeat": 1,
            "enabled_bind": "totk.pulse_dright"
        },
        "act_pulse_menu": {
            "kind": "button",
            "button": "Plus",
            "frames": 4,
            "repeat": 2,
            "gap": 18
        },
        "act_pulse_dright": {
            "kind": "button",
            "button": "DRight",
            "frames": 6,
            "repeat": 1
        },
    }'''

if old_actions_end in code:
    code = code.replace(old_actions_end, new_actions_end, 1)
    print("Added pulse actions")

# 3. Add refresh button in inventory page
old_inv_btn = '''        # Equip action / state button
        {"type": "rect", "rect": [940, 856, 260, 60], "bg": EQUIP_BG, "color": GOLD_BORDER, "frame": 2, "on_tap": "inv_equip_selected"},
        {"type": "label", "rect": [1070, 874, 240, 0], "bind_text": "totk.inv.detail.equip_label", "text_scale": 3, "align": "center", "color": EQUIP_TXT, "on_tap": "inv_equip_selected"},

        # Scrollbar navigation tip
        {"type": "label", "rect": [1070, 936, 260, 0], "text": "< GLISSER AU DOIGT / SCROLLBAR >", "text_scale": 2, "align": "center", "color": SUB_TEXT},'''

new_inv_btn = '''        # Equip action / state button
        {"type": "rect", "rect": [940, 856, 260, 56], "bg": EQUIP_BG, "color": GOLD_BORDER, "frame": 2, "on_tap": "inv_equip_selected"},
        {"type": "label", "rect": [1070, 872, 240, 0], "bind_text": "totk.inv.detail.equip_label", "text_scale": 3, "align": "center", "color": EQUIP_TXT, "on_tap": "inv_equip_selected"},

        # Manual in-game refresh button (+ menu pulse)
        {"type": "rect", "rect": [940, 920, 260, 36], "bg": "#1A2E28", "color": ZONAI_TEAL, "frame": 2, "on_tap": "act_pulse_menu"},
        {"type": "label", "rect": [1070, 930, 240, 0], "text": "ACTUALISER EN JEU (+)", "text_scale": 2, "align": "center", "color": ZONAI_TEAL, "on_tap": "act_pulse_menu"},

        # Scrollbar navigation tip
        {"type": "label", "rect": [1070, 966, 260, 0], "text": "< GLISSER AU DOIGT / SCROLLBAR >", "text_scale": 2, "align": "center", "color": SUB_TEXT},'''

if old_inv_btn in code:
    code = code.replace(old_inv_btn, new_inv_btn, 1)
    print("Added refresh button to inventory page")

with open('eden-duo-companions/tools/totk/build_totk_manifest.py', 'w', encoding='utf-8') as f:
    f.write(code)

print("build_totk_manifest.py updated!")
