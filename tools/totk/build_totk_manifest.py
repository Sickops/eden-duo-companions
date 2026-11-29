import hashlib
import json
import os
import zipfile

ROOT = r"d:\Projet IA\Gemini\Mod dual screen zelda totk"
PKG_DIR = os.path.join(ROOT, "eden-duo-companions", "packages", "TearsOfTheKingdom")
DS_DIR = os.path.join(PKG_DIR, "dualscreen")
SO_PATH = os.path.join(DS_DIR, "modules", "android-arm64-v8a", "0100F2C0115B6000.so")
OUT_ZIP = os.path.join(ROOT, "0100F2C0115B6000-TearsOfTheKingdom-1.0.0.dsmod.zip")
DATA_JSON = os.path.join(ROOT, "totk_extracted", "totk_game_data.json")

# TOTK Purah Pad / Zonai Color Palette
BG_DARK       = "#FF0A0F13"
PANEL_BG      = "#EE111A20"
PANEL_CARD    = "#F416242A"
PANEL_ACTIVE  = "#FF1B3D37"
GOLD_BORDER   = "#FFD4B872"
GOLD_DIM      = "#889A8450"
ZONAI_TEAL    = "#FF3CE8B5"
CREAM_TEXT    = "#FFF8F3E0"
SUB_TEXT      = "#FFB2C3BF"
EQUIP_BG      = "#FFD4B872"
EQUIP_TXT     = "#FF0A0F13"
CRIT_RED      = "#FFFF3B30"
CRIT_BG       = "#443A1111"

def nav_bar_widgets(active_page: str):
    """Top Purah Pad navigation bar (y=10..96, h=86) designed for 5-inch 4:3 touch screens."""
    w = [
        {"type": "rect", "rect": [0, 0, 1240, 1080], "bg": BG_DARK, "color": "#00000000"},
        {"type": "rect", "rect": [12, 10, 1216, 86], "bg": PANEL_BG, "color": GOLD_BORDER, "frame": 2},
    ]
    tabs = [
        ("ready",     "TABLETTE", 24,  None),
        ("map",       "CARTE",    326, "module:totk:ui/marker_tower"),
        ("inventory", "SACOCHE",  628, "module:totk:icon/Weapon_Sword_070"),
        ("quests",    "JOURNAL",  930, "module:totk:ui/marker_tear"),
    ]
    for pid, label, x, icon in tabs:
        is_act = (pid == active_page)
        bg = PANEL_ACTIVE if is_act else PANEL_CARD
        border = ZONAI_TEAL if is_act else GOLD_DIM
        txt_col = ZONAI_TEAL if is_act else CREAM_TEXT
        if icon:
            w.extend([
                {"type": "rect", "rect": [x, 16, 286, 74], "bg": bg, "color": border, "frame": 3 if is_act else 2, "on_tap": f"nav_{pid}"},
                {"type": "image", "rect": [x + 18, 25, 56, 56], "src": icon, "on_tap": f"nav_{pid}"},
                {"type": "label", "rect": [x + 172, 42, 180, 0], "text": label, "text_scale": 4, "align": "center", "color": txt_col, "on_tap": f"nav_{pid}"},
            ])
        else:
            w.extend([
                {"type": "rect", "rect": [x, 16, 286, 74], "bg": bg, "color": border, "frame": 3 if is_act else 2, "on_tap": f"nav_{pid}"},
                {"type": "label", "rect": [x + 143, 42, 260, 0], "text": label, "text_scale": 4, "align": "center", "color": txt_col, "on_tap": f"nav_{pid}"},
            ])
    return w


def build_ready_page():
    w = nav_bar_widgets("ready")

    # Left Column: Purah Pad Live Minimap (x=16, y=108, w=590, h=784)
    w.extend([
        {"type": "rect", "rect": [16, 108, 590, 784], "bg": PANEL_BG, "color": GOLD_BORDER, "frame": 2},
        {"type": "rect", "rect": [24, 116, 574, 52], "bg": PANEL_CARD, "color": GOLD_DIM, "frame": 1},
        {"type": "label", "rect": [311, 131, 540, 0], "bind_text": "totk.map.region_name", "text_scale": 4, "align": "center", "color": ZONAI_TEAL},
        {
            "type": "map",
            "id": "totk_minimap",
            "area": "TotkWorld",
            "rect": [24, 174, 574, 634],
            "area_label": False,
            "follow_window": 1200.0,
            "image_bind": "totk.map.layer_tex",
            "marker_x_bind": "totk.map.x",
            "marker_y_bind": "totk.map.y",
            "marker_src": "module:totk:ui/marker_player",
            "marker_size": [76, 76],
            "marker_rotate_bind": "totk.map.heading",
            "groups": {
                "poi": {"show_bind": "totk.map.valid", "opacity": 1.0}
            },
            "on_tap": "nav_map"
        },
        {"type": "rect", "rect": [24, 814, 340, 70], "bg": PANEL_CARD, "color": GOLD_DIM, "frame": 2},
        {"type": "label", "rect": [194, 825, 320, 0], "bind_text": "totk.map.layer_name", "text_scale": 3, "align": "center", "color": SUB_TEXT},
        {"type": "label", "rect": [194, 853, 320, 0], "bind_text": "totk.map.coords", "text_scale": 3, "align": "center", "color": CREAM_TEXT},
        {"type": "rect", "rect": [372, 814, 226, 70], "bg": PANEL_ACTIVE, "color": ZONAI_TEAL, "frame": 2, "on_tap": "nav_map"},
        {"type": "label", "rect": [485, 838, 210, 0], "text": "GRANDE CARTE", "text_scale": 3, "align": "center", "color": ZONAI_TEAL, "on_tap": "nav_map"},
    ])

    # Right Column Top: Live Player Vitals (x=618, y=108, w=606, h=416)
    w.append({"type": "rect", "rect": [618, 108, 606, 416], "bg": PANEL_BG, "color": GOLD_BORDER, "frame": 2})

    # 40 Live Heart Icons (2 rows of 20: red hearts + extra yellow bonus hearts)
    for i in range(40):
        row = i // 20
        col = i % 20
        hx = 630 + col * 29
        hy = 126 + row * 34
        w.append({
            "type": "image",
            "rect": [hx, hy, 27, 27],
            "src_bind": f"totk.heart.{i}.src",
            "need_bind": f"totk.heart.{i}.vis"
        })

    # Stamina Card (x=630, y=268, w=286, h=116) with Circular In-game Style Stamina Wheel
    w.extend([
        {"type": "rect", "rect": [630, 268, 286, 116], "bg": PANEL_CARD, "color": GOLD_DIM, "frame": 2},
        {"type": "image", "rect": [642, 274, 102, 102], "src_bind": "totk.stamina.wheel_tex"},
        {"type": "label", "rect": [756, 312, 150, 0], "text": "ENDURANCE", "text_scale": 4, "align": "left", "color": ZONAI_TEAL},
    ])

    # Battery Card (x=926, y=268, w=286, h=116) with 8 Animated Zonai Battery Cells
    w.extend([
        {"type": "rect", "rect": [926, 268, 286, 116], "bg": PANEL_CARD, "color": GOLD_DIM, "frame": 2, "on_tap": "toggle_battery"},
        {"type": "label", "rect": [938, 274, 140, 0], "text": "BATTERIE", "text_scale": 3, "align": "left", "color": SUB_TEXT, "on_tap": "toggle_battery"},
        {"type": "label", "rect": [1202, 274, 130, 0], "bind_text": "totk.battery_text", "text_scale": 3, "align": "right", "color": ZONAI_TEAL, "on_tap": "toggle_battery"},
    ])
    for i in range(8):
        bx = 936 + i * 34
        w.append({
            "type": "image",
            "rect": [bx, 308, 30, 64],
            "src_bind": f"totk.battery.cell.{i}.src",
            "need_bind": f"totk.battery.cell.{i}.vis",
            "on_tap": "toggle_battery",
        })

    # 3 Stat Cards below: Rubis, Flèches, Sonium (y=392, h=122)
    stat_cards = [
        (630, 392, 188, 122, "module:totk:ui/icon_rupee",   "RUBIS",     "totk.rupees_text",  GOLD_BORDER),
        (827, 392, 188, 122, "module:totk:icon/NormalArrow", "FLÈCHES", "totk.arrows_text", CREAM_TEXT),
        (1024, 392, 188, 122, "module:totk:icon/Item_Ore_L", "SONIUM", "totk.zonaite_text", ZONAI_TEAL),
    ]
    for cx, cy, cw, ch, icon, title, btxt, col in stat_cards:
        w.extend([
            {"type": "rect", "rect": [cx, cy, cw, ch], "bg": PANEL_CARD, "color": GOLD_DIM, "frame": 2},
            {"type": "image", "rect": [cx + 12, cy + 18, 64, 64], "src": icon},
            {"type": "label", "rect": [cx + 86, cy + 22, cw - 92, 0], "text": title, "text_scale": 3, "align": "left", "color": SUB_TEXT},
            {"type": "label", "rect": [cx + 86, cy + 62, cw - 92, 0], "bind_text": btxt, "text_scale": 4, "align": "left", "color": col},
        ])

    # Right Column Bottom: Equipped Gear (x=618, y=534, w=606, h=358)
    w.extend([
        {"type": "rect", "rect": [618, 534, 606, 358], "bg": PANEL_BG, "color": GOLD_BORDER, "frame": 2},
        {"type": "rect", "rect": [628, 542, 586, 44], "bg": PANEL_CARD, "color": GOLD_DIM, "frame": 1},
        {"type": "label", "rect": [642, 554, 420, 0], "text": "ÉQUIPEMENT ACTIF (EN JEU)", "text_scale": 3, "align": "left", "color": GOLD_BORDER},
        {"type": "label", "rect": [1200, 554, 200, 0], "text": "TOUCHER = SACOCHE", "text_scale": 2, "align": "right", "color": SUB_TEXT},
    ])

    # 3 Gear Cards with Vertically Stacked Information & Live Durability Gauges
    gear_items = [
        # (row_y, type_label, icon_bind, fuse_bind, fuse_icon, name_bind, stat_bind, dur_pct_bind, dur_break_bind, dur_text_bind, tap_action)
        (594, "ARME",     "totk.eq.weapon.icon", "totk.eq.weapon.has_fuse", "totk.eq.weapon.fuse_icon",
         "totk.eq.weapon.name", "totk.eq.weapon.stat", "totk.eq.weapon.dur_pct", "totk.eq.weapon.is_breaking", "totk.eq.weapon.dur_text", "open_inv_weapons"),
        (690, "ARC",      "totk.eq.bow.icon",    None,                      None,
         "totk.eq.bow.name",    "totk.eq.bow.stat",    "totk.eq.bow.dur_pct",    "totk.eq.bow.is_breaking",    "totk.eq.bow.dur_text",    "open_inv_bows"),
        (786, "BOUCLIER", "totk.eq.shield.icon", "totk.eq.shield.has_fuse", "totk.eq.shield.fuse_icon",
         "totk.eq.shield.name", "totk.eq.shield.stat", "totk.eq.shield.dur_pct", "totk.eq.shield.is_breaking", "totk.eq.shield.dur_text", "open_inv_shields"),
    ]

    for gy, glabel, gicon, gfuse, gficon, gname, gstat, gdur_pct, gdur_break, gdur_txt, gact in gear_items:
        # Base Card
        w.extend([
            {"type": "rect", "rect": [628, gy, 586, 90], "bg": PANEL_CARD, "color": GOLD_DIM, "frame": 2, "on_tap": gact},
            {"type": "image", "rect": [638, gy + 6, 78, 78], "src_bind": gicon, "on_tap": gact},
        ])
        # Amalgame Badge if fused (enlarged for better visibility)
        if gfuse and gficon:
            w.extend([
                {"type": "rect", "rect": [674, gy + 38, 46, 46], "bg": "#EE111A20", "color": GOLD_BORDER, "frame": 1, "need_bind": gfuse, "on_tap": gact},
                {"type": "image", "rect": [676, gy + 40, 42, 42], "src_bind": gficon, "need_bind": gfuse, "on_tap": gact},
            ])

        # Right Stacked Info (x=728..1204, w=476) - Zero horizontal overlap!
        w.extend([
            # Line 1: Item Name (Top)
            {"type": "label", "rect": [728, gy + 8, 476, 0], "bind_text": gname, "text_scale": 3, "align": "left", "color": CREAM_TEXT, "wrap_width": 470, "max_lines": 1, "on_tap": gact},
            # Line 2: Attack Power / Guard / Stats (Middle)
            {"type": "label", "rect": [728, gy + 36, 476, 0], "bind_text": gstat, "text_scale": 3, "align": "left", "color": ZONAI_TEAL, "on_tap": gact},
            # Line 3: Durability Gauge & Text (Bottom)
            # Normal Durability Bar (Teal)
            {"type": "bar", "rect": [728, gy + 64, 210, 14], "bind": gdur_pct, "max": 100, "bg": "#33111A20", "color": ZONAI_TEAL, "frame": 1, "need_bind": f"!{gdur_break}", "on_tap": gact},
            # Breaking Durability Bar (Red Critical)
            {"type": "bar", "rect": [728, gy + 64, 210, 14], "bind": gdur_pct, "max": 100, "bg": CRIT_BG, "color": CRIT_RED, "frame": 1, "need_bind": gdur_break, "on_tap": gact},
            # Durability Text Label
            {"type": "label", "rect": [950, gy + 62, 254, 0], "bind_text": gdur_txt, "text_scale": 2, "align": "left", "color": CREAM_TEXT, "on_tap": gact},
        ])

    # Bottom Bar: 6 Purah Pad Abilities (y=902..1068, h=166)
    w.extend([
        {"type": "rect", "rect": [16, 902, 1208, 166], "bg": PANEL_BG, "color": GOLD_BORDER, "frame": 2},
        {"type": "label", "rect": [32, 914, 800, 0], "bind_text": "totk.ability_name", "text_scale": 3, "align": "left", "color": ZONAI_TEAL},
        {"type": "label", "rect": [1208, 914, 380, 0], "text": "TOUCHER = ACTIVER EN JEU", "text_scale": 2, "align": "right", "color": SUB_TEXT},
    ])
    abilities = [
        (0, "EMPRISE",       "module:totk:ability/ultrahand", 24),
        (1, "AMALGAME",      "module:totk:ability/fuse",      224),
        (2, "INFILTRATION",  "module:totk:ability/ascend",    424),
        (3, "RÉTROSPECTIVE", "module:totk:ability/recall",    624),
        (4, "DUPLICATA",     "module:totk:ability/autobuild", 824),
        (5, "APPAREIL PHOTO","module:totk:ability/camera",    1024),
    ]
    for idx, aname, aicon, ax in abilities:
        w.extend([
            {"type": "rect", "rect": [ax, 946, 192, 112], "bg": PANEL_CARD, "color": GOLD_BORDER, "frame": 2, "on_tap": f"ability_{idx}"},
            {"type": "rect", "rect": [ax, 946, 192, 112], "bg": "#223CE8B5", "color": ZONAI_TEAL, "frame": 3, "need_bind": f"totk.ability.{idx}.sel", "on_tap": f"ability_{idx}"},
            {"type": "image", "rect": [ax + 64, 952, 64, 64], "src": aicon, "on_tap": f"ability_{idx}"},
            {"type": "label", "rect": [ax + 96, 1026, 184, 0], "text": aname, "text_scale": 2, "align": "center", "color": CREAM_TEXT, "on_tap": f"ability_{idx}"},
        ])

    return {"id": "ready", "widgets": w}

def build_map_page():
    w = nav_bar_widgets("map")

    # Left: Full Pan/Zoom Map (x=16, y=108, w=816, h=956)
    w.extend([
        {"type": "rect", "rect": [16, 108, 816, 956], "bg": PANEL_BG, "color": GOLD_BORDER, "frame": 2},
        {
            "type": "map",
            "id": "totk_full_map",
            "area": "TotkWorld",
            "rect": [24, 116, 800, 940],
            "area_label": False,
            "pan_zoom": True,
            "min_zoom": 1.0,
            "max_zoom": 14.0,
            "image_bind": "totk.map.layer_tex",
            "marker_x_bind": "totk.map.x",
            "marker_y_bind": "totk.map.y",
            "marker_src": "module:totk:ui/marker_player",
            "marker_size": [76, 76],
            "marker_rotate_bind": "totk.map.heading",
            "groups": {
                "poi": {"show_bind": "totk.map.valid", "opacity": 1.0},
                "labels": {"show_bind": "totk.map.valid", "min_zoom": 1.2, "opacity": 0.95}
            },
            "on_marker_tap": "map_marker",
            "marker_tap_groups": ["poi"],
            "marker_hit_px": 54,
            "label_style": {
                "text_scale": 3,
                "color": "#FFFFF4CC",
                "outline_color": "#D8081014",
                "outline": 2,
                "avoid_overlap": True
            }
        }
    ])

    # Right: Controls & Layer/Filter Selectors (x=844, y=108, w=380, h=956)
    w.extend([
        {"type": "rect", "rect": [844, 108, 380, 956], "bg": PANEL_BG, "color": GOLD_BORDER, "frame": 2},
        {"type": "rect", "rect": [854, 116, 360, 42], "bg": PANEL_CARD, "color": GOLD_DIM, "frame": 1},
        {"type": "label", "rect": [1034, 128, 340, 0], "text": "COUCHES D'HYRULE", "text_scale": 3, "align": "center", "color": GOLD_BORDER},
    ])
    layers = [
        (1, "CIEL - ARCHIPELS", 166, "layer_sky"),
        (0, "SURFACE - HYRULE", 246, "layer_surface"),
        (2, "PROFONDEURS",      326, "layer_depths"),
    ]
    for lval, ltitle, ly, lact in layers:
        w.extend([
            {"type": "rect", "rect": [858, ly, 352, 72], "bg": PANEL_CARD, "color": ZONAI_TEAL, "frame": 2, "on_tap": lact},
            {"type": "label", "rect": [1034, ly + 24, 330, 0], "text": ltitle, "text_scale": 3, "align": "center", "color": CREAM_TEXT, "on_tap": lact},
        ])

    w.extend([
        {"type": "rect", "rect": [854, 408, 360, 36], "bg": PANEL_CARD, "color": GOLD_DIM, "frame": 1},
        {"type": "label", "rect": [1034, 418, 340, 0], "text": "FILTRES DE MARQUEURS", "text_scale": 3, "align": "center", "color": GOLD_BORDER},
    ])
    filters = [
        (0, "Sanctuaires / Racines", "module:totk:ui/marker_shrine", 450),
        (1, "Tours de guet",         "module:totk:ui/marker_tower",  510),
        (2, "Larmes & Temples",      "module:totk:ui/marker_tear",   570),
        (3, "Villes, Relais, Grottes","module:totk:ui/marker_stable", 630),
        (4, "Filtre Korogus",        "module:totk:ui/marker_korok",  690),
    ]
    for fidx, flabel, ficon, fy in filters:
        w.extend([
            {"type": "rect", "rect": [858, fy, 352, 54], "bg": PANEL_CARD, "color_bind": f"totk.map.filter.{fidx}.color", "frame": 2, "on_tap": f"filter_{fidx}"},
            {"type": "image", "rect": [866, fy + 7, 40, 40], "src": ficon, "on_tap": f"filter_{fidx}"},
            {"type": "label", "rect": [916, fy + 16, 175, 0], "text": flabel, "text_scale": 3, "align": "left", "color": CREAM_TEXT, "on_tap": f"filter_{fidx}"},
            {"type": "label", "rect": [1198, fy + 16, 95, 0], "bind_text": f"totk.map.filter.{fidx}.status", "color_bind": f"totk.map.filter.{fidx}.color", "text_scale": 3, "align": "right", "on_tap": f"filter_{fidx}"},
        ])

    # Bottom Selected Marker, Teleport Link & Recenter Map
    w.extend([
        {"type": "rect", "rect": [854, 750, 360, 304], "bg": PANEL_CARD, "color": ZONAI_TEAL, "frame": 2},
        {"type": "label", "rect": [1034, 758, 340, 0], "text": "POINT SÉLECTIONNÉ", "text_scale": 3, "align": "center", "color": ZONAI_TEAL},
        {"type": "image", "rect": [864, 784, 52, 52], "src_bind": "totk.map.sel.icon"},
        {"type": "label", "rect": [924, 786, 280, 0], "bind_text": "totk.map.sel.name", "text_scale": 3, "align": "left", "color": CREAM_TEXT, "wrap_width": 276, "max_lines": 2},
        {"type": "label", "rect": [864, 842, 340, 0], "bind_text": "totk.map.sel.sub", "text_scale": 2, "align": "left", "color": GOLD_BORDER, "wrap_width": 336, "max_lines": 1},
        {"type": "label", "rect": [864, 868, 340, 0], "bind_text": "totk.map.sel.coords", "text_scale": 2, "align": "left", "color": SUB_TEXT},
        {"type": "rect", "rect": [866, 898, 336, 60], "bg": EQUIP_BG, "color": GOLD_BORDER, "frame": 2, "on_tap": "map_teleport"},
        {"type": "label", "rect": [1034, 916, 320, 0], "text": "PLACER BALISE GPS", "text_scale": 3, "align": "center", "color": EQUIP_TXT, "on_tap": "map_teleport"},
        {"type": "label", "rect": [1034, 964, 336, 0], "bind_text": "totk.map.teleport_status", "text_scale": 2, "align": "center", "color": ZONAI_TEAL},
        {"type": "rect", "rect": [866, 990, 336, 54], "bg": PANEL_ACTIVE, "color": GOLD_BORDER, "frame": 2, "on_tap": "map_reset_view"},
        {"type": "label", "rect": [1034, 1006, 310, 0], "text": "CENTRER SUR LINK", "text_scale": 3, "align": "center", "color": CREAM_TEXT, "on_tap": "map_reset_view"},
    ])

    return {"id": "map", "widgets": w}

def build_inventory_page():
    w = nav_bar_widgets("inventory")

    # 7 Big Category Tabs (y=104..180, h=76) - Clean UTF-8 French labels!
    cats = [
        (0, "ARMES",     "module:totk:icon/Weapon_Sword_070"),
        (1, "ARCS",      "module:totk:icon/Weapon_Bow_038"),
        (2, "BOUCLIERS", "module:totk:icon/Weapon_Shield_030"),
        (3, "ARMURES",   "module:totk:icon/Armor_001_Head"),
        (4, "MATÉRIAUX", "module:totk:icon/Item_Ore_L"),
        (5, "PLATS",     "module:totk:icon/Item_Cook_A_01"),
        (6, "SONEAU",    "module:totk:ability/autobuild"),
    ]
    for cidx, clabel, cicon in cats:
        cx = 16 + cidx * 174
        w.extend([
            {"type": "rect", "rect": [cx, 104, 168, 76], "bg": PANEL_CARD, "color": GOLD_BORDER, "frame": 2, "on_tap": f"inv_tab_{cidx}"},
            {"type": "image", "rect": [cx + 8, 114, 56, 56], "src": cicon, "on_tap": f"inv_tab_{cidx}"},
            {"type": "label", "rect": [cx + 68, 132, 94, 0], "text": clabel, "text_scale": 3, "align": "left", "color": CREAM_TEXT, "on_tap": f"inv_tab_{cidx}"},
        ])

    # Continuous Drag-to-Scroll Region for Inventory Grid (4 columns, row_h = 258)
    scrolls = [
        {
            "id": "inv_grid_scroll",
            "rect": [12, 186, 1216, 524],
            "count_bind": "totk.inv.count",
            "cols": 4,
            "row_h": 258,
            "fling": True,
            "friction": 0.12,
            "bar": "#FF3CE8B5",
            "bar_track": "#33111A20",
            "bar_w": 8,
            "reset_bind": "totk.inv.tab",
            "follow_bind": "totk.inv.selected",
        }
    ]

    # Repeating templates for item cards in ScrollRegion (up to 120 items)
    # Card size: 298 x 248. Strict horizontal split: Left (x=24..112) vs Right (x=120..306)
    w.extend([
        # 1. Card Base Rect
        {
            "type": "rect",
            "rect": [16, 190, 298, 248],
            "bg": PANEL_BG,
            "color": GOLD_DIM,
            "frame": 2,
            "scroll": "inv_grid_scroll",
            "repeat": 120,
            "repeat_bind": "totk.inv.count",
            "repeat_cols": 4,
            "repeat_dx": 306,
            "repeat_row_dy": 258,
            "need_bind": "totk.inv.item.{i}.vis",
            "on_tap": "inv_select",
            "payload": "{i}",
        },
        # 2. Selected Card Frame (Cyan highlight)
        {
            "type": "rect",
            "rect": [16, 190, 298, 248],
            "bg": "#1A3CE8B5",
            "color": ZONAI_TEAL,
            "frame": 3,
            "scroll": "inv_grid_scroll",
            "repeat": 120,
            "repeat_bind": "totk.inv.count",
            "repeat_cols": 4,
            "repeat_dx": 306,
            "repeat_row_dy": 258,
            "need_bind": "totk.inv.item.{i}.sel",
            "on_tap": "inv_select",
            "payload": "{i}",
        },
        # 3. Item Icon Image (Strictly on the left: x=24, w=88, h=88)
        {
            "type": "image",
            "rect": [24, 200, 88, 88],
            "src_bind": "totk.inv.item.{i}.icon",
            "scroll": "inv_grid_scroll",
            "repeat": 120,
            "repeat_bind": "totk.inv.count",
            "repeat_cols": 4,
            "repeat_dx": 306,
            "repeat_row_dy": 258,
            "need_bind": "totk.inv.item.{i}.vis",
            "on_tap": "inv_select",
            "payload": "{i}",
        },
        # 4. Amalgame Badge Corner Frame (If item has fuse attachment - enlarged 56x56)
        {
            "type": "rect",
            "rect": [58, 234, 56, 56],
            "bg": "#EE111A20",
            "color": GOLD_BORDER,
            "frame": 2,
            "scroll": "inv_grid_scroll",
            "repeat": 120,
            "repeat_bind": "totk.inv.count",
            "repeat_cols": 4,
            "repeat_dx": 306,
            "repeat_row_dy": 258,
            "need_bind": "totk.inv.item.{i}.has_fuse",
            "on_tap": "inv_select",
            "payload": "{i}",
        },
        # 5. Amalgame Badge Icon Image (enlarged 50x50)
        {
            "type": "image",
            "rect": [61, 237, 50, 50],
            "src_bind": "totk.inv.item.{i}.fuse_icon",
            "scroll": "inv_grid_scroll",
            "repeat": 120,
            "repeat_bind": "totk.inv.count",
            "repeat_cols": 4,
            "repeat_dx": 306,
            "repeat_row_dy": 258,
            "need_bind": "totk.inv.item.{i}.has_fuse",
            "on_tap": "inv_select",
            "payload": "{i}",
        },
        # 6. Equipped Badge Rect (When equipped)
        {
            "type": "rect",
            "rect": [24, 298, 88, 30],
            "bg": EQUIP_BG,
            "color": GOLD_BORDER,
            "frame": 1,
            "scroll": "inv_grid_scroll",
            "repeat": 120,
            "repeat_bind": "totk.inv.count",
            "repeat_cols": 4,
            "repeat_dx": 306,
            "repeat_row_dy": 258,
            "need_bind": "totk.inv.item.{i}.eq",
            "on_tap": "inv_select",
            "payload": "{i}",
        },
        # 7. Equipped Badge Label
        {
            "type": "label",
            "rect": [68, 305, 84, 0],
            "text": "ÉQUIPÉ",
            "text_scale": 2,
            "align": "center",
            "color": EQUIP_TXT,
            "scroll": "inv_grid_scroll",
            "repeat": 120,
            "repeat_bind": "totk.inv.count",
            "repeat_cols": 4,
            "repeat_dx": 306,
            "repeat_row_dy": 258,
            "need_bind": "totk.inv.item.{i}.eq",
            "on_tap": "inv_select",
            "payload": "{i}",
        },
        # 8. Equip Button on Card (When NOT equipped and in Weapon/Bow/Shield/Armor tabs - direct 1-tap equip!)
        {
            "type": "rect",
            "rect": [24, 336, 88, 32],
            "bg": "#223CE8B5",
            "color": ZONAI_TEAL,
            "frame": 1,
            "scroll": "inv_grid_scroll",
            "repeat": 120,
            "repeat_bind": "totk.inv.count",
            "repeat_cols": 4,
            "repeat_dx": 306,
            "repeat_row_dy": 258,
            "need_bind": "totk.inv.item.{i}.can_eq",
            "on_tap": "inv_equip_{i}",
        },
        {
            "type": "label",
            "rect": [68, 344, 84, 0],
            "text": "ÉQUIPER",
            "text_scale": 2,
            "align": "center",
            "color": ZONAI_TEAL,
            "scroll": "inv_grid_scroll",
            "repeat": 120,
            "repeat_bind": "totk.inv.count",
            "repeat_cols": 4,
            "repeat_dx": 306,
            "repeat_row_dy": 258,
            "need_bind": "totk.inv.item.{i}.can_eq",
            "on_tap": "inv_equip_{i}",
        },
        # 9. Item Name Label (Strictly on the right: x=120..306, max_lines=2)
        {
            "type": "label",
            "rect": [120, 200, 186, 0],
            "bind_text": "totk.inv.item.{i}.name",
            "text_scale": 3,
            "align": "left",
            "color": CREAM_TEXT,
            "wrap_width": 182,
            "max_lines": 2,
            "scroll": "inv_grid_scroll",
            "repeat": 120,
            "repeat_bind": "totk.inv.count",
            "repeat_cols": 4,
            "repeat_dx": 306,
            "repeat_row_dy": 258,
            "need_bind": "totk.inv.item.{i}.vis",
            "on_tap": "inv_select",
            "payload": "{i}",
        },
        # 10. Item Attack / Guard / Value Stat
        {
            "type": "label",
            "rect": [120, 252, 186, 0],
            "bind_text": "totk.inv.item.{i}.val",
            "text_scale": 3,
            "align": "left",
            "color": ZONAI_TEAL,
            "scroll": "inv_grid_scroll",
            "repeat": 120,
            "repeat_bind": "totk.inv.count",
            "repeat_cols": 4,
            "repeat_dx": 306,
            "repeat_row_dy": 258,
            "need_bind": "totk.inv.item.{i}.vis",
            "on_tap": "inv_select",
            "payload": "{i}",
        },
        # 11. Normal Durability Progress Bar (Teal)
        {
            "type": "bar",
            "rect": [120, 284, 182, 12],
            "bind": "totk.inv.item.{i}.dur_pct",
            "max": 100,
            "bg": "#33111A20",
            "color": ZONAI_TEAL,
            "frame": 1,
            "scroll": "inv_grid_scroll",
            "repeat": 120,
            "repeat_bind": "totk.inv.count",
            "repeat_cols": 4,
            "repeat_dx": 306,
            "repeat_row_dy": 258,
            "need_bind": "!totk.inv.item.{i}.is_breaking",
            "on_tap": "inv_select",
            "payload": "{i}",
        },
        # 12. Breaking Durability Progress Bar (Red Critical)
        {
            "type": "bar",
            "rect": [120, 284, 182, 12],
            "bind": "totk.inv.item.{i}.dur_pct",
            "max": 100,
            "bg": CRIT_BG,
            "color": CRIT_RED,
            "frame": 1,
            "scroll": "inv_grid_scroll",
            "repeat": 120,
            "repeat_bind": "totk.inv.count",
            "repeat_cols": 4,
            "repeat_dx": 306,
            "repeat_row_dy": 258,
            "need_bind": "totk.inv.item.{i}.is_breaking",
            "on_tap": "inv_select",
            "payload": "{i}",
        },
        # 13. Durability Text Label (Numeric DUR. cur/max)
        {
            "type": "label",
            "rect": [120, 304, 186, 0],
            "bind_text": "totk.inv.item.{i}.dur_text",
            "text_scale": 2,
            "align": "left",
            "color": SUB_TEXT,
            "scroll": "inv_grid_scroll",
            "repeat": 120,
            "repeat_bind": "totk.inv.count",
            "repeat_cols": 4,
            "repeat_dx": 306,
            "repeat_row_dy": 258,
            "need_bind": "totk.inv.item.{i}.vis",
            "on_tap": "inv_select",
            "payload": "{i}",
        },
        # 14. Tap Hint
        {
            "type": "label",
            "rect": [120, 342, 186, 0],
            "text": "TOUCHER = DÉTAILS",
            "text_scale": 2,
            "align": "left",
            "color": GOLD_DIM,
            "scroll": "inv_grid_scroll",
            "repeat": 120,
            "repeat_bind": "totk.inv.count",
            "repeat_cols": 4,
            "repeat_dx": 306,
            "repeat_row_dy": 258,
            "need_bind": "totk.inv.item.{i}.vis",
            "on_tap": "inv_select",
            "payload": "{i}",
        },
    ])

    # Bottom Area: Selected Item Details Pane (full width w=1208, y=718..1068, h=350)
    w.extend([
        {"type": "rect", "rect": [16, 718, 1208, 350], "bg": PANEL_BG, "color": GOLD_BORDER, "frame": 2},
        {"type": "image", "rect": [44, 744, 160, 160], "src_bind": "totk.inv.detail.icon"},
        # Detail Fuse Badge (enlarged 84x84 frame / 76x76 icon)
        {"type": "rect", "rect": [124, 824, 84, 84], "bg": "#EE111A20", "color": GOLD_BORDER, "frame": 2, "need_bind": "totk.inv.detail.has_fuse"},
        {"type": "image", "rect": [128, 828, 76, 76], "src_bind": "totk.inv.detail.fuse_icon", "need_bind": "totk.inv.detail.has_fuse"},

        {"type": "label", "rect": [232, 736, 680, 0], "bind_text": "totk.inv.detail.name", "text_scale": 4, "align": "left", "color": GOLD_BORDER},
        {"type": "label", "rect": [232, 788, 680, 0], "bind_text": "totk.inv.detail.stat", "text_scale": 3, "align": "left", "color": ZONAI_TEAL},
        {"type": "label", "rect": [232, 836, 680, 0], "bind_text": "totk.inv.detail.desc", "text_scale": 3, "align": "left", "color": CREAM_TEXT, "wrap_width": 670, "max_lines": 3},

        # Right info badge in details card
        {"type": "rect", "rect": [940, 736, 260, 100], "bg": PANEL_CARD, "color": GOLD_DIM, "frame": 2},
        {"type": "label", "rect": [1070, 752, 240, 0], "text": "SACOCHE", "text_scale": 3, "align": "center", "color": GOLD_BORDER},
        {"type": "label", "rect": [1070, 792, 240, 0], "bind_text": "totk.inv.page_text", "text_scale": 3, "align": "center", "color": ZONAI_TEAL},

        # Equip action / state button
        {"type": "rect", "rect": [940, 856, 260, 56], "bg": EQUIP_BG, "color": GOLD_BORDER, "frame": 2, "on_tap": "inv_equip_selected"},
        {"type": "label", "rect": [1070, 872, 240, 0], "bind_text": "totk.inv.detail.equip_label", "text_scale": 3, "align": "center", "color": EQUIP_TXT, "on_tap": "inv_equip_selected"},

        # Manual in-game refresh button (+ menu pulse)
        {"type": "rect", "rect": [940, 920, 260, 36], "bg": "#1A2E28", "color": ZONAI_TEAL, "frame": 2, "on_tap": "act_pulse_menu"},
        {"type": "label", "rect": [1070, 930, 240, 0], "text": "ACTUALISER EN JEU (+)", "text_scale": 2, "align": "center", "color": ZONAI_TEAL, "on_tap": "act_pulse_menu"},

        # Scrollbar navigation tip
        {"type": "label", "rect": [1070, 966, 260, 0], "text": "< GLISSER AU DOIGT / SCROLLBAR >", "text_scale": 2, "align": "center", "color": SUB_TEXT},
    ])

    return {
        "id": "inventory",
        "scrolls": scrolls,
        "widgets": w
    }

def build_quests_page():
    w = nav_bar_widgets("quests")

    qtabs = [
        (0, "QUÊTES PRINCIPALES",   16),
        (1, "SANCTUAIRES",          320),
        (2, "MISSIONS D'AVENTURE",  624),
        (3, "QUÊTES SECONDAIRES",   928),
    ]
    for qidx, qlabel, qx in qtabs:
        w.extend([
            {"type": "rect", "rect": [qx, 106, 296, 76], "bg": PANEL_CARD, "color": GOLD_BORDER, "frame": 2, "on_tap": f"quest_tab_{qidx}"},
            {"type": "label", "rect": [qx + 148, 132, 280, 0], "text": qlabel, "text_scale": 3, "align": "center", "color": CREAM_TEXT, "on_tap": f"quest_tab_{qidx}"},
        ])

    # Quest List Continuous Scroll Region (x=16, y=194, w=580, h=740)
    scrolls = [
        {
            "id": "quest_list_scroll",
            "rect": [16, 194, 580, 740],
            "count_bind": "totk.quest.count",
            "cols": 1,
            "row_h": 122,
            "fling": True,
            "friction": 0.12,
            "bar": "#FF3CE8B5",
            "bar_track": "#33111A20",
            "bar_w": 6,
            "reset_bind": "totk.quest.tab",
            "follow_bind": "totk.quest.selected",
        }
    ]

    # Repeating templates for Quest rows (up to 60 quests)
    w.extend([
        # 1. State-specific Card backgrounds:
        # - Done: dark muted slate/gray
        {
            "type": "rect",
            "rect": [28, 204, 556, 110],
            "bg": "#FF10161A",
            "color": "#FF2C3E4A",
            "frame": 2,
            "scroll": "quest_list_scroll",
            "repeat": 60,
            "repeat_bind": "totk.quest.count",
            "repeat_cols": 1,
            "repeat_row_dy": 122,
            "need_bind": "totk.quest.item.{i}.is_done",
            "on_tap": "quest_select",
            "payload": "{i}",
        },
        # - Active: warm rich gold border and glow
        {
            "type": "rect",
            "rect": [28, 204, 556, 110],
            "bg": "#FF2A2210",
            "color": "#FFFFD43F",
            "frame": 2,
            "scroll": "quest_list_scroll",
            "repeat": 60,
            "repeat_bind": "totk.quest.count",
            "repeat_cols": 1,
            "repeat_row_dy": 122,
            "need_bind": "totk.quest.item.{i}.is_active",
            "on_tap": "quest_select",
            "payload": "{i}",
        },
        # - Ready (unstarted): neutral dark stone
        {
            "type": "rect",
            "rect": [28, 204, 556, 110],
            "bg": "#FF151920",
            "color": "#FF3A4650",
            "frame": 2,
            "scroll": "quest_list_scroll",
            "repeat": 60,
            "repeat_bind": "totk.quest.count",
            "repeat_cols": 1,
            "repeat_row_dy": 122,
            "need_bind": "totk.quest.item.{i}.is_ready",
            "on_tap": "quest_select",
            "payload": "{i}",
        },
        # Selection Highlight (Zonai cyan):
        {
            "type": "rect",
            "rect": [28, 204, 556, 110],
            "bg": "#00000000",
            "color": ZONAI_TEAL,
            "frame": 3,
            "scroll": "quest_list_scroll",
            "repeat": 60,
            "repeat_bind": "totk.quest.count",
            "repeat_cols": 1,
            "repeat_row_dy": 122,
            "need_bind": "totk.quest.item.{i}.sel",
            "on_tap": "quest_select",
            "payload": "{i}",
        },

        # 2. State-specific Icons:
        {
            "type": "image",
            "rect": [42, 226, 66, 66],
            "src": "module:totk:ui/marker_korok_found",
            "scroll": "quest_list_scroll",
            "repeat": 60,
            "repeat_bind": "totk.quest.count",
            "repeat_cols": 1,
            "repeat_row_dy": 122,
            "need_bind": "totk.quest.item.{i}.is_done",
            "on_tap": "quest_select",
            "payload": "{i}",
        },
        {
            "type": "image",
            "rect": [42, 226, 66, 66],
            "src": "module:totk:ui/marker_tear",
            "scroll": "quest_list_scroll",
            "repeat": 60,
            "repeat_bind": "totk.quest.count",
            "repeat_cols": 1,
            "repeat_row_dy": 122,
            "need_bind": "totk.quest.item.{i}.is_active",
            "on_tap": "quest_select",
            "payload": "{i}",
        },
        {
            "type": "image",
            "rect": [42, 226, 66, 66],
            "src": "module:totk:ui/icon_heart_empty",
            "scroll": "quest_list_scroll",
            "repeat": 60,
            "repeat_bind": "totk.quest.count",
            "repeat_cols": 1,
            "repeat_row_dy": 122,
            "need_bind": "totk.quest.item.{i}.is_ready",
            "on_tap": "quest_select",
            "payload": "{i}",
        },

        # 3. State-specific Quest Names (distinct colors, larger text_scale=4):
        # - Done: grayed out
        {
            "type": "label",
            "rect": [122, 218, 448, 0],
            "bind_text": "totk.quest.item.{i}.name",
            "text_scale": 4,
            "align": "left",
            "wrap_width": 444,
            "max_lines": 1,
            "color": "#FF7E8C96",
            "scroll": "quest_list_scroll",
            "repeat": 60,
            "repeat_bind": "totk.quest.count",
            "repeat_cols": 1,
            "repeat_row_dy": 122,
            "need_bind": "totk.quest.item.{i}.is_done",
            "on_tap": "quest_select",
            "payload": "{i}",
        },
        # - Active: bright white
        {
            "type": "label",
            "rect": [122, 218, 448, 0],
            "bind_text": "totk.quest.item.{i}.name",
            "text_scale": 4,
            "align": "left",
            "wrap_width": 444,
            "max_lines": 1,
            "color": "#FFFFFFFF",
            "scroll": "quest_list_scroll",
            "repeat": 60,
            "repeat_bind": "totk.quest.count",
            "repeat_cols": 1,
            "repeat_row_dy": 122,
            "need_bind": "totk.quest.item.{i}.is_active",
            "on_tap": "quest_select",
            "payload": "{i}",
        },
        # - Ready: warm parchment
        {
            "type": "label",
            "rect": [122, 218, 448, 0],
            "bind_text": "totk.quest.item.{i}.name",
            "text_scale": 4,
            "align": "left",
            "wrap_width": 444,
            "max_lines": 1,
            "color": "#FFD0C8B8",
            "scroll": "quest_list_scroll",
            "repeat": 60,
            "repeat_bind": "totk.quest.count",
            "repeat_cols": 1,
            "repeat_row_dy": 122,
            "need_bind": "totk.quest.item.{i}.is_ready",
            "on_tap": "quest_select",
            "payload": "{i}",
        },

        # 4. State-specific Status Labels:
        # - Done:
        {
            "type": "label",
            "rect": [122, 268, 448, 0],
            "text": "TERMINÉE",
            "text_scale": 3,
            "align": "left",
            "color": "#FF607078",
            "scroll": "quest_list_scroll",
            "repeat": 60,
            "repeat_bind": "totk.quest.count",
            "repeat_cols": 1,
            "repeat_row_dy": 122,
            "need_bind": "totk.quest.item.{i}.is_done",
            "on_tap": "quest_select",
            "payload": "{i}",
        },
        # - Active:
        {
            "type": "label",
            "rect": [122, 268, 448, 0],
            "text": "EN COURS",
            "text_scale": 3,
            "align": "left",
            "color": "#FFFFD43F",
            "scroll": "quest_list_scroll",
            "repeat": 60,
            "repeat_bind": "totk.quest.count",
            "repeat_cols": 1,
            "repeat_row_dy": 122,
            "need_bind": "totk.quest.item.{i}.is_active",
            "on_tap": "quest_select",
            "payload": "{i}",
        },
        # - Ready:
        {
            "type": "label",
            "rect": [122, 268, 448, 0],
            "text": "NON COMMENCÉE",
            "text_scale": 3,
            "align": "left",
            "color": "#FF7A8490",
            "scroll": "quest_list_scroll",
            "repeat": 60,
            "repeat_bind": "totk.quest.count",
            "repeat_cols": 1,
            "repeat_row_dy": 122,
            "need_bind": "totk.quest.item.{i}.is_ready",
            "on_tap": "quest_select",
            "payload": "{i}",
        },
    ])

    # Bottom info badge
    w.extend([
        {"type": "rect", "rect": [28, 952, 556, 96], "bg": PANEL_CARD, "color": ZONAI_TEAL, "frame": 2},
        {"type": "label", "rect": [306, 968, 540, 0], "bind_text": "totk.quest.page_text", "text_scale": 3, "align": "center", "color": GOLD_BORDER},
        {"type": "label", "rect": [306, 1008, 540, 0], "text": "< GLISSER AU DOIGT / SCROLLBAR >", "text_scale": 2, "align": "center", "color": ZONAI_TEAL},
    ])

    # Right Quest Detail Panel (x=610, y=194, w=614, h=870)
    w.extend([
        {"type": "rect", "rect": [610, 194, 614, 870], "bg": PANEL_BG, "color": GOLD_BORDER, "frame": 2},
        {"type": "rect", "rect": [626, 212, 582, 134], "bg": PANEL_CARD, "color": ZONAI_TEAL, "frame": 2},
        {"type": "image", "rect": [642, 236, 84, 84], "src": "module:totk:ui/marker_tear"},
        {"type": "label", "rect": [742, 228, 452, 0], "bind_text": "totk.quest.detail.name", "text_scale": 4, "align": "left", "color": GOLD_BORDER, "wrap_width": 448, "max_lines": 2},
        {"type": "label", "rect": [742, 304, 452, 0], "bind_text": "totk.quest.detail.status", "text_scale": 3, "align": "left", "color": ZONAI_TEAL},
        {"type": "label", "rect": [636, 368, 560, 0], "text": "JOURNAL DE PRU'HA :", "text_scale": 4, "align": "left", "color": ZONAI_TEAL},
        {"type": "label", "rect": [636, 422, 560, 0], "bind_text": "totk.quest.detail.desc", "text_scale": 4, "align": "left", "color": CREAM_TEXT, "wrap_width": 556, "max_lines": 10},
    ])

    return {
        "id": "quests",
        "scrolls": scrolls,
        "widgets": w
    }

def build_manifest():
    with open(SO_PATH, "rb") as f:
        so_sha256 = hashlib.sha256(f.read()).hexdigest()

    with open(DATA_JSON, "r", encoding="utf-8") as f:
        game_data = json.load(f)

    map_labels = []
    for c in game_data.get("cities", []):
        map_labels.append({
            "text": c["name"],
            "x": float(c["x"]),
            "y": -float(c["z"]),
            "group": "labels",
            "text_scale": 3,
            "color": "#FFFFF4CC",
            "outline": 2,
            "outline_color": "#D8081014"
        })
    for d in game_data.get("dungeons", []):
        map_labels.append({
            "text": d["name"],
            "x": float(d["x"]),
            "y": -float(d["z"]),
            "group": "labels",
            "text_scale": 3,
            "color": "#FF3CE8B5",
            "outline": 2,
            "outline_color": "#D8081014"
        })

    actions = {
        "nav_ready":     {"kind": "page", "page": "ready",     "transition": "fade", "duration_ms": 120},
        "nav_map":       {"kind": "page", "page": "map",       "transition": "fade", "duration_ms": 120},
        "nav_inventory": {"kind": "page", "page": "inventory", "transition": "fade", "duration_ms": 120},
        "nav_quests":    {"kind": "page", "page": "quests",    "transition": "fade", "duration_ms": 120},

        "open_inv_weapons": {"kind": "page", "page": "inventory", "transition": "fade", "duration_ms": 120},
        "open_inv_bows":    {"kind": "page", "page": "inventory", "transition": "fade", "duration_ms": 120},
        "open_inv_shields": {"kind": "page", "page": "inventory", "transition": "fade", "duration_ms": 120},

        "layer_surface":  {"kind": "module", "action": "set_layer", "argument": 0},
        "layer_sky":      {"kind": "module", "action": "set_layer", "argument": 1},
        "layer_depths":   {"kind": "module", "action": "set_layer", "argument": 2},
        "map_reset_view": {"kind": "view_reset", "view": "totk_full_map"},
        "map_marker":     {"kind": "module", "action": "map_marker", "argument": "$payload"},
        "map_teleport":   {"kind": "module", "action": "map_teleport", "argument": 1},
        "toggle_battery": {"kind": "module", "action": "toggle_battery", "argument": 0},

        "act_heal_full":   {"kind": "module", "action": "heal_full",    "argument": 1},
        "act_rupees_plus": {"kind": "module", "action": "rupees_delta", "argument": 1000},

        "inv_select":         {"kind": "module", "action": "inv_select", "argument": "$payload"},
        "quest_select":       {"kind": "module", "action": "quest_select", "argument": "$payload"},
        "inv_prev_page":      {"kind": "module", "action": "inv_scroll_delta", "argument": -1},
        "inv_next_page":      {"kind": "module", "action": "inv_scroll_delta", "argument": 1},
        "inv_scroll_prev":    {"kind": "module", "action": "inv_scroll_delta", "argument": -1},
        "inv_scroll_next":    {"kind": "module", "action": "inv_scroll_delta", "argument": 1},
        "inv_equip":          {"kind": "module", "action": "inv_equip", "argument": "$payload"},
        "inv_equip_selected": {"kind": "module", "action": "inv_equip_selected", "argument": 0},

        "quest_prev_page":    {"kind": "module", "action": "quest_scroll_delta", "argument": -1},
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
    }
    for i in range(120):
        actions[f"inv_sel_{i}"] = {"kind": "module", "action": "inv_select", "argument": i}
        actions[f"inv_equip_{i}"] = {"kind": "module", "action": "inv_equip", "argument": i}
    for i in range(80):
        actions[f"quest_sel_{i}"] = {"kind": "module", "action": "quest_select", "argument": i}
    for i in range(6):
        actions[f"ability_{i}"] = {"kind": "module", "action": "set_ability", "argument": i}
    for i in range(5):
        actions[f"filter_{i}"]  = {"kind": "module", "action": "toggle_filter", "argument": i}
    for i in range(7):
        actions[f"inv_tab_{i}"] = {"kind": "module", "action": "inv_tab", "argument": i}
    for i in range(4):
        actions[f"quest_tab_{i}"] = {"kind": "module", "action": "quest_tab", "argument": i}

    manifest = {
        "format": 1,
        "type": "dual-screen-mod",
        "title_id": "0100F2C0115B6000",
        "name": "Tears of the Kingdom - Tablette Pru'ha",
        "min_runtime": 22,
        "font": "file:totk_font.txt",
        "font_atlas": "module:totk:font/ninP_RodinNTLG-B_DH_003_subset:16",
        "requires_module": True,
        "module": {
            "abi": 1,
            "build_ids": [
                "082CE09B06E33A12",
                "D5AD6AC71EF53E3E",
                "B424BE150A8E7D78",
                "9A10ED9435C06733",
                "6F32C68DD3BC7D77",
                "9B4E43650501A4D4"
            ],
            "libraries": {
                "android-arm64-v8a": {
                    "path": "modules/android-arm64-v8a/0100F2C0115B6000.so",
                    "sha256": so_sha256
                }
            }
        },
        "canvas_w": 1240,
        "canvas_h": 1080,
        "background": BG_DARK,
        "preload": [
            "module:totk:map/surface",
            "module:totk:map/sky",
            "module:totk:map/depths",
            "module:totk:ui/marker_player",
            "module:totk:ui/icon_heart",
            "module:totk:ui/icon_heart_gold",
            "module:totk:ui/icon_heart_empty"
        ],
        "map": {
            "style": {
                "background": "#FF0A0F13"
            },
            "areas": {
                "TotkWorld": {
                    "min": [-6000, -5000],
                    "max": [6000, 5000],
                    "image": "module:totk:map/surface",
                    "no_pin": False,
                    "clamp_view": True,
                    "labels": map_labels,
                    "dynamic_markers": [
                        {
                            "group": "poi",
                            "count": 320,
                            "x": "totk.map.poi.{i}.x",
                            "y": "totk.map.poi.{i}.y",
                            "kind": "totk.map.poi.{i}.kind",
                            "hide_when_kind": -1,
                            "icon_src_bind": "totk.map.poi.{i}.icon",
                            "size": 48,
                            "show_bind": "totk.map.valid"
                        }
                    ]
                }
            }
        },
        "enforce": [
            {"action": "pulse_menu", "every_ms": 1},
            {"action": "pulse_dright", "every_ms": 1},
        ],
        "pages": [
            build_ready_page(),
            build_map_page(),
            build_inventory_page(),
            build_quests_page(),
        ],
        "actions": actions,
    }

    manifest_path = os.path.join(DS_DIR, "manifest.json")
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)

    pkg_meta = {
        "format": 1,
        "type": "dual-screen-mod",
        "title_id": "0100F2C0115B6000",
        "name": "Tears of the Kingdom - Tablette Pru'ha",
        "version": "1.0.0",
        "min_runtime": 14,
        "requires_module": True,
        "module": manifest["module"]
    }
    with open(os.path.join(PKG_DIR, "package.json"), "w", encoding="utf-8") as f:
        json.dump(pkg_meta, f, ensure_ascii=False, indent=2)

    print(f"Manifest written to {manifest_path} (SO sha256={so_sha256[:16]}...)")
    return manifest

def package_zip():
    import subprocess
    import sys
    cmd = [
        sys.executable,
        os.path.join(ROOT, "eden-duo-companions", "tools", "build_dualscreen_package.py"),
        "--package", PKG_DIR,
        "--output", ROOT,
        "--name", "Tears of the Kingdom - Tablette Pru'ha",
        "--version", "1.0.0",
        "--title-id", "0100F2C0115B6000",
        "--module", f"android-arm64-v8a={SO_PATH}",
        "--build-id", "082CE09B06E33A12",
        "--build-id", "D5AD6AC71EF53E3E",
        "--build-id", "B424BE150A8E7D78",
        "--build-id", "9A10ED9435C06733",
        "--build-id", "6F32C68DD3BC7D77",
        "--build-id", "9B4E43650501A4D4",
        "--min-runtime", "14"
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        print("ERROR running build_dualscreen_package.py:", res.stderr)
        raise RuntimeError(res.stderr)
    print("build_dualscreen_package output:", res.stdout.strip())

    built_zip = os.path.join(ROOT, "0100F2C0115B6000.dsmod.zip")
    if os.path.exists(built_zip):
        # Also create the named version
        with open(built_zip, "rb") as src, open(OUT_ZIP, "wb") as dst:
            dst.write(src.read())
        print(f"Verified and duplicated {built_zip} -> {OUT_ZIP}")

if __name__ == "__main__":
    build_manifest()
    package_zip()
