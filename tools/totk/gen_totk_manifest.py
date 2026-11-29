#!/usr/bin/env python3
"""Generate dualscreen/manifest.json and build data JSONs for TOTK Purah Pad Companion."""

from __future__ import annotations

import json
from pathlib import Path

DS_DIR = Path(
    r"d:\Projet IA\Gemini\Mod dual screen zelda totk\eden-duo-companions\packages\TearsOfTheKingdom\dualscreen"
)


def top_status_widgets() -> list[dict]:
    """Shared top status bar widgets (y=0..96) for all 5 pages."""
    return [
        # Full-canvas background (includes top status capsules & bottom dock frame)
        {
            "id": "bg_main",
            "type": "image",
            "rect": [0, 0, 1240, 1080],
            "src": "file:assets/totk_bg_main.png",
        },
        # Capsule 1: Hearts & Stamina (x=18..410) — Tapping heals Link to full!
        {
            "id": "top_hearts_txt",
            "type": "label",
            "rect": [92, 16, 300, 32],
            "text_bind": "totk.hearts.str",
            "text": "15 / 15 CŒURS",
            "text_scale": 5,
            "color": "#FFF6F1E1",
            "outline": "#FF060A08",
            "outline_px": 2,
        },
        {
            "id": "top_hearts_bar",
            "type": "bar",
            "rect": [92, 52, 296, 18],
            "bind": "health_hearts",
            "max_bind": "max_hearts",
            "max": 40,
            "color": "#FFFF4858",
            "bg": "#FF241216",
            "border": 2,
        },
        {
            "id": "top_hearts_hit",
            "type": "button",
            "rect": [18, 10, 392, 74],
            "bg": "#00000000",
            "color": "#00000000",
            "border": 0,
            "on_tap": "mod_heal_full",
            "haptic": "confirm",
        },
        # Capsule 2: Zonai Energy Battery (x=424..826) — Tapping adds +1 battery cell!
        {
            "id": "top_bat_txt",
            "type": "label",
            "rect": [498, 16, 310, 32],
            "text_bind": "totk.battery.str",
            "text": "4 / 8 CELLULES SONEAU",
            "text_scale": 5,
            "color": "#FF5AFFD4",
            "outline": "#FF060A08",
            "outline_px": 2,
        },
        {
            "id": "top_bat_bar",
            "type": "bar",
            "rect": [498, 52, 308, 18],
            "bind": "totk.battery.cells",
            "max": 8,
            "color": "#FF00E8AC",
            "bg": "#FF0E2620",
            "border": 2,
        },
        {
            "id": "top_bat_hit",
            "type": "button",
            "rect": [424, 10, 402, 74],
            "bg": "#00000000",
            "color": "#00000000",
            "border": 0,
            "on_tap": "mod_bat_plus",
            "haptic": "click",
        },
        # Capsule 3: Live Rupees & Zonaite (x=840..1222)
        {
            "id": "top_rupees_val",
            "type": "value",
            "rect": [904, 38, 138, 36],
            "bind": "rupees",
            "text_scale": 6,
            "group": True,
            "color": "#FFF6F1E1",
            "bg": "#00000000",
            "border": 0,
            "outline": "#FF060A08",
            "outline_px": 2,
        },
        {
            "id": "top_zonaite_val",
            "type": "value",
            "rect": [1090, 38, 120, 36],
            "bind": "totk.zonaite",
            "text_scale": 6,
            "group": True,
            "color": "#FF5AFFD4",
            "bg": "#00000000",
            "border": 0,
            "outline": "#FF060A08",
            "outline_px": 2,
        },
    ]


def bottom_nav_widgets(active_page: str) -> list[dict]:
    """5 huge thumb-friendly bottom navigation tabs (232x112 each at y=952)."""
    tabs = [
        ("pruha", 20, "nav_pruha"),
        ("carte", 262, "nav_carte"),
        ("arsenal", 504, "nav_arsenal"),
        ("journal", 746, "nav_journal"),
        ("manette", 988, "nav_manette"),
    ]
    out: list[dict] = []
    for key, x, action in tabs:
        state = "active" if key == active_page else "normal"
        out.append(
            {
                "id": f"tab_img_{key}",
                "type": "image",
                "rect": [x, 952, 232, 112],
                "src": f"file:assets/tab_{key}_{state}.png",
                "on_tap": action,
                "haptic": "click",
            }
        )
    return out


def build_page_pruha() -> dict:
    """Page 1: PRU'HA — 6 Zonai Abilities, Active Banner, Quick D-Pad Bar, GPS & System Menus."""
    widgets = top_status_widgets()

    # Top Active Ability Banner (28, 110, 1184, 118) + Activate (L) button (930, 124, 264, 90)
    widgets.extend(
        [
            {
                "id": "pruha_banner_bg",
                "type": "image",
                "rect": [28, 110, 1184, 118],
                "src": "file:assets/banner_ability_top.png",
            },
            {
                "id": "pruha_active_name",
                "type": "label",
                "rect": [54, 140, 850, 36],
                "text_bind": "totk.ability.name",
                "text": "EMPRISE",
                "text_scale": 6,
                "color": "#FFFFECB2",
                "outline": "#FF060A08",
                "outline_px": 2,
            },
            {
                "id": "pruha_active_desc",
                "type": "label",
                "rect": [54, 184, 860, 28],
                "text_bind": "totk.ability.desc",
                "text": "Saisir, déplacer et assembler tous les objets (L + Stick Droit Haut)",
                "text_scale": 4,
                "color": "#FFD6E6DF",
                "outline": "#FF060A08",
                "outline_px": 2,
            },
            {
                "id": "btn_activate_l",
                "type": "image",
                "rect": [934, 124, 264, 90],
                "src": "file:assets/btn_activate_l.png",
                "on_tap": "pad_l",
                "haptic": "heavy",
            },
        ]
    )

    # 6 Large Ability Cards (380x196 each): tapping selects ability AND sends L + RStick chord!
    ability_defs = [
        (0, "emprise", [28, 244, 380, 196], "act_ability_emprise"),
        (1, "amalgame", [430, 244, 380, 196], "act_ability_amalgame"),
        (2, "infiltration", [832, 244, 380, 196], "act_ability_infiltration"),
        (3, "retro", [28, 456, 380, 196], "act_ability_retro"),
        (4, "duplicata", [430, 456, 380, 196], "act_ability_duplicata"),
        (5, "photo", [832, 456, 380, 196], "act_ability_photo"),
    ]
    for idx, key, rect, act in ability_defs:
        widgets.append(
            {
                "id": f"card_abil_{key}",
                "type": "image",
                "rect": rect,
                "src": f"file:assets/card_ability_{key}.png",
                "select_group": "ability",
                "payload": idx,
                "highlight_src": "file:assets/card_ability_highlight.png",
                "on_tap": act,
                "haptic": "confirm",
            }
        )

    # Quick D-Pad Equipment Row (4 buttons of 284x136 at y=670)
    quick_defs = [
        ("weapons", 28, "pad_dright"),
        ("shields", 328, "pad_dleft"),
        ("materials", 628, "pad_dup"),
        ("whistle", 928, "pad_ddown"),
    ]
    for key, x, act in quick_defs:
        widgets.append(
            {
                "id": f"quick_{key}",
                "type": "image",
                "rect": [x, 670, 284, 136],
                "src": f"file:assets/btn_quick_{key}.png",
                "on_tap": act,
                "haptic": "click",
            }
        )

    # Bottom GPS Telemetry & In-Game Map / Inventory Triggers (y=820, h=108)
    widgets.extend(
        [
            {
                "id": "pruha_gps_box",
                "type": "image",
                "rect": [28, 820, 600, 108],
                "src": "file:assets/box_gps_pruha.png",
                "on_tap": "nav_carte",
            },
            {
                "id": "pruha_gps_layer",
                "type": "label",
                "rect": [52, 850, 550, 28],
                "text_bind": "totk.region.name",
                "text": "Centre d'Hyrule — Fort de Guet  •  Alt. +142 m",
                "text_scale": 4,
                "color": "#FFFFECB2",
                "outline": "#FF060A08",
                "outline_px": 2,
            },
            {
                "id": "pruha_gps_coords",
                "type": "label",
                "rect": [52, 886, 550, 28],
                "text_bind": "totk.coordinates.str",
                "text": "X -0254   Y +0180   Alt. +0142 m",
                "text_scale": 5,
                "color": "#FFF6F1E1",
                "outline": "#FF060A08",
                "outline_px": 2,
            },
            {
                "id": "pruha_btn_minus",
                "type": "image",
                "rect": [644, 820, 276, 108],
                "src": "file:assets/btn_sys_minus.png",
                "on_tap": "pad_minus",
                "haptic": "confirm",
            },
            {
                "id": "pruha_btn_plus",
                "type": "image",
                "rect": [936, 820, 276, 108],
                "src": "file:assets/btn_sys_plus.png",
                "on_tap": "pad_plus",
                "haptic": "confirm",
            },
        ]
    )

    widgets.extend(bottom_nav_widgets("pruha"))
    return {"id": "pruha", "title": "PRU'HA", "widgets": widgets}


def build_page_carte() -> dict:
    """Page 2: CARTE — Interactive 3-Layer Map (Sky, Surface, Depths) with Pan/Zoom & Telemetry."""
    widgets = top_status_widgets()

    widgets.extend(
        [
            # Left column: 3 Large Layer Selector Buttons (310x146)
            {
                "id": "btn_layer_sky",
                "type": "image",
                "rect": [24, 114, 310, 146],
                "src": "file:assets/btn_layer_sky.png",
                "on_tap": "mod_layer_sky",
                "haptic": "confirm",
            },
            {
                "id": "btn_layer_surface",
                "type": "image",
                "rect": [24, 274, 310, 146],
                "src": "file:assets/btn_layer_surface.png",
                "on_tap": "mod_layer_surface",
                "haptic": "confirm",
            },
            {
                "id": "btn_layer_depths",
                "type": "image",
                "rect": [24, 434, 310, 146],
                "src": "file:assets/btn_layer_depths.png",
                "on_tap": "mod_layer_depths",
                "haptic": "confirm",
            },
            # Left column: Reset View (310x100), Open In-Game Map (310x100), Touch Hint (310x108)
            {
                "id": "btn_map_reset",
                "type": "image",
                "rect": [24, 596, 310, 100],
                "src": "file:assets/btn_map_reset_view.png",
                "on_tap": "act_reset_map_view",
                "haptic": "click",
            },
            {
                "id": "btn_map_ingame",
                "type": "image",
                "rect": [24, 708, 310, 100],
                "src": "file:assets/btn_map_open_ingame.png",
                "on_tap": "pad_minus",
                "haptic": "confirm",
            },
            {
                "id": "box_map_hint",
                "type": "image",
                "rect": [24, 820, 310, 108],
                "src": "file:assets/box_map_hint.png",
            },
            # Right area: Interactive Pan & Pinch-Zoom Map Viewport (350, 114, 866, 696)
            {
                "id": "totk_map_view",
                "type": "image",
                "rect": [350, 114, 866, 696],
                "src": "file:assets/map_surface.png",
                "src_bind": "totk.map.layer",
                "src_names": [
                    "file:assets/map_sky.png",
                    "file:assets/map_surface.png",
                    "file:assets/map_depths.png",
                ],
                "src_fade_ms": 180,
                "pan_zoom": True,
                "min_zoom": 1.0,
                "max_zoom": 6.0,
            },
            # Bottom Telemetry Bar under Map (350, 820, 866, 108)
            {
                "id": "bar_map_telem",
                "type": "image",
                "rect": [350, 820, 866, 108],
                "src": "file:assets/bar_map_telemetry.png",
            },
            {
                "id": "map_layer_lbl",
                "type": "label",
                "rect": [378, 836, 420, 32],
                "text_bind": "totk.layer.name",
                "text": "SURFACE D'HYRULE",
                "text_scale": 6,
                "color": "#FFFFECB2",
                "outline": "#FF060A08",
                "outline_px": 2,
            },
            {
                "id": "map_coords_lbl",
                "type": "label",
                "rect": [780, 836, 410, 32],
                "align": "right",
                "text_bind": "totk.coordinates.str",
                "text": "X -0254   Y +0180   Alt. +0142 m",
                "text_scale": 5,
                "color": "#FF5AFFD4",
                "outline": "#FF060A08",
                "outline_px": 2,
            },
            {
                "id": "map_region_lbl",
                "type": "label",
                "rect": [378, 880, 810, 28],
                "text_bind": "totk.region.name",
                "text": "Centre d'Hyrule — Fort de Guet  •  Alt. +142 m",
                "text_scale": 4,
                "color": "#FFD6E6DF",
                "outline": "#FF060A08",
                "outline_px": 2,
            },
        ]
    )

    widgets.extend(bottom_nav_widgets("carte"))
    return {"id": "carte", "title": "CARTE", "widgets": widgets}


def build_page_arsenal() -> dict:
    """Page 3: ARSENAL — Quick D-Pad Equipment, Interactive Hearts/Battery & 4 Resource Cards."""
    widgets = top_status_widgets()

    # Row 1: 4 Large Equipment Triggers (284x176 at y=114)
    arsenal_top = [
        ("weapons", 28, "btn_arsenal_weapons.png", "pad_dright"),
        ("shields", 328, "btn_arsenal_shields.png", "pad_dleft"),
        ("materials", 628, "btn_arsenal_materials.png", "pad_dup"),
        ("plus", 928, "btn_arsenal_plus.png", "pad_plus"),
    ]
    for key, x, asset, act in arsenal_top:
        widgets.append(
            {
                "id": f"ars_top_{key}",
                "type": "image",
                "rect": [x, 114, 284, 176],
                "src": f"file:assets/{asset}",
                "on_tap": act,
                "haptic": "confirm",
            }
        )

    # Row 2: Vitality Card (28, 308, 580, 290) & Battery Card (632, 308, 580, 290)
    widgets.extend(
        [
            # Vitality Card
            {
                "id": "card_ars_vit",
                "type": "image",
                "rect": [28, 308, 580, 290],
                "src": "file:assets/card_arsenal_vitality.png",
            },
            {
                "id": "vit_hearts_lbl",
                "type": "label",
                "rect": [56, 114 + 290, 520, 36],
                "text_bind": "totk.hearts.str",
                "text": "15 / 15 CŒURS",
                "text_scale": 6,
                "color": "#FFFFECB2",
                "outline": "#FF060A08",
                "outline_px": 2,
            },
            {
                "id": "vit_hearts_bar",
                "type": "bar",
                "rect": [56, 448, 524, 28],
                "bind": "health_hearts",
                "max_bind": "max_hearts",
                "max": 40,
                "color": "#FFFF4858",
                "bg": "#FF241216",
                "border": 2,
            },
            {
                "id": "btn_hp_minus",
                "type": "image",
                "rect": [48, 494, 172, 86],
                "src": "file:assets/btn_stat_minus1.png",
                "on_tap": "mod_hp_minus",
                "haptic": "click",
            },
            {
                "id": "btn_hp_plus",
                "type": "image",
                "rect": [232, 494, 172, 86],
                "src": "file:assets/btn_stat_plus1.png",
                "on_tap": "mod_hp_plus",
                "haptic": "click",
            },
            {
                "id": "btn_hp_heal",
                "type": "image",
                "rect": [416, 494, 172, 86],
                "src": "file:assets/btn_stat_heal_max.png",
                "on_tap": "mod_heal_full",
                "haptic": "confirm",
            },
            # Battery Card
            {
                "id": "card_ars_bat",
                "type": "image",
                "rect": [632, 308, 580, 290],
                "src": "file:assets/card_arsenal_battery.png",
            },
            {
                "id": "bat_cells_lbl",
                "type": "label",
                "rect": [660, 404, 520, 36],
                "text_bind": "totk.battery.str",
                "text": "4 / 8 CELLULES SONEAU",
                "text_scale": 6,
                "color": "#FF5AFFD4",
                "outline": "#FF060A08",
                "outline_px": 2,
            },
            {
                "id": "bat_cells_bar",
                "type": "bar",
                "rect": [660, 448, 524, 28],
                "bind": "totk.battery.cells",
                "max": 8,
                "color": "#FF00E8AC",
                "bg": "#FF0E2620",
                "border": 2,
            },
            {
                "id": "btn_bat_minus",
                "type": "image",
                "rect": [652, 494, 172, 86],
                "src": "file:assets/btn_stat_minus1.png",
                "on_tap": "mod_bat_minus",
                "haptic": "click",
            },
            {
                "id": "btn_bat_plus",
                "type": "image",
                "rect": [836, 494, 172, 86],
                "src": "file:assets/btn_stat_plus1.png",
                "on_tap": "mod_bat_plus",
                "haptic": "click",
            },
            {
                "id": "btn_bat_max",
                "type": "image",
                "rect": [1020, 494, 172, 86],
                "src": "file:assets/btn_stat_bat_max.png",
                "on_tap": "mod_bat_max",
                "haptic": "confirm",
            },
        ]
    )

    # Row 3: 4 Interactive Resource Cards (284x310 at y=616)
    res_defs = [
        ("rupees", 28, "rupees", "#FF55F588", "mod_rupees_sub", "mod_rupees_add"),
        ("zonaite", 328, "totk.zonaite", "#FF5AFFD4", "mod_zonaite_sub", "mod_zonaite_add"),
        ("poes", 628, "totk.poes", "#FF82D7FF", "mod_poes_sub", "mod_poes_add"),
        ("arrows", 928, "totk.arrows", "#FFFFECB2", "mod_arrows_sub", "mod_arrows_add"),
    ]
    for key, x, bind_key, col, act_sub, act_add in res_defs:
        widgets.extend(
            [
                {
                    "id": f"card_res_{key}",
                    "type": "image",
                    "rect": [x, 616, 284, 310],
                    "src": f"file:assets/card_res_{key}.png",
                },
                {
                    "id": f"val_res_{key}",
                    "type": "value",
                    "rect": [x + 20, 774, 244, 44],
                    "bind": bind_key,
                    "align": "center",
                    "group": True,
                    "text_scale": 7,
                    "color": col,
                    "bg": "#00000000",
                    "border": 0,
                    "outline": "#FF060A08",
                    "outline_px": 2,
                },
                {
                    "id": f"btn_res_sub_{key}",
                    "type": "image",
                    "rect": [x + 14, 830, 122, 80],
                    "src": "file:assets/btn_res_sub.png",
                    "on_tap": act_sub,
                    "haptic": "click",
                },
                {
                    "id": f"btn_res_add_{key}",
                    "type": "image",
                    "rect": [x + 148, 830, 122, 80],
                    "src": "file:assets/btn_res_add.png",
                    "on_tap": act_add,
                    "haptic": "click",
                },
            ]
        )

    widgets.extend(bottom_nav_widgets("arsenal"))
    return {"id": "arsenal", "title": "ARSENAL", "widgets": widgets}


def build_page_journal() -> dict:
    """Page 4: JOURNAL — Interactive Completion Trackers (Shrines, Lightroots, Towers, Tears, Koroks) & 5 Sages."""
    widgets = top_status_widgets()

    # 4 Tracker Cards (580x180)
    track_defs = [
        ("shrines", 28, 114, "totk.shrines", 152, "#FF00E8AC", "mod_shrines_m1", "mod_shrines_p1"),
        ("lightroots", 632, 114, "totk.lightroots", 120, "#FF5AFFD4", "mod_roots_m1", "mod_roots_p1"),
        ("towers", 28, 310, "totk.towers", 15, "#FFFFECB2", "mod_towers_m1", "mod_towers_p1"),
        ("tears", 632, 310, "totk.tears", 12, "#FF82D7FF", "mod_tears_m1", "mod_tears_p1"),
    ]
    for key, x, y, bind_k, max_v, col, act_m, act_p in track_defs:
        widgets.extend(
            [
                {
                    "id": f"card_trk_{key}",
                    "type": "image",
                    "rect": [x, y, 580, 180],
                    "src": f"file:assets/card_track_{key}.png",
                },
                {
                    "id": f"val_trk_{key}",
                    "type": "value",
                    "rect": [x + 28, y + 92, 300, 38],
                    "bind": bind_k,
                    "max": max_v,
                    "max_sep": " / ",
                    "text_scale": 6,
                    "color": col,
                    "bg": "#00000000",
                    "border": 0,
                    "outline": "#FF060A08",
                    "outline_px": 2,
                },
                {
                    "id": f"bar_trk_{key}",
                    "type": "bar",
                    "rect": [x + 28, y + 140, 304, 20],
                    "bind": bind_k,
                    "max": max_v,
                    "color": col,
                    "bg": "#FF0E1B16",
                    "border": 2,
                },
                {
                    "id": f"btn_trk_m_{key}",
                    "type": "image",
                    "rect": [x + 350, y + 88, 104, 76],
                    "src": "file:assets/btn_trk_m1.png",
                    "on_tap": act_m,
                    "haptic": "click",
                },
                {
                    "id": f"btn_trk_p_{key}",
                    "type": "image",
                    "rect": [x + 462, y + 88, 104, 76],
                    "src": "file:assets/btn_trk_p1.png",
                    "on_tap": act_p,
                    "haptic": "click",
                },
            ]
        )

    # Wide Korok Seed Tracker Card (28, 506, 1184, 168)
    widgets.extend(
        [
            {
                "id": "card_trk_koroks",
                "type": "image",
                "rect": [28, 506, 1184, 168],
                "src": "file:assets/card_track_koroks.png",
            },
            {
                "id": "val_trk_koroks",
                "type": "value",
                "rect": [56, 594, 340, 38],
                "bind": "totk.koroks",
                "max": 1000,
                "max_sep": " / ",
                "text_scale": 6,
                "color": "#FFFFECB2",
                "bg": "#00000000",
                "border": 0,
                "outline": "#FF060A08",
                "outline_px": 2,
            },
            {
                "id": "bar_trk_koroks",
                "type": "bar",
                "rect": [360, 604, 480, 24],
                "bind": "totk.koroks",
                "max": 1000,
                "color": "#FFE8D191",
                "bg": "#FF0E1B16",
                "border": 2,
            },
            {
                "id": "btn_korok_m1",
                "type": "image",
                "rect": [862, 578, 104, 76],
                "src": "file:assets/btn_trk_m1.png",
                "on_tap": "mod_koroks_m1",
                "haptic": "click",
            },
            {
                "id": "btn_korok_p1",
                "type": "image",
                "rect": [974, 578, 104, 76],
                "src": "file:assets/btn_trk_p1.png",
                "on_tap": "mod_koroks_p1",
                "haptic": "click",
            },
            {
                "id": "btn_korok_p10",
                "type": "image",
                "rect": [1086, 578, 104, 76],
                "src": "file:assets/btn_trk_p10.png",
                "on_tap": "mod_koroks_p10",
                "haptic": "confirm",
            },
        ]
    )

    # Row of 5 Interactive Sage Vow Medallions (224x230 at y=694)
    sages = [
        ("tulin", 28, "@flag:sage_tulin", "toggle_sage_tulin"),
        ("yunobo", 268, "@flag:sage_yunobo", "toggle_sage_yunobo"),
        ("sidon", 508, "@flag:sage_sidon", "toggle_sage_sidon"),
        ("riju", 748, "@flag:sage_riju", "toggle_sage_riju"),
        ("mineru", 988, "@flag:sage_mineru", "toggle_sage_mineru"),
    ]
    for key, x, flag_bind, act in sages:
        widgets.append(
            {
                "id": f"sage_card_{key}",
                "type": "image",
                "rect": [x, 694, 224, 230],
                "src": f"file:assets/sage_{key}_on.png",
                "src_bind": flag_bind,
                "src_names": [
                    f"file:assets/sage_{key}_off.png",
                    f"file:assets/sage_{key}_on.png",
                ],
                "on_tap": act,
                "haptic": "confirm",
            }
        )

    widgets.extend(bottom_nav_widgets("journal"))
    return {"id": "journal", "title": "JOURNAL", "widgets": widgets}


def build_page_manette() -> dict:
    """Page 5: MANETTE — Huge Tactile Direct In-Game Controller Pad for 5-inch 4:3 Screen."""
    widgets = top_status_widgets()

    # Row 1: Shoulder & Trigger Buttons (284x186 at y=114)
    for key, x, act in [
        ("zl", 28, "pad_zl"),
        ("l", 328, "pad_l"),
        ("r", 628, "pad_r"),
        ("zr", 928, "pad_zr"),
    ]:
        widgets.append(
            {
                "id": f"pad_btn_{key}",
                "type": "image",
                "rect": [x, 114, 284, 186],
                "src": f"file:assets/pad_{key}.png",
                "on_tap": act,
                "haptic": "heavy",
            }
        )

    # Row 2: Main Face Action Buttons Y / X / A / B (284x200 at y=318)
    for key, x, act in [
        ("y", 28, "pad_y"),
        ("x", 328, "pad_x"),
        ("a", 628, "pad_a"),
        ("b", 928, "pad_b"),
    ]:
        widgets.append(
            {
                "id": f"pad_btn_{key}",
                "type": "image",
                "rect": [x, 318, 284, 200],
                "src": f"file:assets/pad_{key}.png",
                "on_tap": act,
                "haptic": "heavy",
            }
        )

    # Row 3: D-Pad Quick Equipment & Whistle Buttons (284x176 at y=536)
    for key, x, asset, act in [
        ("dup", 28, "btn_arsenal_materials.png", "pad_dup"),
        ("dleft", 328, "btn_arsenal_shields.png", "pad_dleft"),
        ("dright", 628, "btn_arsenal_weapons.png", "pad_dright"),
        ("ddown", 928, "btn_arsenal_whistle.png", "pad_ddown"),
    ]:
        widgets.append(
            {
                "id": f"pad_btn_{key}",
                "type": "image",
                "rect": [x, 536, 284, 176],
                "src": f"file:assets/{asset}",
                "on_tap": act,
                "haptic": "confirm",
            }
        )

    # Row 4: Huge Purah Pad (-) and Pause Inventory (+) Buttons (580x186 at y=732)
    widgets.extend(
        [
            {
                "id": "pad_btn_minus_big",
                "type": "image",
                "rect": [28, 732, 580, 186],
                "src": "file:assets/pad_minus_big.png",
                "on_tap": "pad_minus",
                "haptic": "confirm",
            },
            {
                "id": "pad_btn_plus_big",
                "type": "image",
                "rect": [632, 732, 580, 186],
                "src": "file:assets/pad_plus_big.png",
                "on_tap": "pad_plus",
                "haptic": "confirm",
            },
        ]
    )

    widgets.extend(bottom_nav_widgets("manette"))
    return {"id": "manette", "title": "MANETTE", "widgets": widgets}


def build_actions() -> dict:
    return {
        # Page Navigation (smooth 160ms fade)
        "nav_pruha": {"kind": "page", "page": "pruha", "transition": "fade", "duration_ms": 160},
        "nav_carte": {"kind": "page", "page": "carte", "transition": "fade", "duration_ms": 160},
        "nav_arsenal": {"kind": "page", "page": "arsenal", "transition": "fade", "duration_ms": 160},
        "nav_journal": {"kind": "page", "page": "journal", "transition": "fade", "duration_ms": 160},
        "nav_manette": {"kind": "page", "page": "manette", "transition": "fade", "duration_ms": 160},
        # Map Zoom Reset
        "act_reset_map_view": {"kind": "view_reset", "view": "totk_map_view"},
        # Direct In-Game Purah Pad Ability Chords (Hold L + Right Stick Direction)
        "act_ability_emprise": {"kind": "button", "button": "L+RY+", "frames": 18},
        "act_ability_amalgame": {"kind": "button", "button": "L+RStick(0.7,0.7)", "frames": 18},
        "act_ability_infiltration": {"kind": "button", "button": "L+RX+", "frames": 18},
        "act_ability_retro": {"kind": "button", "button": "L+RStick(0.7,-0.7)", "frames": 18},
        "act_ability_duplicata": {"kind": "button", "button": "L+RY-", "frames": 18},
        "act_ability_photo": {"kind": "button", "button": "L+RX-", "frames": 18},
        # Direct In-Game Virtual Gamepad Inputs
        "pad_a": {"kind": "button", "button": "A", "frames": 6},
        "pad_b": {"kind": "button", "button": "B", "frames": 6},
        "pad_x": {"kind": "button", "button": "X", "frames": 6},
        "pad_y": {"kind": "button", "button": "Y", "frames": 6},
        "pad_l": {"kind": "button", "button": "L", "frames": 8},
        "pad_r": {"kind": "button", "button": "R", "frames": 8},
        "pad_zl": {"kind": "button", "button": "ZL", "frames": 12},
        "pad_zr": {"kind": "button", "button": "ZR", "frames": 12},
        "pad_plus": {"kind": "button", "button": "Plus", "frames": 6},
        "pad_minus": {"kind": "button", "button": "Minus", "frames": 6},
        "pad_dup": {"kind": "button", "button": "DUp", "frames": 14},
        "pad_ddown": {"kind": "button", "button": "DDown", "frames": 10},
        "pad_dleft": {"kind": "button", "button": "DLeft", "frames": 14},
        "pad_dright": {"kind": "button", "button": "DRight", "frames": 14},
        # Native Module Interactive Actions (0100F2C0115B6000.so)
        "mod_layer_sky": {"kind": "module", "action": "layer_sky", "argument": 0},
        "mod_layer_surface": {"kind": "module", "action": "layer_surface", "argument": 1},
        "mod_layer_depths": {"kind": "module", "action": "layer_depths", "argument": 2},
        "mod_heal_full": {"kind": "module", "action": "heal_full", "argument": 0},
        "mod_hp_minus": {"kind": "module", "action": "hearts_delta", "argument": -1},
        "mod_hp_plus": {"kind": "module", "action": "hearts_delta", "argument": 1},
        "mod_bat_minus": {"kind": "module", "action": "battery_delta", "argument": -1},
        "mod_bat_plus": {"kind": "module", "action": "battery_delta", "argument": 1},
        "mod_bat_max": {"kind": "module", "action": "battery_delta", "argument": 8},
        "mod_rupees_sub": {"kind": "module", "action": "rupees_delta", "argument": -100},
        "mod_rupees_add": {"kind": "module", "action": "rupees_delta", "argument": 500},
        "mod_zonaite_sub": {"kind": "module", "action": "zonaite_delta", "argument": -10},
        "mod_zonaite_add": {"kind": "module", "action": "zonaite_delta", "argument": 50},
        "mod_poes_sub": {"kind": "module", "action": "poes_delta", "argument": -10},
        "mod_poes_add": {"kind": "module", "action": "poes_delta", "argument": 50},
        "mod_arrows_sub": {"kind": "module", "action": "arrows_delta", "argument": -5},
        "mod_arrows_add": {"kind": "module", "action": "arrows_delta", "argument": 20},
        "mod_shrines_m1": {"kind": "module", "action": "shrines_delta", "argument": -1},
        "mod_shrines_p1": {"kind": "module", "action": "shrines_delta", "argument": 1},
        "mod_roots_m1": {"kind": "module", "action": "lightroots_delta", "argument": -1},
        "mod_roots_p1": {"kind": "module", "action": "lightroots_delta", "argument": 1},
        "mod_towers_m1": {"kind": "module", "action": "towers_delta", "argument": -1},
        "mod_towers_p1": {"kind": "module", "action": "towers_delta", "argument": 1},
        "mod_tears_m1": {"kind": "module", "action": "tears_delta", "argument": -1},
        "mod_tears_p1": {"kind": "module", "action": "tears_delta", "argument": 1},
        "mod_koroks_m1": {"kind": "module", "action": "koroks_delta", "argument": -1},
        "mod_koroks_p1": {"kind": "module", "action": "koroks_delta", "argument": 1},
        "mod_koroks_p10": {"kind": "module", "action": "koroks_delta", "argument": 10},
        # Persistent Sage Vow Toggles
        "toggle_sage_tulin": {"kind": "flag", "flag": "sage_tulin", "cycle": 2},
        "toggle_sage_yunobo": {"kind": "flag", "flag": "sage_yunobo", "cycle": 2},
        "toggle_sage_sidon": {"kind": "flag", "flag": "sage_sidon", "cycle": 2},
        "toggle_sage_riju": {"kind": "flag", "flag": "sage_riju", "cycle": 2},
        "toggle_sage_mineru": {"kind": "flag", "flag": "sage_mineru", "cycle": 2},
    }


def main() -> None:
    manifest = {
        "format": 1,
        "title_id": "0100F2C0115B6000",
        "name": "The Legend of Zelda: Tears of the Kingdom",
        "poll_hz": 60,
        "anim_hz": 60,
        "canvas_w": 1240,
        "canvas_h": 1080,
        "background": "#FF090E0C",
        "font": "file:assets/totk_font.mfnt",
        "font_atlas": "file:assets/totk_font_atlas.png",
        "haptics": {
            "enabled": True,
            "tap": "light",
            "write": "confirm",
            "select": "click",
            "hold": "heavy",
            "refused": "reject",
        },
        "flags": {
            "sage_tulin": 1,
            "sage_yunobo": 1,
            "sage_sidon": 1,
            "sage_riju": 1,
            "sage_mineru": 0,
            "map_layer": 1,
        },
        "persist_flags": [
            "sage_tulin",
            "sage_yunobo",
            "sage_sidon",
            "sage_riju",
            "sage_mineru",
            "map_layer",
        ],
        "preload": [
            "file:assets/totk_bg_main.png",
            "file:assets/map_sky.png",
            "file:assets/map_surface.png",
            "file:assets/map_depths.png",
        ],
        "pages": [
            build_page_pruha(),
            build_page_carte(),
            build_page_arsenal(),
            build_page_journal(),
            build_page_manette(),
        ],
        "actions": build_actions(),
    }

    (DS_DIR / "manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    # Write build data files for all TOTK versions + data.json fallback
    build_data = {
        "comment": "Tears of the Kingdom Dual Screen Companion Data",
        "points": {},
        "derived": [],
    }
    for fname in [
        "6F32C68DD3BC7D77.json",
        "D5AD6AC71EF53E3E.json",
        "082CE09B06E33A12.json",
        "B424BE150A8E7D78.json",
        "9A10ED9435C06733.json",
        "9B4E43650501A4D4.json",
        "data.json",
    ]:
        (DS_DIR / fname).write_text(
            json.dumps(build_data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )

    print("Generated manifest.json and build data JSONs in:", DS_DIR)


if __name__ == "__main__":
    main()
