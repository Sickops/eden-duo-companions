#!/usr/bin/env python3
"""Render visual previews of all 5 TOTK Purah Pad Companion pages."""

import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ds_dir = Path(r"d:\Projet IA\Gemini\Mod dual screen zelda totk\eden-duo-companions\packages\TearsOfTheKingdom\dualscreen")
art_dir = Path(r"C:\Users\Sick8\.gemini\antigravity\brain\f2635bd7-8d06-4177-bbff-ef7c9a1e1ab5")
manifest = json.loads((ds_dir / "manifest.json").read_text(encoding="utf-8"))

font_map = {
    4: ImageFont.truetype(r"C:\Windows\Fonts\segoeuib.ttf", 20),
    5: ImageFont.truetype(r"C:\Windows\Fonts\segoeuib.ttf", 24),
    6: ImageFont.truetype(r"C:\Windows\Fonts\segoeuib.ttf", 29),
    7: ImageFont.truetype(r"C:\Windows\Fonts\segoeuib.ttf", 34),
}

sample_vals = {
    "health_hearts": 15,
    "max_hearts": 15,
    "totk.battery.cells": 4,
    "rupees": 1250,
    "totk.zonaite": 185,
    "totk.poes": 140,
    "totk.arrows": 64,
    "totk.shrines": 42,
    "totk.lightroots": 28,
    "totk.towers": 8,
    "totk.tears": 5,
    "totk.koroks": 115,
}


def parse_col(h: str) -> tuple[int, int, int, int]:
    h = h.lstrip("#")
    if len(h) == 8:
        a, r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), int(h[6:8], 16)
        return (r, g, b, a)
    return (255, 255, 255, 255)


for page in manifest["pages"]:
    canvas = Image.new("RGBA", (1240, 1080), (9, 14, 12, 255))
    draw = ImageDraw.Draw(canvas)
    for w in page["widgets"]:
        wt = w.get("type", "label")
        x, y, rw, rh = w["rect"]
        if wt == "image":
            src = w.get("src", "")
            if src.startswith("file:"):
                im = Image.open(ds_dir / src[5:]).convert("RGBA")
                if im.size != (rw, rh):
                    im = im.resize((rw, rh), Image.Resampling.LANCZOS)
                canvas.alpha_composite(im, (x, y))
        elif wt == "bar":
            v = sample_vals.get(w.get("bind", ""), 50)
            mv = sample_vals.get(w.get("max_bind", ""), w.get("max", 100))
            draw.rounded_rectangle(
                [x, y, x + rw, y + rh],
                radius=4,
                fill=parse_col(w.get("bg", "#FF111111")),
                outline=(232, 209, 145, 160),
                width=1,
            )
            fw = int(rw * min(1.0, v / max(1, mv)))
            if fw > 0:
                draw.rounded_rectangle(
                    [x + 2, y + 2, x + fw - 2, y + rh - 2],
                    radius=3,
                    fill=parse_col(w.get("color", "#FF00E8AC")),
                )
        elif wt in ("label", "value"):
            sc = w.get("text_scale", 5)
            f = font_map.get(sc, font_map[5])
            if wt == "value":
                v = sample_vals.get(w.get("bind", ""), 0)
                txt = f"{v:,}".replace(",", " ") if w.get("group") else str(v)
                if "max" in w and "max_sep" in w:
                    txt = f"{v}{w['max_sep']}{w['max']}"
            else:
                txt = w.get("text", "")
            col = parse_col(w.get("color", "#FFF6F1E1"))
            al = w.get("align", "left")
            tx = x + rw // 2 if al == "center" else (x + rw if al == "right" else x)
            anc = "mm" if al == "center" else ("rm" if al == "right" else "lm")
            draw.text((tx, y + rh // 2), txt, font=f, fill=col, anchor=anc)
    canvas.save(art_dir / f"preview_{page['id']}.png")

print("Saved all 5 page previews!")
