import json
import os
import copy
from PIL import Image, ImageDraw, ImageFont

ROOT = r"d:\Projet IA\Gemini\Mod dual screen zelda totk"
DS_DIR = os.path.join(ROOT, "eden-duo-companions", "packages", "TearsOfTheKingdom", "dualscreen")
ASSETS_DIR = os.path.join(DS_DIR, "assets")
DATA_JSON = os.path.join(ROOT, "totk_extracted", "totk_game_data.json")
ARTIFACT_DIR = r"C:\Users\Sick8\.gemini\antigravity\brain\f2635bd7-8d06-4177-bbff-ef7c9a1e1ab5"

def parse_argb(hex_str):
    h = hex_str.lstrip("#")
    if len(h) == 8:
        a, r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), int(h[6:8], 16)
        return (r, g, b, a)
    elif len(h) == 6:
        r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
        return (r, g, b, 255)
    return (255, 255, 255, 255)

def get_font(scale):
    px = max(14, int(scale * 7.5))
    totk_otf = os.path.join(ROOT, "totk_extracted", "ninP_RodinNTLG-B_DH_003_subset.otf")
    if os.path.exists(totk_otf):
        try:
            return ImageFont.truetype(totk_otf, px)
        except Exception:
            pass
    for fn in ("seguisb.ttf", "segoeui.ttf", "arialbd.ttf", "arial.ttf"):
        p = os.path.join(r"C:\Windows\Fonts", fn)
        if os.path.exists(p):
            return ImageFont.truetype(p, px)
    return ImageFont.load_default()

def main():
    with open(os.path.join(DS_DIR, "manifest.json"), "r", encoding="utf-8") as f:
        manifest = json.load(f)

    with open(DATA_JSON, "r", encoding="utf-8") as f:
        game_data = json.load(f)

    texts = {
        "totk.battery_text": "16 / 16",
        "totk.rupees_text": "4 850",
        "totk.arrows_text": "142",
        "totk.zonaite_text": "380",

        # Page 1 Gear: Weapon
        "totk.eq.weapon.name": "Épée royale [Corne de Lynel d'argent]",
        "totk.eq.weapon.icon": "file:assets/icons/Weapon_Sword_024.png",
        "totk.eq.weapon.fuse_icon": "file:assets/icons/Item_Enemy_130.png",
        "totk.eq.weapon.stat": "PUISSANCE : 79 (+55)",
        "totk.eq.weapon.dur_text": "DUR. 35/40",

        # Page 1 Gear: Bow
        "totk.eq.bow.name": "Arc de l'aigle",
        "totk.eq.bow.icon": "file:assets/icons/Weapon_Bow_038.png",
        "totk.eq.bow.stat": "PUISSANCE : 28  |  FLÈCHES : 142",
        "totk.eq.bow.dur_text": "DUR. 54/60",

        # Page 1 Gear: Shield
        "totk.eq.shield.name": "Bouclier d'Hylia [Écaille de dragon]",
        "totk.eq.shield.icon": "file:assets/icons/Weapon_Shield_030.png",
        "totk.eq.shield.fuse_icon": "file:assets/icons/Item_Enemy_106.png",
        "totk.eq.shield.stat": "GARDE : 90 (+15)",
        "totk.eq.shield.dur_text": "DUR. 785/800",

        "totk.ability_name": "EMPRISE - Manipulation d'objets",
        "totk.map.region_name": "Centre d'Hyrule - Fort de Guet",
        "totk.map.layer_name": "SURFACE - ROYAUME D'HYRULE",
        "totk.map.coords": "-0254   0102   0124",
        "totk.map.layer_tex": "file:assets/map_surface.png",
        "totk.map.sel.name": "Tour du fort de guet",
        "totk.map.sel.sub": "Tour de reconnaissance",
        "totk.map.sel.icon": "file:assets/marker_tower.png",
        "totk.map.sel.coords": "X: -299   Y: 143   Alt: 124m",

        "totk.inv.page_text": "1 / 16 objets",
        "totk.inv.detail.name": "Épée royale [Corne de Lynel d'argent]",
        "totk.inv.detail.icon": "file:assets/icons/Weapon_Sword_024.png",
        "totk.inv.detail.fuse_icon": "file:assets/icons/Item_Enemy_130.png",
        "totk.inv.detail.stat": "Puissance : 79 (Base 24 + 55)  |  Durabilité : 35/40  [ÉQUIPÉ]",
        "totk.inv.detail.desc": "Épée autrefois confiée aux chevaliers d'élite préposés à la garde royale. Sa puissance d'attaque est décuplée par la corne tranchante du Lynel d'argent.",
        "totk.inv.detail.equip_label": "ÉQUIPÉ DANS LE JEU [OK]",

        "totk.quest.page_text": "1 / 23 quêtes",
        "totk.quest.detail.name": "Les larmes du dragon",
        "totk.quest.detail.status": "STATUT : EN COURS D'ACCOMPLISSEMENT",
        "totk.quest.detail.desc": "Impa vous a expliqué que les géoglyphes apparus aux quatre coins d'Hyrule renferment les larmes du dragon blanc et les précieux souvenirs de la princesse Zelda à l'époque de la fondation d'Hyrule.",
    }

    ints = {
        "totk.map.valid": 1,
        "totk.inv.count": 16,
        "totk.quest.count": 23,

        "totk.eq.weapon.has_fuse": 1,
        "totk.eq.weapon.dur_pct": 88,
        "totk.eq.weapon.is_breaking": 0,

        "totk.eq.bow.dur_pct": 90,
        "totk.eq.bow.is_breaking": 0,

        "totk.eq.shield.has_fuse": 1,
        "totk.eq.shield.dur_pct": 98,
        "totk.eq.shield.is_breaking": 0,

        "totk.inv.detail.has_fuse": 1,
        "totk.inv.detail.dur_pct": 88,
        "totk.inv.detail.is_breaking": 0,
    }

    # Hearts
    for i in range(40):
        ints[f"totk.heart.{i}.vis"] = 1 if i < 30 else 0
        texts[f"totk.heart.{i}.src"] = (
            "file:assets/icon_heart.png" if i < 24 else
            ("file:assets/icon_heart_gold.png" if i < 30 else "file:assets/icon_heart_empty.png")
        )

    # Battery cells
    for i in range(8):
        ints[f"totk.battery.cell.{i}.vis"] = 1
        texts[f"totk.battery.cell.{i}.src"] = "file:assets/battery_cell.png"

    # Abilities
    for i in range(6):
        ints[f"totk.ability.{i}.sel"] = 1 if i == 0 else 0

    sample_weapons = [
        ("Weapon_Sword_024", "Épée royale", "79", "+55", 1, 1, "Item_Enemy_130", 88, 0, "DUR. 35/40"),
        ("Weapon_Sword_070", "Épée de légende", "85", "+55", 0, 1, "Item_Enemy_130", 100, 0, "DUR. 40/40"),
        ("Weapon_Sword_047", "Sabre de la garde", "72", "+40", 0, 1, "Item_Enemy_106", 8, 1, "DUR. 2/25 (CRITIQUE!)"),
        ("Weapon_Lsword_051", "Espadon royal", "68", "+34", 0, 1, "Item_Enemy_106", 80, 0, "DUR. 32/40"),
        ("Weapon_Spear_038", "Lance Zora", "46", "+26", 0, 1, "Item_Enemy_100", 65, 0, "DUR. 26/40"),
        ("Weapon_Sword_058", "Épée de Prodige", "62", "+30", 0, 1, "Item_Enemy_100", 75, 0, "DUR. 30/40"),
        ("Weapon_Lsword_060", "Lame de la divinité", "78", "+40", 0, 1, "Item_Enemy_130", 95, 0, "DUR. 57/60"),
        ("Weapon_Spear_024", "Hallebarde royale", "50", "+18", 0, 1, "Item_Enemy_100", 70, 0, "DUR. 28/40"),
    ]
    for s, (act, nm, val, fval, is_eq, is_vis, fuse_act, dur_p, is_brk, dtxt) in enumerate(sample_weapons):
        ints[f"totk.inv.item.{s}.vis"] = is_vis
        ints[f"totk.inv.item.{s}.sel"] = 1 if s == 0 else 0
        ints[f"totk.inv.item.{s}.eq"] = is_eq
        ints[f"totk.inv.item.{s}.has_fuse"] = 1 if fuse_act else 0
        ints[f"totk.inv.item.{s}.dur_pct"] = dur_p
        ints[f"totk.inv.item.{s}.is_breaking"] = is_brk
        texts[f"totk.inv.item.{s}.icon"] = f"file:assets/icons/{act}.png"
        texts[f"totk.inv.item.{s}.fuse_icon"] = f"file:assets/icons/{fuse_act}.png"
        texts[f"totk.inv.item.{s}.name"] = nm
        texts[f"totk.inv.item.{s}.val"] = f"ATQ {val} ({fval})"
        texts[f"totk.inv.item.{s}.dur_text"] = dtxt

    sample_quests = [
        ("Les larmes du dragon", 0),
        ("Enquête sur les phénomènes régionaux", 0),
        ("À la recherche de la princesse Zelda", 1),
        ("Le secret des vestiges circulaires", 1),
        ("L'épée perdue du Héros", 2),
        ("Le cinquième Sage : Mineru", 2),
    ]
    for s, (qnm, qstate) in enumerate(sample_quests):
        ints[f"totk.quest.item.{s}.vis"] = 1
        ints[f"totk.quest.item.{s}.sel"] = 1 if s == 0 else 0
        texts[f"totk.quest.item.{s}.name"] = qnm
        ints[f"totk.quest.item.{s}.is_active"] = 1 if qstate == 0 else 0
        ints[f"totk.quest.item.{s}.is_done"]   = 1 if qstate == 1 else 0
        ints[f"totk.quest.item.{s}.is_ready"]  = 1 if qstate == 2 else 0

    img_cache = {}
    def load_img(src):
        if not src or not src.startswith("file:"):
            return None
        rel = src[5:]
        p = os.path.join(DS_DIR, rel)
        if not os.path.exists(p):
            return None
        if p not in img_cache:
            img_cache[p] = Image.open(p).convert("RGBA")
        return img_cache[p]

    page_out_names = {
        "ready": "preview_pruha.png",
        "map": "preview_carte.png",
        "inventory": "preview_arsenal.png",
        "quests": "preview_journal.png",
    }

    for page in manifest["pages"]:
        pid = page["id"]
        canvas = Image.new("RGBA", (1240, 1080), (10, 15, 19, 255))
        draw = ImageDraw.Draw(canvas)

        # Draw ScrollRegions bars if present
        for sreg in page.get("scrolls", []):
            rx, ry, rw, rh = sreg["rect"]
            bar_track = sreg.get("bar_track")
            bar_col = sreg.get("bar")
            bar_w = sreg.get("bar_w", 6)
            bx = rx + rw - bar_w
            if bar_track:
                draw.rectangle([bx, ry, rx + rw, ry + rh], fill=parse_argb(bar_track))
            if bar_col:
                thumb_h = int(rh * 0.45)
                thumb_y = ry + int(rh * 0.1)
                draw.rectangle([bx, thumb_y, rx + rw, thumb_y + thumb_h], fill=parse_argb(bar_col))

        expanded_widgets = []
        for w in page["widgets"]:
            if w.get("repeat", 0) > 0:
                count = min(w["repeat"], ints.get(w.get("repeat_bind", ""), 8))
                cols = w.get("repeat_cols", 1)
                dx = w.get("repeat_dx", 0)
                rdy = w.get("repeat_row_dy", w.get("repeat_dy", 0))
                for i in range(count):
                    col = i % cols if cols > 0 else 0
                    row = i // cols if cols > 0 else i
                    cw = copy.deepcopy(w)
                    cw["rect"][0] += col * dx
                    cw["rect"][1] += row * rdy
                    del cw["repeat"]
                    for k in ("bind", "bind_text", "src_bind", "need_bind", "hide_bind"):
                        if k in cw and "{i}" in cw[k]:
                            cw[k] = cw[k].replace("{i}", str(i))
                    expanded_widgets.append(cw)
            else:
                expanded_widgets.append(w)

        for w in expanded_widgets:
            nb = w.get("need_bind")
            if nb:
                negate = nb.startswith("!")
                key = nb[1:] if negate else nb
                val = ints.get(key, 0)
                if negate and val != 0:
                    continue
                if not negate and val == 0:
                    continue

            wtype = w["type"]
            rx, ry, rw, rh = w["rect"]

            if wtype == "rect":
                if w.get("bg"):
                    bg = parse_argb(w["bg"])
                    if bg[3] > 0:
                        overlay = Image.new("RGBA", (rw, rh), bg)
                        canvas.alpha_composite(overlay, (rx, ry))
                fr = w.get("frame", 0)
                if fr > 0 and w.get("color"):
                    col = parse_argb(w["color"])
                    if col[3] > 0:
                        draw.rectangle([rx, ry, rx + rw - 1, ry + rh - 1], outline=col, width=fr)

            elif wtype == "bar":
                bg_col = parse_argb(w.get("bg", "#33111A20"))
                fill_col = parse_argb(w.get("color", "#FF3CE8B5"))
                val = ints.get(w.get("bind", ""), 100)
                max_v = w.get("max", 100)
                pct = max(0.0, min(1.0, float(val) / float(max_v)))
                draw.rectangle([rx, ry, rx + rw - 1, ry + rh - 1], fill=bg_col)
                fw = int(rw * pct)
                if fw > 0:
                    draw.rectangle([rx, ry, rx + fw - 1, ry + rh - 1], fill=fill_col)
                fr = w.get("frame", 0)
                if fr > 0:
                    draw.rectangle([rx, ry, rx + rw - 1, ry + rh - 1], outline=fill_col, width=fr)

            elif wtype == "map":
                map_img = load_img("file:assets/map_surface.png")
                if map_img:
                    mw, mh = map_img.size
                    if w.get("follow_window"):
                        crop = map_img.crop((int(mw * 0.35), int(mh * 0.32), int(mw * 0.62), int(mh * 0.62)))
                    else:
                        crop = map_img.crop((int(mw * 0.12), int(mh * 0.10), int(mw * 0.88), int(mh * 0.90)))
                    resized = crop.resize((rw, rh), Image.Resampling.LANCZOS)
                    canvas.alpha_composite(resized, (rx, ry))

                    shrine_ic = load_img("file:assets/marker_shrine.png")
                    tower_ic = load_img("file:assets/marker_tower.png")
                    tear_ic = load_img("file:assets/marker_tear.png")
                    player_ic = load_img("file:assets/marker_player.png")
                    for s_item in game_data.get("shrines", [])[:45]:
                        if s_item.get("field") == "Sky":
                            continue
                        sx_norm = (float(s_item["x"]) + 4500.0) / 9000.0
                        sy_norm = (-float(s_item["z"]) + 3800.0) / 7600.0
                        px = int(rx + sx_norm * rw)
                        py = int(ry + (1.0 - sy_norm) * rh)
                        if rx + 24 < px < rx + rw - 24 and ry + 24 < py < ry + rh - 24 and shrine_ic:
                            ic = shrine_ic.resize((36, 36), Image.Resampling.LANCZOS)
                            canvas.alpha_composite(ic, (px - 18, py - 18))
                    for t_item in game_data.get("towers", []):
                        sx_norm = (float(t_item["x"]) + 4500.0) / 9000.0
                        sy_norm = (-float(t_item["z"]) + 3800.0) / 7600.0
                        px = int(rx + sx_norm * rw)
                        py = int(ry + (1.0 - sy_norm) * rh)
                        if rx + 24 < px < rx + rw - 24 and ry + 24 < py < ry + rh - 24 and tower_ic:
                            ic = tower_ic.resize((44, 44), Image.Resampling.LANCZOS)
                            canvas.alpha_composite(ic, (px - 22, py - 22))
                    if player_ic:
                        pic = player_ic.resize((58, 58), Image.Resampling.LANCZOS)
                        canvas.alpha_composite(pic, (rx + rw // 2 - 29, ry + rh // 2 - 29))

            elif wtype == "image":
                src = w.get("src") or texts.get(w.get("src_bind", ""), "")
                im = load_img(src)
                if im and rw > 0 and rh > 0:
                    resized = im.resize((rw, rh), Image.Resampling.LANCZOS)
                    canvas.alpha_composite(resized, (rx, ry))

            elif wtype == "label":
                txt = w.get("text") or texts.get(w.get("bind_text", ""), "")
                if not txt:
                    continue
                scale = w.get("text_scale", 3)
                fnt = get_font(scale)
                col = parse_argb(w.get("color", "#FFFFFFFF"))
                align = w.get("align", "left")
                wrap_w = w.get("wrap_width", 0)
                if wrap_w > 0:
                    words = txt.split(" ")
                    lines = []
                    cur = ""
                    for word in words:
                        test = (cur + " " + word).strip()
                        bbox = draw.textbbox((0, 0), test, font=fnt)
                        if bbox[2] - bbox[0] <= wrap_w or not cur:
                            cur = test
                        else:
                            lines.append(cur)
                            cur = word
                    if cur:
                        lines.append(cur)
                    max_l = w.get("max_lines", len(lines))
                    for li, ln in enumerate(lines[:max_l]):
                        draw.text((rx, ry + li * int(scale * 9)), ln, font=fnt, fill=col)
                else:
                    bbox = draw.textbbox((0, 0), txt, font=fnt)
                    tw = bbox[2] - bbox[0]
                    tx = rx - tw // 2 if align == "center" else (rx - tw if align == "right" else rx)
                    draw.text((tx, ry), txt, font=fnt, fill=col)

        out_fn = page_out_names.get(pid)
        if out_fn:
            out_path = os.path.join(ARTIFACT_DIR, out_fn)
            canvas.convert("RGB").save(out_path, "PNG")
            print(f"Saved preview {out_path}")

if __name__ == "__main__":
    main()
