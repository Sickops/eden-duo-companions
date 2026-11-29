#!/usr/bin/env python3
"""Generate 1:1 high-resolution TOTK Purah Pad UI assets and MFNT font for Eden Duo."""

from __future__ import annotations

import math
import os
import struct
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ASSETS_DIR = Path(
    r"d:\Projet IA\Gemini\Mod dual screen zelda totk\eden-duo-companions\packages\TearsOfTheKingdom\dualscreen\assets"
)

# TOTK Authentic Color Palette
COL_BG_DEEP = (9, 14, 12, 255)          # Deep obsidian slate
COL_BG_STONE = (15, 23, 20, 255)        # Carved dark Zonai stone
COL_PANEL = (18, 28, 24, 242)           # Card fill
COL_PANEL_ALT = (24, 38, 32, 248)       # Highlighted card fill
COL_PANEL_GOLD = (42, 36, 22, 248)      # Active gold card fill
COL_GOLD = (232, 209, 145, 255)         # Hylian antique gold
COL_GOLD_BRIGHT = (255, 236, 178, 255)  # Glowing gold highlight
COL_GOLD_DIM = (150, 132, 86, 255)      # Muted gold border
COL_ZONAI = (0, 232, 172, 255)          # Luminous Zonai turquoise-emerald
COL_ZONAI_DIM = (18, 124, 94, 255)      # Deep Zonai teal
COL_ZONAI_GLOW = (90, 255, 212, 255)    # Bright Zonai core
COL_CREAM = (246, 241, 225, 255)        # TOTK menu parchment cream text
COL_SUBTEXT = (186, 206, 196, 255)      # Soft sage-silver subtitle text
COL_HEART = (255, 72, 88, 255)          # Heart container red
COL_GLOOM = (188, 36, 98, 255)          # Gloom / Miasma magenta-crimson


def load_font(size: int, serif: bool = True, bold: bool = True) -> ImageFont.FreeTypeFont:
    win_fonts = Path(r"C:\Windows\Fonts")
    if serif:
        candidates = (
            ["georgiab.ttf", "constanb.ttf", "palab.ttf", "timesbd.ttf"]
            if bold
            else ["georgia.ttf", "constan.ttf", "pala.ttf", "times.ttf"]
        )
    else:
        candidates = (
            ["segoeuib.ttf", "arialbd.ttf", "calibrib.ttf"]
            if bold
            else ["segoeui.ttf", "arial.ttf", "calibri.ttf"]
        )
    for name in candidates:
        p = win_fonts / name
        if p.exists():
            return ImageFont.truetype(str(p), size)
    return ImageFont.load_default()


def generate_mfnt_font() -> None:
    """Build totk_font.mfnt and totk_font_atlas.png in Eden Duo's ParseMfnt format.
    Covers codepoints 0x20..0xFF (ASCII + full French Latin-1 accents) at line_height = 25.
    """
    line_height = 25
    baseline_y = 20
    ttf = load_font(22, serif=False, bold=True)

    # Glyph 0 is .notdef, Glyph 1..224 are codepoints 0x20..0xFF (total count = 225)
    count = 225
    cell_w, cell_h = 36, 32
    cols = 16
    rows = math.ceil(count / cols)
    atlas_w = cols * cell_w
    atlas_h = rows * cell_h

    atlas = Image.new("RGBA", (atlas_w, atlas_h), (0, 0, 0, 0))
    records: list[tuple[int, int, int, int, int, int, int]] = []

    # Glyph 0 (.notdef)
    records.append((0, 0, 10, 18, 0, 18, 12))

    for idx in range(1, count):
        cp = 0x20 + (idx - 1)
        ch = chr(cp)
        col = idx % cols
        row = idx // cols
        cx = col * cell_w
        cy = row * cell_h

        if cp == 0x20 or cp == 0xA0:
            records.append((cx, cy, 0, 0, 0, baseline_y, 7))
            continue

        # Render glyph onto temporary mask with baseline at y = baseline_y
        temp = Image.new("L", (cell_w, cell_h), 0)
        tdraw = ImageDraw.Draw(temp)
        try:
            adv_f = ttf.getlength(ch)
        except Exception:
            adv_f = 12.0

        try:
            tdraw.text((2, baseline_y), ch, font=ttf, fill=255, anchor="ls")
        except Exception:
            tdraw.text((2, 2), ch, font=ttf, fill=255)

        bbox = temp.getbbox()
        if not bbox:
            records.append((cx, cy, 0, 0, 0, baseline_y, max(6, int(round(adv_f)))))
            continue

        bx0, by0, bx1, by1 = bbox
        gw = max(1, bx1 - bx0)
        gh = max(1, by1 - by0)

        # Put white RGB (255,255,255) with glyph coverage in alpha channel
        glyph_crop = temp.crop((bx0, by0, bx1, by1))
        white_patch = Image.new("RGBA", (gw, gh), (255, 255, 255, 255))
        white_patch.putalpha(glyph_crop)
        atlas.paste(white_patch, (cx + bx0, cy + by0))

        bearing_x = bx0 - 2
        # In Canvas::DrawText:
        # baseline = y + wanted; gy = baseline - bearing_y * ratio
        # We want gy = y + (by0 * ratio), so bearing_y = line_height - by0
        bearing_y = line_height - by0
        advance = max(gw + 1, int(round(adv_f)))
        records.append((cx + bx0, cy + by0, gw, gh, bearing_x, bearing_y, advance))

    atlas.save(ASSETS_DIR / "totk_font_atlas.png")

    # Build MFNT binary container (header = 0x60 bytes, then count * 14-byte records)
    header = bytearray(0x60)
    header[0:4] = b"MFNT"
    struct.pack_into("<I", header, 0x1C, line_height)
    struct.pack_into("<I", header, 0x20, count)
    struct.pack_into("<I", header, 0x28, 0x60)

    body = bytearray()
    for x, y, w, h, bx, by, adv in records:
        body.extend(struct.pack("<HHHHhhH", x, y, w, h, bx, by, adv))

    (ASSETS_DIR / "totk_font.mfnt").write_bytes(bytes(header + body))


def draw_zonai_corners(
    draw: ImageDraw.ImageDraw,
    x0: int,
    y0: int,
    x1: int,
    y1: int,
    color: tuple[int, int, int, int],
    size: int = 16,
    width: int = 2,
) -> None:
    """Draw ornate TOTK Zonai/Hylian geometric corner brackets."""
    # Top-left
    draw.line([(x0, y0 + size), (x0, y0), (x0 + size, y0)], fill=color, width=width)
    draw.rectangle([x0 + 3, y0 + 3, x0 + 6, y0 + 6], fill=color)
    # Top-right
    draw.line([(x1 - size, y0), (x1, y0), (x1, y0 + size)], fill=color, width=width)
    draw.rectangle([x1 - 6, y0 + 3, x1 - 3, y0 + 6], fill=color)
    # Bottom-left
    draw.line([(x0, y1 - size), (x0, y1), (x0 + size, y1)], fill=color, width=width)
    draw.rectangle([x0 + 3, y1 - 6, x0 + 6, y1 - 3], fill=color)
    # Bottom-right
    draw.line([(x1 - size, y1), (x1, y1), (x1, y1 - size)], fill=color, width=width)
    draw.rectangle([x1 - 6, y1 - 6, x1 - 3, y1 - 3], fill=color)


def draw_panel_box(
    img: Image.Image,
    rect: tuple[int, int, int, int],
    fill: tuple[int, int, int, int] = COL_PANEL,
    border: tuple[int, int, int, int] = COL_GOLD_DIM,
    accent: tuple[int, int, int, int] = COL_ZONAI,
    radius: int = 14,
    corner_size: int = 16,
) -> None:
    draw = ImageDraw.Draw(img)
    x, y, w, h = rect
    x1, y1 = x + w - 1, y + h - 1
    draw.rounded_rectangle([x, y, x1, y1], radius=radius, fill=fill, outline=border, width=2)
    draw.rounded_rectangle(
        [x + 4, y + 4, x1 - 4, y1 - 4],
        radius=max(4, radius - 4),
        outline=(accent[0], accent[1], accent[2], 70),
        width=1,
    )
    if corner_size > 0:
        draw_zonai_corners(draw, x + 2, y + 2, x1 - 2, y1 - 2, accent, size=corner_size, width=2)


def draw_zonai_emblem(draw: ImageDraw.ImageDraw, cx: int, cy: int, r: int, color: tuple[int, int, int, int], kind: str) -> None:
    """Draw recognizable TOTK vector emblems for abilities, equipment, and items."""
    draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(10, 20, 17, 230), outline=color, width=3)
    draw.ellipse([cx - r + 5, cy - r + 5, cx + r - 5, cy + r - 5], outline=(232, 209, 145, 110), width=1)

    if kind == "emprise":
        # Open glowing Zonai hand / spiral rings
        draw.arc([cx - 22, cy - 22, cx + 22, cy + 22], 0, 360, fill=color, width=3)
        draw.ellipse([cx - 9, cy - 9, cx + 9, cy + 9], fill=COL_GOLD_BRIGHT)
        for angle in (-55, -20, 15, 50):
            rad = math.radians(angle - 90)
            x2 = cx + int(math.cos(rad) * 28)
            y2 = cy + int(math.sin(rad) * 28)
            draw.line([(cx, cy), (x2, y2)], fill=color, width=4)
            draw.ellipse([x2 - 3, y2 - 3, x2 + 3, y2 + 3], fill=COL_GOLD_BRIGHT)
    elif kind == "amalgame":
        # Sword fused with glowing Zonai crystal
        draw.polygon([(cx, cy - 28), (cx + 12, cy - 8), (cx, cy + 10), (cx - 12, cy - 8)], fill=color, outline=COL_GOLD_BRIGHT)
        draw.line([(cx - 18, cy + 8), (cx + 18, cy + 8)], fill=COL_GOLD_BRIGHT, width=4)
        draw.line([(cx, cy + 8), (cx, cy + 28)], fill=COL_GOLD, width=5)
    elif kind == "infiltration":
        # Upward portal rings piercing ceiling
        draw.arc([cx - 24, cy - 26, cx + 24, cy - 10], 0, 360, fill=COL_GOLD_BRIGHT, width=3)
        draw.polygon([(cx, cy - 22), (cx - 16, cy + 4), (cx - 6, cy + 4), (cx - 6, cy + 24), (cx + 6, cy + 24), (cx + 6, cy + 4), (cx + 16, cy + 4)], fill=color)
    elif kind == "retro":
        # Golden time-reversal clock & counter-clockwise arrows
        draw.arc([cx - 22, cy - 22, cx + 22, cy + 22], 30, 320, fill=COL_GOLD_BRIGHT, width=4)
        draw.polygon([(cx + 18, cy - 16), (cx + 28, cy - 4), (cx + 10, cy - 4)], fill=COL_GOLD_BRIGHT)
        draw.line([(cx, cy), (cx, cy - 14)], fill=COL_GOLD_BRIGHT, width=3)
        draw.line([(cx, cy), (cx - 12, cy + 6)], fill=color, width=3)
    elif kind == "duplicata":
        # Interlocking Zonai blueprint hex/cubes
        pts = [(cx + int(24 * math.cos(math.radians(60 * k - 30))), cy + int(24 * math.sin(math.radians(60 * k - 30)))) for k in range(6)]
        draw.polygon(pts, outline=color, fill=(0, 120, 90, 120))
        draw.line([pts[0], (cx, cy), pts[2]], fill=COL_GOLD_BRIGHT, width=3)
        draw.line([(cx, cy), pts[4]], fill=COL_GOLD_BRIGHT, width=3)
    elif kind == "photo":
        # Purah Pad camera lens & frame corners
        draw.rounded_rectangle([cx - 22, cy - 16, cx + 22, cy + 16], radius=5, outline=COL_GOLD_BRIGHT, width=3)
        draw.ellipse([cx - 11, cy - 11, cx + 11, cy + 11], fill=color, outline=COL_CREAM, width=2)
        draw.ellipse([cx - 4, cy - 4, cx + 4, cy + 4], fill=(10, 20, 25, 255))
    elif kind == "sword":
        draw.line([(cx - 18, cy + 18), (cx + 18, cy - 18)], fill=COL_CREAM, width=6)
        draw.line([(cx - 18, cy + 6), (cx - 6, cy + 18)], fill=COL_GOLD_BRIGHT, width=4)
        draw.line([(cx - 24, cy + 24), (cx - 12, cy + 12)], fill=COL_GOLD, width=5)
    elif kind == "shield":
        draw.polygon([(cx, cy - 22), (cx + 20, cy - 12), (cx + 15, cy + 12), (cx, cy + 25), (cx - 15, cy + 12), (cx - 20, cy - 12)], fill=(35, 75, 130, 240), outline=COL_GOLD_BRIGHT, width=3)
        draw.polygon([(cx, cy - 10), (cx - 8, cy + 4), (cx + 8, cy + 4)], fill=COL_GOLD_BRIGHT)
    elif kind == "material":
        draw.polygon([(cx, cy - 24), (cx + 18, cy), (cx, cy + 24), (cx - 18, cy)], fill=color, outline=COL_GOLD_BRIGHT, width=3)
        draw.ellipse([cx - 6, cy - 6, cx + 6, cy + 6], fill=COL_GOLD_BRIGHT)
    elif kind == "horse":
        # Stylized horse/whistle wave
        draw.arc([cx - 22, cy - 18, cx + 22, cy + 18], -60, 240, fill=COL_GOLD_BRIGHT, width=4)
        draw.ellipse([cx - 8, cy - 8, cx + 8, cy + 8], fill=color)
    elif kind == "heart":
        draw.ellipse([cx - 20, cy - 16, cx - 1, cy + 3], fill=COL_HEART)
        draw.ellipse([cx + 1, cy - 16, cx + 20, cy + 3], fill=COL_HEART)
        draw.polygon([(cx - 20, cy - 4), (cx + 20, cy - 4), (cx, cy + 20)], fill=COL_HEART)
    elif kind == "battery":
        draw.rounded_rectangle([cx - 15, cy - 20, cx + 15, cy + 20], radius=4, fill=(10, 40, 32, 255), outline=COL_ZONAI, width=3)
        draw.rectangle([cx - 7, cy - 25, cx + 7, cy - 20], fill=COL_GOLD_BRIGHT)
        for k in range(3):
            y_bar = cy + 10 - k * 10
            draw.rectangle([cx - 10, y_bar - 5, cx + 10, y_bar], fill=COL_ZONAI_GLOW)
    elif kind == "rupee":
        draw.polygon([(cx, cy - 24), (cx + 15, cy - 10), (cx + 15, cy + 10), (cx, cy + 24), (cx - 15, cy + 10), (cx - 15, cy - 10)], fill=(50, 235, 110, 255), outline=COL_CREAM, width=2)
    elif kind == "zonaite":
        draw.polygon([(cx, cy - 22), (cx + 19, cy - 5), (cx + 12, cy + 20), (cx - 12, cy + 20), (cx - 19, cy - 5)], fill=(0, 200, 165, 255), outline=COL_ZONAI_GLOW, width=2)
    elif kind == "poe":
        draw.ellipse([cx - 14, cy - 10, cx + 14, cy + 18], fill=(130, 210, 255, 255), outline=COL_CREAM, width=2)
        draw.polygon([(cx - 12, cy - 4), (cx, cy - 24), (cx + 12, cy - 4)], fill=(170, 235, 255, 255))
    elif kind == "arrow":
        draw.line([(cx - 18, cy + 18), (cx + 18, cy - 18)], fill=COL_GOLD_BRIGHT, width=4)
        draw.polygon([(cx + 18, cy - 18), (cx + 4, cy - 16), (cx + 16, cy - 4)], fill=COL_CREAM)


def generate_background() -> None:
    """Create 1240x1080 base TOTK Purah Pad background with top status bar & bottom dock frame."""
    img = Image.new("RGBA", (1240, 1080), COL_BG_DEEP)
    draw = ImageDraw.Draw(img)

    # Subtle Concentric Zonai Rings in the background stone
    cx, cy = 620, 520
    for r in (160, 280, 410, 540, 680):
        draw.ellipse(
            [cx - r, cy - r, cx + r, cy + r],
            outline=(0, 232, 172, 16),
            width=2,
        )
    # Subtle horizontal carved stone scanlines
    for y in range(0, 1080, 6):
        draw.line([(0, y), (1240, y)], fill=(255, 255, 255, 4), width=1)

    # Top Status Header Bar (0, 0, 1240, 96)
    draw.rectangle([0, 0, 1240, 96], fill=(12, 19, 16, 250))
    draw.line([(0, 94), (1240, 94)], fill=COL_GOLD_DIM, width=2)
    draw.line([(0, 91), (1240, 91)], fill=(0, 232, 172, 90), width=1)

    # Three sculpted capsules inside Top Status Header:
    # 1. Hearts & Stamina (x=18..410)
    draw_panel_box(img, (18, 10, 392, 74), fill=(20, 30, 26, 245), border=COL_GOLD_DIM, accent=COL_HEART, radius=12, corner_size=10)
    draw_zonai_emblem(draw, 54, 47, 24, COL_HEART, "heart")

    # 2. Zonai Battery (x=424..826)
    draw_panel_box(img, (424, 10, 402, 74), fill=(20, 30, 26, 245), border=COL_GOLD_DIM, accent=COL_ZONAI, radius=12, corner_size=10)
    draw_zonai_emblem(draw, 460, 47, 24, COL_ZONAI, "battery")

    # 3. Rupees & Zonaite (x=840..1222)
    draw_panel_box(img, (840, 10, 382, 74), fill=(20, 30, 26, 245), border=COL_GOLD_DIM, accent=COL_GOLD, radius=12, corner_size=10)
    draw_zonai_emblem(draw, 874, 47, 22, COL_ZONAI, "rupee")
    draw_zonai_emblem(draw, 1060, 47, 22, COL_ZONAI, "zonaite")

    font_lbl = load_font(15, serif=False, bold=True)
    draw.text((904, 15), "RUBIS", font=font_lbl, fill=COL_GOLD)
    draw.text((1090, 15), "SONIUM", font=font_lbl, fill=COL_ZONAI)

    # Bottom Navigation Dock (0, 940, 1240, 1080)
    draw.rectangle([0, 940, 1240, 1080], fill=(11, 17, 15, 252))
    draw.line([(0, 940), (1240, 940)], fill=COL_GOLD, width=2)
    draw.line([(0, 944), (1240, 944)], fill=(0, 232, 172, 110), width=1)

    img.save(ASSETS_DIR / "totk_bg_main.png")


def generate_nav_tabs() -> None:
    """Generate 5 large 232x112 bottom navigation tab buttons (normal and active states)."""
    tabs = [
        ("pruha", "PRU'HA", "POUVOIRS & ACTIONS", "emprise"),
        ("carte", "CARTE", "CIEL • SOL • ABÎMES", "infiltration"),
        ("arsenal", "ARSENAL", "ARMES & BATTERIE", "sword"),
        ("journal", "JOURNAL", "QUÊTES & SAGES", "retro"),
        ("manette", "MANETTE", "COMMANDES JEU", "duplicata"),
    ]
    f_title = load_font(24, serif=True, bold=True)
    f_sub = load_font(14, serif=False, bold=True)

    for key, title, sub, icon_kind in tabs:
        for active in (False, True):
            w, h = 232, 112
            img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
            fill = COL_PANEL_GOLD if active else (18, 28, 24, 245)
            border = COL_GOLD_BRIGHT if active else COL_GOLD_DIM
            accent = COL_GOLD_BRIGHT if active else COL_ZONAI
            draw_panel_box(img, (0, 0, w, h), fill=fill, border=border, accent=accent, radius=14, corner_size=14)
            draw = ImageDraw.Draw(img)

            if active:
                # Top glowing indicator bar
                draw.rounded_rectangle([24, 4, w - 24, 10], radius=3, fill=COL_ZONAI_GLOW)

            draw.text((w // 2, 42), title, font=f_title, fill=COL_GOLD_BRIGHT if active else COL_CREAM, anchor="mm")
            draw.text((w // 2, 80), sub, font=f_sub, fill=COL_ZONAI_GLOW if active else COL_SUBTEXT, anchor="mm")

            suffix = "active" if active else "normal"
            img.save(ASSETS_DIR / f"tab_{key}_{suffix}.png")


def generate_ability_cards() -> None:
    """Generate 6 large 380x196 ability button cards for Page 1 (PRU'HA) + active banner."""
    abilities = [
        ("emprise", "EMPRISE", "SAISIR & ASSEMBLER", "L + Stick Droit Haut", (0, 232, 172, 255)),
        ("amalgame", "AMALGAME", "FUSIONNER ÉQUIPEMENT", "L + Stick Haut-Droite", (80, 245, 195, 255)),
        ("infiltration", "INFILTRATION", "TRAVERSER PLAFONDS", "L + Stick Droit Droite", (0, 220, 210, 255)),
        ("retro", "RÉTROPROPULSION", "INVERSER LE TEMPS", "L + Stick Bas-Droite", (245, 210, 110, 255)),
        ("duplicata", "DUPLICATA", "RECONSTRUIRE PLANS", "L + Stick Droit Bas", (190, 145, 255, 255)),
        ("photo", "APPAREIL PHOTO", "ENCYCLOPÉDIE HYRULE", "L + Stick Droit Gauche", (100, 205, 255, 255)),
    ]
    f_title = load_font(21, serif=True, bold=True)
    f_sub = load_font(16, serif=False, bold=True)
    f_chord = load_font(15, serif=False, bold=True)

    for key, title, sub, chord, accent in abilities:
        w, h = 380, 196
        img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        draw_panel_box(img, (0, 0, w, h), fill=(20, 32, 27, 248), border=COL_GOLD, accent=accent, radius=16, corner_size=18)
        draw = ImageDraw.Draw(img)

        # Left emblem circle
        draw_zonai_emblem(draw, 62, h // 2 - 8, 42, accent, key)

        # Right texts
        draw.text((118, 52), title, font=f_title, fill=COL_GOLD_BRIGHT, anchor="lm")
        draw.text((118, 94), sub, font=f_sub, fill=COL_CREAM, anchor="lm")

        # Bottom pill showing controller chord triggered
        draw.rounded_rectangle([118, 128, w - 18, 172], radius=10, fill=(10, 18, 15, 230), outline=accent, width=2)
        draw.text(((118 + w - 18) // 2, 150), chord, font=f_chord, fill=accent, anchor="mm")

        img.save(ASSETS_DIR / f"card_ability_{key}.png")

    # Selection highlight frame for 380x196 ability cards
    hl = Image.new("RGBA", (380, 196), (0, 0, 0, 0))
    hdraw = ImageDraw.Draw(hl)
    hdraw.rounded_rectangle([1, 1, 378, 194], radius=16, outline=COL_GOLD_BRIGHT, width=5)
    hdraw.rounded_rectangle([6, 6, 373, 189], radius=12, outline=COL_ZONAI_GLOW, width=2)
    hl.save(ASSETS_DIR / "card_ability_highlight.png")

    # Top active ability banner (1184x118) + Activate (L) button (264x90)
    banner = Image.new("RGBA", (1184, 118), (0, 0, 0, 0))
    draw_panel_box(banner, (0, 0, 1184, 118), fill=(24, 36, 30, 248), border=COL_GOLD, accent=COL_ZONAI, radius=16, corner_size=18)
    bdraw = ImageDraw.Draw(banner)
    f_tag = load_font(16, serif=False, bold=True)
    bdraw.text((28, 24), "POUVOIR SONEAU SÉLECTIONNÉ SUR LA TABLETTE PRU'HA :", font=f_tag, fill=COL_ZONAI_GLOW, anchor="lm")
    banner.save(ASSETS_DIR / "banner_ability_top.png")

    btn_l = Image.new("RGBA", (264, 90), (0, 0, 0, 0))
    draw_panel_box(btn_l, (0, 0, 264, 90), fill=(16, 68, 52, 250), border=COL_GOLD_BRIGHT, accent=COL_ZONAI_GLOW, radius=14, corner_size=14)
    ldraw = ImageDraw.Draw(btn_l)
    ldraw.text((132, 32), "ACTIVER (L)", font=load_font(24, serif=True, bold=True), fill=COL_GOLD_BRIGHT, anchor="mm")
    ldraw.text((132, 66), "LANCER EN JEU", font=load_font(15, serif=False, bold=True), fill=COL_CREAM, anchor="mm")
    btn_l.save(ASSETS_DIR / "btn_activate_l.png")


def generate_quick_and_bottom_bars() -> None:
    """Generate quick D-Pad shortcut buttons (284x136 and 284x176) and bottom GPS/Menu buttons."""
    shortcuts = [
        ("weapons", "ARMES", "D-Pad Droite", "sword", COL_GOLD_BRIGHT),
        ("shields", "BOUCLIERS", "D-Pad Gauche", "shield", (110, 200, 255, 255)),
        ("materials", "MATÉRIAUX", "D-Pad Haut", "material", COL_ZONAI_GLOW),
        ("whistle", "SIFFLER", "D-Pad Bas", "horse", (255, 195, 110, 255)),
    ]
    f_t = load_font(21, serif=True, bold=True)
    f_s = load_font(16, serif=False, bold=True)

    for key, title, sub, icon_k, col in shortcuts:
        # 284x136 for Page 1
        img = Image.new("RGBA", (284, 136), (0, 0, 0, 0))
        draw_panel_box(img, (0, 0, 284, 136), fill=(22, 34, 29, 248), border=COL_GOLD_DIM, accent=col, radius=14, corner_size=14)
        d = ImageDraw.Draw(img)
        draw_zonai_emblem(d, 48, 68, 30, col, icon_k)
        d.text((92, 48), title, font=f_t, fill=COL_CREAM, anchor="lm")
        d.text((92, 88), sub, font=f_s, fill=col, anchor="lm")
        img.save(ASSETS_DIR / f"btn_quick_{key}.png")

        # 284x176 for Page 3 (Arsenal)
        img2 = Image.new("RGBA", (284, 176), (0, 0, 0, 0))
        draw_panel_box(img2, (0, 0, 284, 176), fill=(22, 34, 29, 248), border=COL_GOLD, accent=col, radius=16, corner_size=16)
        d2 = ImageDraw.Draw(img2)
        draw_zonai_emblem(d2, 142, 54, 34, col, icon_k)
        d2.text((142, 116), title, font=f_t, fill=COL_GOLD_BRIGHT, anchor="mm")
        d2.text((142, 148), sub, font=f_s, fill=col, anchor="mm")
        img2.save(ASSETS_DIR / f"btn_arsenal_{key}.png")

    # Arsenal 4th card: SACOCHE COMPLÈTE (+) (284x176)
    img_plus = Image.new("RGBA", (284, 176), (0, 0, 0, 0))
    draw_panel_box(img_plus, (0, 0, 284, 176), fill=(38, 32, 20, 248), border=COL_GOLD_BRIGHT, accent=COL_GOLD_BRIGHT, radius=16, corner_size=16)
    dp = ImageDraw.Draw(img_plus)
    draw_zonai_emblem(dp, 142, 54, 34, COL_GOLD_BRIGHT, "duplicata")
    dp.text((142, 116), "SACOCHE (+)", font=f_t, fill=COL_GOLD_BRIGHT, anchor="mm")
    dp.text((142, 148), "Ouvrir Inventaire", font=f_s, fill=COL_CREAM, anchor="mm")
    img_plus.save(ASSETS_DIR / "btn_arsenal_plus.png")

    # Bottom GPS box (600x108) and Minus/Plus buttons (276x108) on Page 1
    gps = Image.new("RGBA", (600, 108), (0, 0, 0, 0))
    draw_panel_box(gps, (0, 0, 600, 108), fill=(16, 26, 22, 248), border=COL_GOLD_DIM, accent=COL_ZONAI, radius=14, corner_size=14)
    gd = ImageDraw.Draw(gps)
    gd.text((24, 24), "TÉLÉMÉTRIE & COORDONNÉES GPS HYRULE :", font=load_font(15, serif=False, bold=True), fill=COL_ZONAI_GLOW, anchor="lm")
    gps.save(ASSETS_DIR / "box_gps_pruha.png")

    for k, label, sub, col in [
        ("minus", "CARTE EN JEU (-)", "Ouvrir Tablette Écran Haut", COL_ZONAI_GLOW),
        ("plus", "INVENTAIRE (+)", "Ouvrir Sacoche Écran Haut", COL_GOLD_BRIGHT),
    ]:
        b = Image.new("RGBA", (276, 108), (0, 0, 0, 0))
        draw_panel_box(b, (0, 0, 276, 108), fill=(26, 38, 32, 248), border=COL_GOLD, accent=col, radius=14, corner_size=14)
        bd = ImageDraw.Draw(b)
        bd.text((138, 38), label, font=load_font(22, serif=True, bold=True), fill=col, anchor="mm")
        bd.text((138, 74), sub, font=load_font(15, serif=False, bold=True), fill=COL_CREAM, anchor="mm")
        b.save(ASSETS_DIR / f"btn_sys_{k}.png")


def generate_three_maps() -> None:
    """Generate 3 high-resolution stylized maps of Hyrule (Sky, Surface, Depths) + map UI buttons."""
    # Map viewport in manifest is [350, 114, 866, 696]. Render at 1299x1044 for sharp pan/zoom!
    mw, mh = 1299, 1044
    f_reg = load_font(24, serif=True, bold=True)
    f_poi = load_font(18, serif=False, bold=True)
    f_title = load_font(30, serif=True, bold=True)

    configs = [
        (
            "map_sky.png",
            "ARCHIPELS CÉLESTES D'HYRULE",
            (16, 30, 44, 255),
            (38, 68, 92, 255),
            (238, 212, 138, 255),
            (0, 232, 172, 255),
            [
                (650, 580, 95, "GRANDE ÎLE CÉLESTE DU PRÉLUDE"),
                (240, 220, 65, "ARCHIPEL D'HÉBRA OUEST"),
                (360, 190, 72, "ARCHE CÉLESTE GELÉE (TEMPLE DU VENT)"),
                (960, 250, 68, "ARCHIPEL D'ORDINN NORD"),
                (1040, 520, 75, "DOMAINE CÉLESTE DE LANELLE (TEMPLE DE L'EAU)"),
                (260, 790, 70, "ARCHIPEL GERUDO SUD"),
                (880, 830, 80, "ÎLE DU TONNERRE & ÎLE DU DRAGON"),
                (640, 320, 58, "ARCHIPEL CÉLESTE CENTRAL"),
            ],
        ),
        (
            "map_surface.png",
            "CARTE TOPOGRAPHIQUE — SURFACE D'HYRULE",
            (22, 34, 24, 255),
            (46, 68, 44, 255),
            (212, 186, 122, 255),
            (0, 232, 172, 255),
            [
                (640, 460, 90, "FORT DE GUET (CENTRE D'HYRULE)"),
                (640, 310, 78, "CHÂTEAU D'HYRULE"),
                (250, 220, 88, "VILLAGE PIAF & MASSIF D'HÉBRA"),
                (910, 210, 88, "VILLAGE GORON & MONTAGNE DE LA MORT"),
                (1060, 490, 85, "DOMAINE ZORA & LAC DE LANELLE"),
                (230, 820, 92, "CITÉ GERUDO & DÉSERT GERUDO"),
                (890, 730, 82, "VILLAGE DE COKORICO & ELÉMIS"),
                (1080, 850, 76, "VILLAGE D'ÉCARAILLE"),
                (1120, 180, 70, "LABORATOIRE D'AKKALA"),
            ],
        ),
        (
            "map_depths.png",
            "LES PROFONDEURS D'HYRULE — RACINES & MINES SONEAU",
            (12, 10, 24, 255),
            (28, 22, 48, 255),
            (0, 225, 175, 255),
            (235, 65, 120, 255),
            [
                (640, 520, 95, "GRANDE MINE ABANDONNÉE CENTRALE"),
                (640, 310, 80, "ABÎME SOUS LE CHÂTEAU D'HYRULE"),
                (250, 220, 75, "MINE ABANDONNÉE D'HÉBRA"),
                (910, 210, 85, "TEMPLE DU FEU & MINE DE LA VALLÉE"),
                (230, 820, 85, "MINE ABANDONNÉE GERUDO"),
                (890, 740, 78, "MINE DE COKORICO & TEMPLE DE L'ESPRIT"),
                (440, 660, 68, "AMPHITHÉÂTRE FLOTTANT"),
                (1040, 520, 72, "RACINE MAJEURE DE LANELLE"),
            ],
        ),
    ]

    for fname, header_txt, bg_col, land_col, line_col, marker_col, pois in configs:
        m = Image.new("RGBA", (mw, mh), bg_col)
        md = ImageDraw.Draw(m)

        # Topographic grid lines
        for gx in range(0, mw, 90):
            md.line([(gx, 0), (gx, mh)], fill=(line_col[0], line_col[1], line_col[2], 32), width=1)
        for gy in range(0, mh, 90):
            md.line([(0, gy), (mw, gy)], fill=(line_col[0], line_col[1], line_col[2], 32), width=1)

        # Topographic contour rings around regions
        for px, py, rad, _ in pois:
            for mult in (1.9, 1.45, 1.0, 0.65):
                rr = int(rad * mult)
                md.ellipse(
                    [px - rr, py - rr + int(rr * 0.15), px + rr, py + rr - int(rr * 0.15)],
                    fill=(land_col[0], land_col[1], land_col[2], 95 if mult == 1.0 else 45),
                    outline=(line_col[0], line_col[1], line_col[2], 140 if mult == 1.0 else 80),
                    width=2,
                )

        # Connect major road/network lines
        for i in range(len(pois) - 1):
            x0, y0, _, _ = pois[i]
            x1, y1, _, _ = pois[i + 1]
            md.line([(x0, y0), (x1, y1)], fill=(line_col[0], line_col[1], line_col[2], 90), width=3)

        # Draw POI diamonds & labels
        for px, py, _, label in pois:
            # Diamond Shrine / Lightroot / Tower icon
            md.polygon(
                [(px, py - 18), (px + 14, py), (px, py + 18), (px - 14, py)],
                fill=marker_col,
                outline=COL_CREAM,
                width=2,
            )
            md.ellipse([px - 5, py - 5, px + 5, py + 5], fill=COL_GOLD_BRIGHT)
            # Label pill
            tw = int(f_poi.getlength(label)) + 24
            md.rounded_rectangle(
                [px - tw // 2, py + 22, px + tw // 2, py + 52],
                radius=8,
                fill=(8, 14, 12, 225),
                outline=line_col,
                width=2,
            )
            md.text((px, py + 37), label, font=f_poi, fill=COL_CREAM, anchor="mm")

        # Center Player Cursor (Link's Golden Purah Pad Arrow)
        cx, cy = 640, 460
        md.ellipse([cx - 26, cy - 26, cx + 26, cy + 26], outline=COL_GOLD_BRIGHT, width=3)
        md.polygon([(cx, cy - 20), (cx + 15, cy + 16), (cx, cy + 8), (cx - 15, cy + 16)], fill=COL_GOLD_BRIGHT, outline=(0, 0, 0, 255), width=2)

        # Map outer ornate border and header badge
        md.rounded_rectangle([2, 2, mw - 3, mh - 3], radius=18, outline=COL_GOLD, width=4)
        md.rounded_rectangle([180, 16, mw - 180, 68], radius=12, fill=(10, 18, 15, 235), outline=COL_GOLD, width=2)
        md.text((mw // 2, 42), header_txt, font=f_title, fill=COL_GOLD_BRIGHT, anchor="mm")

        m.save(ASSETS_DIR / fname)

    # Map left-column layer buttons (310x146)
    layer_btns = [
        ("sky", "ARCHIPELS DU CIEL", "Altitude > +800 m", (245, 215, 130, 255)),
        ("surface", "SURFACE D'HYRULE", "Royaume d'Hyrule", (0, 232, 172, 255)),
        ("depths", "LES PROFONDEURS", "Racines & Mines Soneau", (235, 90, 145, 255)),
    ]
    for key, title, sub, col in layer_btns:
        b = Image.new("RGBA", (310, 146), (0, 0, 0, 0))
        draw_panel_box(b, (0, 0, 310, 146), fill=(20, 32, 27, 248), border=COL_GOLD, accent=col, radius=16, corner_size=16)
        bd = ImageDraw.Draw(b)
        bd.text((155, 52), title, font=load_font(23, serif=True, bold=True), fill=COL_GOLD_BRIGHT, anchor="mm")
        bd.text((155, 96), sub, font=load_font(17, serif=False, bold=True), fill=col, anchor="mm")
        b.save(ASSETS_DIR / f"btn_layer_{key}.png")

    # Map left-column action buttons (310x100) + bottom telemetry bar (866x108)
    for key, title, sub, col in [
        ("reset_view", "RECENTRER LA VUE", "Réinitialiser le Zoom", COL_ZONAI_GLOW),
        ("open_ingame", "CARTE EN JEU (-)", "Ouvrir sur l'Écran Haut", COL_GOLD_BRIGHT),
    ]:
        b = Image.new("RGBA", (310, 100), (0, 0, 0, 0))
        draw_panel_box(b, (0, 0, 310, 100), fill=(24, 38, 32, 248), border=COL_GOLD, accent=col, radius=14, corner_size=14)
        bd = ImageDraw.Draw(b)
        bd.text((155, 36), title, font=load_font(21, serif=True, bold=True), fill=col, anchor="mm")
        bd.text((155, 70), sub, font=load_font(15, serif=False, bold=True), fill=COL_CREAM, anchor="mm")
        b.save(ASSETS_DIR / f"btn_map_{key}.png")

    box_legend = Image.new("RGBA", (310, 108), (0, 0, 0, 0))
    draw_panel_box(box_legend, (0, 0, 310, 108), fill=(16, 26, 22, 248), border=COL_GOLD_DIM, accent=COL_GOLD, radius=14, corner_size=12)
    ld = ImageDraw.Draw(box_legend)
    ld.text((155, 28), "PINCER / GLISSER", font=load_font(19, serif=True, bold=True), fill=COL_GOLD_BRIGHT, anchor="mm")
    ld.text((155, 68), "Zoom Tactile 1x à 6x", font=load_font(16, serif=False, bold=True), fill=COL_SUBTEXT, anchor="mm")
    box_legend.save(ASSETS_DIR / "box_map_hint.png")

    bar_map = Image.new("RGBA", (866, 108), (0, 0, 0, 0))
    draw_panel_box(bar_map, (0, 0, 866, 108), fill=(18, 28, 24, 248), border=COL_GOLD, accent=COL_ZONAI, radius=14, corner_size=14)
    bar_map.save(ASSETS_DIR / "bar_map_telemetry.png")


def generate_arsenal_and_journal_cards() -> None:
    """Generate interactive cards and large +/- buttons for Page 3 (ARSENAL) and Page 4 (JOURNAL)."""
    # Page 3: Vitality card (580x290) & Battery card (580x290)
    for key, title, sub, icon_k, col in [
        ("vitality", "VITALITÉ & CŒURS DE LINK", "Synchronisé & Ajustable en Direct", "heart", COL_HEART),
        ("battery", "BATTERIE ÉNERGÉTIQUE SONEAU", "Capacité des Cellules Soneau (1 à 8)", "battery", COL_ZONAI),
    ]:
        c = Image.new("RGBA", (580, 290), (0, 0, 0, 0))
        draw_panel_box(c, (0, 0, 580, 290), fill=(18, 28, 24, 248), border=COL_GOLD, accent=col, radius=16, corner_size=16)
        cd = ImageDraw.Draw(c)
        draw_zonai_emblem(cd, 58, 56, 34, col, icon_k)
        cd.text((110, 40), title, font=load_font(23, serif=True, bold=True), fill=COL_GOLD_BRIGHT, anchor="lm")
        cd.text((110, 74), sub, font=load_font(16, serif=False, bold=True), fill=COL_SUBTEXT, anchor="lm")
        c.save(ASSETS_DIR / f"card_arsenal_{key}.png")

    # Action buttons inside Vitality / Battery cards (172x86)
    for key, label, col in [
        ("minus1", "- 1", COL_HEART),
        ("plus1", "+ 1", COL_ZONAI_GLOW),
        ("heal_max", "SOIN MAX", COL_GOLD_BRIGHT),
        ("bat_max", "MAX (8)", COL_ZONAI_GLOW),
    ]:
        b = Image.new("RGBA", (172, 86), (0, 0, 0, 0))
        draw_panel_box(b, (0, 0, 172, 86), fill=(26, 40, 34, 250), border=COL_GOLD, accent=col, radius=12, corner_size=10)
        bd = ImageDraw.Draw(b)
        bd.text((86, 43), label, font=load_font(24, serif=True, bold=True), fill=col, anchor="mm")
        b.save(ASSETS_DIR / f"btn_stat_{key}.png")

    # Page 3: 4 Resource cards (284x310) + large minus/plus buttons (122x80)
    res_cards = [
        ("rupees", "RUBIS", "Monnaie d'Hyrule", "rupee", (70, 240, 120, 255)),
        ("zonaite", "SONIUM", "Minerai Soneau", "zonaite", COL_ZONAI_GLOW),
        ("poes", "ESPRITS", "Offrandes des Abîmes", "poe", (130, 215, 255, 255)),
        ("arrows", "FLÈCHES", "Carquois de Link", "arrow", COL_GOLD_BRIGHT),
    ]
    for key, title, sub, icon_k, col in res_cards:
        c = Image.new("RGBA", (284, 310), (0, 0, 0, 0))
        draw_panel_box(c, (0, 0, 284, 310), fill=(18, 28, 24, 248), border=COL_GOLD_DIM, accent=col, radius=16, corner_size=16)
        cd = ImageDraw.Draw(c)
        draw_zonai_emblem(cd, 142, 54, 34, col, icon_k)
        cd.text((142, 110), title, font=load_font(23, serif=True, bold=True), fill=COL_GOLD_BRIGHT, anchor="mm")
        cd.text((142, 138), sub, font=load_font(15, serif=False, bold=True), fill=COL_SUBTEXT, anchor="mm")
        c.save(ASSETS_DIR / f"card_res_{key}.png")

    for key, label, col in [
        ("sub", "- AJUSTER", COL_HEART),
        ("add", "+ AJOUTER", COL_ZONAI_GLOW),
    ]:
        b = Image.new("RGBA", (122, 80), (0, 0, 0, 0))
        draw_panel_box(b, (0, 0, 122, 80), fill=(26, 40, 34, 250), border=COL_GOLD, accent=col, radius=12, corner_size=10)
        bd = ImageDraw.Draw(b)
        bd.text((61, 40), label, font=load_font(18, serif=False, bold=True), fill=col, anchor="mm")
        b.save(ASSETS_DIR / f"btn_res_{key}.png")

    # Page 4 (JOURNAL): 4 tracker cards (580x180) + 1 Korok wide card (1184x168) + +/- buttons (104x76)
    trackers = [
        ("shrines", "SANCTUAIRES PURIFICATEURS", "Lueurs Bienfaisantes (Max 152)", COL_ZONAI_GLOW),
        ("lightroots", "RACINES DES PROFONDEURS", "Illumination des Abîmes (Max 120)", (100, 245, 200, 255)),
        ("towers", "TOURS DE RECONNAISSANCE", "Cartographie d'Hyrule (Max 15)", COL_GOLD_BRIGHT),
        ("tears", "LARMES DU DRAGON", "Souvenirs des Géoglyphes (Max 12)", (130, 215, 255, 255)),
    ]
    for key, title, sub, col in trackers:
        c = Image.new("RGBA", (580, 180), (0, 0, 0, 0))
        draw_panel_box(c, (0, 0, 580, 180), fill=(18, 28, 24, 248), border=COL_GOLD_DIM, accent=col, radius=16, corner_size=14)
        cd = ImageDraw.Draw(c)
        cd.text((28, 34), title, font=load_font(22, serif=True, bold=True), fill=COL_GOLD_BRIGHT, anchor="lm")
        cd.text((28, 66), sub, font=load_font(15, serif=False, bold=True), fill=COL_SUBTEXT, anchor="lm")
        c.save(ASSETS_DIR / f"card_track_{key}.png")

    korok = Image.new("RGBA", (1184, 168), (0, 0, 0, 0))
    draw_panel_box(korok, (0, 0, 1184, 168), fill=(18, 28, 24, 248), border=COL_GOLD, accent=COL_GOLD_BRIGHT, radius=16, corner_size=16)
    kd = ImageDraw.Draw(korok)
    kd.text((28, 36), "NOIX KOROGUS D'HYRULE (MAX 1000)", font=load_font(24, serif=True, bold=True), fill=COL_GOLD_BRIGHT, anchor="lm")
    kd.text((28, 70), "Échangez vos noix auprès de Noïa pour agrandir vos sacoches d'armes, d'arcs et de boucliers", font=load_font(16, serif=False, bold=True), fill=COL_SUBTEXT, anchor="lm")
    korok.save(ASSETS_DIR / "card_track_koroks.png")

    for key, label, col in [
        ("m1", "- 1", COL_HEART),
        ("p1", "+ 1", COL_ZONAI_GLOW),
        ("p10", "+ 10", COL_GOLD_BRIGHT),
    ]:
        b = Image.new("RGBA", (104, 76), (0, 0, 0, 0))
        draw_panel_box(b, (0, 0, 104, 76), fill=(26, 40, 34, 250), border=COL_GOLD, accent=col, radius=12, corner_size=10)
        bd = ImageDraw.Draw(b)
        bd.text((52, 38), label, font=load_font(24, serif=True, bold=True), fill=col, anchor="mm")
        b.save(ASSETS_DIR / f"btn_trk_{key}.png")

    # Page 4: 5 Sage Vow Medallion Cards (224x230) in off/on states
    sages = [
        ("tulin", "BABIL", "Sage du Vent", (90, 245, 195, 255)),
        ("yunobo", "YUNOBO", "Sage du Feu", (255, 130, 75, 255)),
        ("sidon", "SIDON", "Sage de l'Eau", (85, 195, 255, 255)),
        ("riju", "RIJU", "Sage de la Foudre", (255, 225, 95, 255)),
        ("mineru", "MINERU", "Sage de l'Esprit", (195, 145, 255, 255)),
    ]
    for key, name, role, col in sages:
        for active in (False, True):
            c = Image.new("RGBA", (224, 230), (0, 0, 0, 0))
            fill = (32, 46, 38, 250) if active else (16, 24, 20, 235)
            border = col if active else COL_GOLD_DIM
            draw_panel_box(c, (0, 0, 224, 230), fill=fill, border=border, accent=col, radius=16, corner_size=14)
            cd = ImageDraw.Draw(c)
            # Medallion swirl circle
            cd.ellipse([112 - 42, 72 - 42, 112 + 42, 72 + 42], fill=(10, 18, 15, 240), outline=col if active else COL_GOLD_DIM, width=4)
            cd.ellipse([112 - 20, 72 - 20, 112 + 20, 72 + 20], fill=col if active else (70, 80, 75, 180))
            cd.text((112, 144), name, font=load_font(24, serif=True, bold=True), fill=COL_GOLD_BRIGHT if active else COL_SUBTEXT, anchor="mm")
            cd.text((112, 174), role, font=load_font(16, serif=False, bold=True), fill=col if active else COL_SUBTEXT, anchor="mm")
            status = "SERMENT ACTIF" if active else "TOUCHER : ACTIVER"
            cd.text((112, 204), status, font=load_font(14, serif=False, bold=True), fill=COL_CREAM if active else (130, 145, 138, 255), anchor="mm")
            state_str = "on" if active else "off"
            c.save(ASSETS_DIR / f"sage_{key}_{state_str}.png")


def generate_gamepad_page_buttons() -> None:
    """Generate huge tactile controller action buttons for Page 5 (MANETTE)."""
    # Row 1 & Row 3 buttons: 284x186
    row13 = [
        ("zl", "CIBLER (ZL)", "Bouclier & Verrouillage", (110, 200, 255, 255)),
        ("l", "POUVOIR (L)", "Activer Pouvoir Soneau", COL_ZONAI_GLOW),
        ("r", "LANCER (R)", "Jet d'Arme / Objet", (255, 180, 95, 255)),
        ("zr", "TIR À L'ARC (ZR)", "Dégainer & Décocher", COL_GOLD_BRIGHT),
    ]
    for key, title, sub, col in row13:
        b = Image.new("RGBA", (284, 186), (0, 0, 0, 0))
        draw_panel_box(b, (0, 0, 284, 186), fill=(22, 34, 29, 248), border=COL_GOLD, accent=col, radius=16, corner_size=16)
        bd = ImageDraw.Draw(b)
        bd.text((142, 70), title, font=load_font(22, serif=True, bold=True), fill=col, anchor="mm")
        bd.text((142, 120), sub, font=load_font(17, serif=False, bold=True), fill=COL_CREAM, anchor="mm")
        b.save(ASSETS_DIR / f"pad_{key}.png")

    # Row 2 main action buttons: 284x200
    row2 = [
        ("y", "ATTAQUER (Y)", "Frappe & Attaque Chargée", COL_HEART),
        ("x", "SAUTER (X)", "Saut & Paravoile", COL_ZONAI_GLOW),
        ("a", "INTERAGIR (A)", "Examiner / Ramasser", COL_GOLD_BRIGHT),
        ("b", "COURIR (B)", "Sprint & Annuler Action", (255, 175, 95, 255)),
    ]
    for key, title, sub, col in row2:
        b = Image.new("RGBA", (284, 200), (0, 0, 0, 0))
        draw_panel_box(b, (0, 0, 284, 200), fill=(28, 42, 35, 250), border=COL_GOLD_BRIGHT, accent=col, radius=18, corner_size=18)
        bd = ImageDraw.Draw(b)
        bd.text((142, 76), title, font=load_font(23, serif=True, bold=True), fill=col, anchor="mm")
        bd.text((142, 128), sub, font=load_font(17, serif=False, bold=True), fill=COL_CREAM, anchor="mm")
        b.save(ASSETS_DIR / f"pad_{key}.png")

    # Row 4 wide system buttons: 580x186
    for key, title, sub, col in [
        ("minus_big", "TABLETTE PRU'HA  ( BOUTON - )", "Ouvrir la Carte, les Quêtes et le Journal en Jeu", COL_ZONAI_GLOW),
        ("plus_big", "SACOCHE & PAUSE  ( BOUTON + )", "Ouvrir l'Inventaire des Armes, Plats et Armures en Jeu", COL_GOLD_BRIGHT),
    ]:
        b = Image.new("RGBA", (580, 186), (0, 0, 0, 0))
        draw_panel_box(b, (0, 0, 580, 186), fill=(32, 38, 26, 250), border=COL_GOLD_BRIGHT, accent=col, radius=18, corner_size=18)
        bd = ImageDraw.Draw(b)
        bd.text((290, 70), title, font=load_font(26, serif=True, bold=True), fill=col, anchor="mm")
        bd.text((290, 122), sub, font=load_font(18, serif=False, bold=True), fill=COL_CREAM, anchor="mm")
        b.save(ASSETS_DIR / f"pad_{key}.png")


def main() -> None:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    generate_mfnt_font()
    generate_background()
    generate_nav_tabs()
    generate_ability_cards()
    generate_quick_and_bottom_bars()
    generate_three_maps()
    generate_arsenal_and_journal_cards()
    generate_gamepad_page_buttons()
    print("Generated all high-res TOTK assets and MFNT font in:", ASSETS_DIR)


if __name__ == "__main__":
    main()
