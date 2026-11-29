"""
Fixes the missing tiles in map_surface.png and map_sky.png (which have _TTT / _TTTT suffixes),
composites multi-layer TOTK map markers (Shrine, Lightroot, Tower, Heart, Logo),
and ensures all Purah Pad UI textures are crisp and authentic.
"""
import os
import sys
import struct
import zstandard as zstd
from PIL import Image, ImageEnhance

sys.path.insert(0, r"d:\Projet IA\Gemini\Mod dual screen zelda totk\eden-duo-companions\tools\totk")
from extract_exefs import aes_ctr_read, OUT_DIR
from inspect_totk_nca import load_keys, parse_fs0, inspect_nca, XCI_PATH, KEYS_PATH, TITLE_KEYS_PATH
from bntx_decoder import parse_bntx, decode_bntx_texture
from extract_totk_assets import parse_sarc, tint_alpha_mask, ASSETS_DIR

def composite_center(base_size, layers):
    canvas = Image.new("RGBA", base_size, (0, 0, 0, 0))
    for img, size, rgb_mask in layers:
        if img is None:
            continue
        layer = img.convert("RGBA")
        if rgb_mask is not None:
            layer = tint_alpha_mask(layer, rgb_mask)
        if size is not None and layer.size != size:
            layer = layer.resize(size, Image.Resampling.LANCZOS)
        ox = (base_size[0] - layer.width) // 2
        oy = (base_size[1] - layer.height) // 2
        canvas.alpha_composite(layer, (ox, oy))
    return canvas

def main():
    with open(os.path.join(OUT_DIR, "romfs_files.txt"), "r", encoding="utf-8") as f:
        files = {l.split("\t")[0]: (int(l.split("\t")[1]), int(l.split("\t")[2])) for l in f if l.strip()}

    prod_keys = load_keys(KEYS_PATH)
    title_keys = load_keys(TITLE_KEYS_PATH)
    with open(XCI_PATH, "rb") as f:
        f.seek(0x100)
        hdr_off = 0 if f.read(4) == b"HEAD" else 0x1000
        f.seek(hdr_off + 0x130)
        hfs_offset, _ = struct.unpack("<QQ", f.read(16))
        parts = parse_fs0(f, hfs_offset + hdr_off)
        sec_files = parse_fs0(f, parts["secure"][0])
        nca_info = inspect_nca(f, *sec_files["9d827368992a2faafa9062aa5458b7ec.nca"], prod_keys, title_keys, "1.0.0")
        _, sec_start, sec_end, fsh = nca_info["sections"][1]
        upper_iv = struct.unpack("<Q", fsh[0x140:0x148])[0]
        max_layers = struct.unpack("<I", fsh[0x14:0x18])[0]
        romfs_base, _, _ = struct.unpack("<QQI", fsh[0x18 + (max_layers - 2) * 24 : 0x18 + (max_layers - 2) * 24 + 20])

        def read_file(path):
            off, sz = files[path]
            return aes_ctr_read(f, nca_info["offset"], sec_start, romfs_base + off, sz, nca_info["ctr_key"], upper_iv)

        zsdic_sarc = parse_sarc(zstd.ZstdDecompressor().decompress(read_file("Pack/ZsDic.pack.zs")))
        dicts = {k: zstd.ZstdCompressionDict(v) for k, v in zsdic_sarc.items()}
        zs_decomp = zstd.ZstdDecompressor(dict_data=dicts["zs.zsdic"])

        def decomp(data):
            try:
                return zstd.ZstdDecompressor().decompress(data)
            except Exception:
                return zs_decomp.decompress(data)

        # Index all map tiles by prefix and (col, row)
        tile_candidates = {"G": {}, "S": {}}
        for p in files:
            if p.startswith("UI/Map/MainField/") and p.endswith(".bntx.zs"):
                bname = os.path.basename(p)
                pfx = bname[0]
                if pfx in tile_candidates:
                    parts_b = bname.split("_")
                    if len(parts_b) >= 3 and "-" in parts_b[1] and parts_b[2].split(".")[0] == "02":
                        try:
                            c_s, r_s = parts_b[1].split("-")
                            tile_candidates[pfx].setdefault((int(c_s), int(r_s)), []).append(p)
                        except ValueError:
                            pass

        for prefix, out_file, bg_rgba in [
            ("G", "map_surface.png", (24, 30, 26, 255)),
            ("S", "map_sky.png", (16, 28, 38, 255)),
        ]:
            print(f"Stitching complete {out_file} from UI/Map/MainField/{prefix}_XX-YY_02*...")
            canvas = Image.new("RGBA", (12 * 300, 10 * 300), bg_rgba)
            if prefix == "S":
                surf_path = os.path.join(ASSETS_DIR, "map_surface.png")
                if os.path.exists(surf_path):
                    surf_bg = Image.open(surf_path).convert("RGBA").resize((12 * 300, 10 * 300), Image.Resampling.BILINEAR)
                    surf_bg = ImageEnhance.Brightness(surf_bg).enhance(0.32)
                    canvas.paste(surf_bg, (0, 0))
            found_cnt = 0
            for col in range(12):
                for row in range(10):
                    cands = tile_candidates[prefix].get((col, row), [])
                    if not cands:
                        continue
                    # Pick variant with the most 'T's (all map modifications / sky islands / towers unlocked)
                    cands.sort(key=lambda x: (os.path.basename(x).count("T"), x))
                    chosen = cands[-1]
                    bntx = decomp(read_file(chosen))
                    meta = list(parse_bntx(bntx).values())[0]
                    tile_img = decode_bntx_texture(bntx, meta)
                    canvas.paste(tile_img, (col * 300, row * 300), tile_img)
                    found_cnt += 1
            print(f"  Stitched {found_cnt}/120 tiles for {prefix}")
            final_map = canvas.resize((2400, 2000), Image.Resampling.LANCZOS)
            final_map.save(os.path.join(ASSETS_DIR, out_file), optimize=True)
            print(f"  Saved {out_file} ({final_map.size})")

        # Composite Multi-layer Markers & Logo from Common.Product.100.Nin_NX_NVN.blarc.zs
        common_sarc = parse_sarc(decomp(read_file("UI/LayoutArchive/Common.Product.100.Nin_NX_NVN.blarc.zs")))
        common_bntx = common_sarc["timg/__Combined.bntx"]
        common_meta = parse_bntx(common_bntx)

        def get_tex(name):
            if name in common_meta:
                return decode_bntx_texture(common_bntx, common_meta[name])
            return None

        CYAN_OUTER = (15, 185, 255)
        CYAN_INNER = (135, 240, 255)
        GOLD_OUTER = (225, 175, 55)
        GOLD_INNER = (255, 235, 130)

        # 1. Shrine Marker
        shrine_img = composite_center((64, 64), [
            (get_tex("Nt_MapDungeonNew_02^w"), (64, 64), None),
            (get_tex("MapIconDungeon_L_Frame^s"), (54, 54), CYAN_OUTER),
            (get_tex("MapIconDungeon_L_Icon^s"), (46, 46), CYAN_INNER),
        ])
        shrine_img.save(os.path.join(ASSETS_DIR, "marker_shrine.png"))

        # 2. Lightroot Marker
        lightroot_img = composite_center((64, 64), [
            (get_tex("Nt_MapDungeonNew_02^w"), (64, 64), None),
            (get_tex("MapIconArrivalPoint_L_FrameL^s"), (54, 54), CYAN_OUTER),
            (get_tex("MapIconArrivalPoint_L_FrameIcon^s"), (46, 46), (175, 250, 255)),
        ])
        lightroot_img.save(os.path.join(ASSETS_DIR, "marker_lightroot.png"))

        # 3. Skyview Tower Marker
        tower_img = composite_center((64, 64), [
            (get_tex("Nt_MapTowerNewF_01^w"), (64, 64), None),
            (get_tex("MapIconTower_00^s"), (54, 54), CYAN_OUTER),
            (get_tex("MapIconTower_01^s"), (48, 48), CYAN_INNER),
        ])
        tower_img.save(os.path.join(ASSETS_DIR, "marker_tower.png"))

        # 4. Complete TOTK Logo (Ouroboros + Master Sword + Title Lettering)
        logo_img = composite_center((760, 340), [
            (get_tex("Logo_Element_L^s"), (310, 310), (75, 215, 165)),
            (get_tex("Logo_EN_L_Full_00^w"), (230, 320), None),
            (get_tex("Logo_FR_L_00^s") or get_tex("Logo_EN_L_00^s"), (720, 250), (245, 232, 195)),
        ])
        logo_img.save(os.path.join(ASSETS_DIR, "totk_logo.png"))

        # 5. Hearts (Full, Gold, Empty)
        if "HeartFrameL_00^w" in common_meta and "HeartWL_00^s" in common_meta:
            h_frame = get_tex("HeartFrameL_00^w")
            h_fill = get_tex("HeartWL_00^s")
            composite_center((52, 52), [
                (h_frame, (50, 50), None),
                (h_fill, (42, 42), (245, 50, 65)),
            ]).save(os.path.join(ASSETS_DIR, "icon_heart.png"))
            composite_center((52, 52), [
                (h_frame, (50, 50), None),
                (h_fill, (42, 42), (255, 215, 45)),
            ]).save(os.path.join(ASSETS_DIR, "icon_heart_gold.png"))
            composite_center((52, 52), [
                (h_frame, (50, 50), None),
                (h_fill, (42, 42), (40, 38, 35)),
            ]).save(os.path.join(ASSETS_DIR, "icon_heart_empty.png"))

        print("Successfully updated maps, markers, hearts, and logo!")

if __name__ == "__main__":
    main()
