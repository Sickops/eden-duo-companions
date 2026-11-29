import os
import sys
import struct
import zstandard as zstd
from PIL import Image, ImageEnhance, ImageOps

sys.path.insert(0, r"d:\Projet IA\Gemini\Mod dual screen zelda totk\eden-duo-companions\tools\totk")
from extract_exefs import aes_ctr_read, OUT_DIR
from inspect_totk_nca import load_keys, parse_fs0, inspect_nca, XCI_PATH, KEYS_PATH, TITLE_KEYS_PATH
from bntx_decoder import parse_bntx, decode_bntx_texture

ASSETS_DIR = r"d:\Projet IA\Gemini\Mod dual screen zelda totk\eden-duo-companions\packages\TearsOfTheKingdom\dualscreen\assets"

def parse_sarc(data):
    bom = "<" if struct.unpack("<H", data[6:8])[0] == 0xFEFF else ">"
    data_off = struct.unpack(bom + "I", data[12:16])[0]
    sfat_cnt = struct.unpack(bom + "H", data[26:28])[0]
    sfnt_off = 20 + 12 + sfat_cnt * 16 + 8
    out = {}
    for i in range(sfat_cnt):
        e_off = 32 + i * 16
        h, attr, s_off, e_dat = struct.unpack(bom + "IIII", data[e_off : e_off + 16])
        n_off = sfnt_off + (attr & 0xFFFF) * 4
        name = data[n_off : data.find(b"\x00", n_off)].decode("utf-8", errors="ignore")
        out[name] = data[data_off + s_off : data_off + e_dat]
    return out

def colorize_bc5_ability(raw_img, core_rgb, glow_rgb):
    # raw_img has R = core intensity, G = glow intensity
    r, g, _, _ = raw_img.split()
    w, h = raw_img.size
    r_bytes = r.tobytes()
    g_bytes = g.tobytes()
    out = bytearray(w * h * 4)
    cr, cg, cb = core_rgb
    gr, gg, gb = glow_rgb
    for i in range(w * h):
        rv = r_bytes[i] / 255.0
        gv = g_bytes[i] / 255.0
        a = min(1.0, max(rv, gv * 1.15))
        if a <= 0.01:
            continue
        # Blend glow color with bright core color
        pr = min(255, int(gr * gv * (1.0 - rv * 0.6) + cr * rv))
        pg = min(255, int(gg * gv * (1.0 - rv * 0.6) + cg * rv))
        pb = min(255, int(gb * gv * (1.0 - rv * 0.6) + cb * rv))
        out[i * 4] = pr
        out[i * 4 + 1] = pg
        out[i * 4 + 2] = pb
        out[i * 4 + 3] = int(a * 255)
    return Image.frombytes("RGBA", (w, h), bytes(out))

def tint_alpha_mask(img, rgb):
    # Many UI textures in Common.blarc are BC4 (1-channel intensity in R, or R=G=B with A)
    r, g, b, a = img.split()
    w, h = img.size
    rb = r.tobytes()
    ab = a.tobytes()
    out = bytearray(w * h * 4)
    tr, tg, tb = rgb
    for i in range(w * h):
        # If alpha is all 255, use R as alpha; otherwise use R*A
        lum = rb[i]
        alp = ab[i]
        final_a = lum if alp == 255 else (lum * alp) // 255
        out[i * 4] = tr
        out[i * 4 + 1] = tg
        out[i * 4 + 2] = tb
        out[i * 4 + 3] = final_a
    return Image.frombytes("RGBA", (w, h), bytes(out))

def main():
    os.makedirs(ASSETS_DIR, exist_ok=True)
    os.makedirs(os.path.join(ASSETS_DIR, "icons"), exist_ok=True)

    with open(os.path.join(OUT_DIR, "romfs_files.txt"), "r", encoding="utf-8") as f:
        files = {l.split("\t")[0]: (int(l.split("\t")[1]), int(l.split("\t")[2])) for l in f}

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

        # 1. Stitch 3 Full Map Layers (Surface G_, Sky S_, Depths U_) at zoom level 02 (300x300 per tile -> 3600x3000 -> downscaled to 2400x2000 for crisp, fast loading)
        for prefix, out_file, bg_rgba in [
            ("G", "map_surface.png", (24, 30, 26, 255)),
            ("S", "map_sky.png", (16, 28, 38, 255)),
            ("U", "map_depths.png", (8, 10, 18, 255)),
        ]:
            print(f"Stitching {out_file} from UI/Map/MainField/{prefix}_XX-YY_02...")
            canvas = Image.new("RGBA", (12 * 300, 10 * 300), bg_rgba)
            if prefix == "S":
                # Give Sky map a subtle darkened Surface reference underneath so Sky islands have geographical context!
                surf_path = os.path.join(ASSETS_DIR, "map_surface.png")
                if os.path.exists(surf_path):
                    surf_bg = Image.open(surf_path).convert("RGBA").resize((12 * 300, 10 * 300), Image.Resampling.BILINEAR)
                    surf_bg = ImageEnhance.Brightness(surf_bg).enhance(0.32)
                    canvas.paste(surf_bg, (0, 0))
            for col in range(12):
                for row in range(10):
                    stem = f"UI/Map/MainField/{prefix}_{col:02d}-{row:02d}_02"
                    chosen = None
                    for suffix in ["_T.bntx.zs", "_TT.bntx.zs", "_TF.bntx.zs", "_FT.bntx.zs", ".bntx.zs", "_F.bntx.zs", "_FF.bntx.zs"]:
                        if stem + suffix in files:
                            chosen = stem + suffix
                            break
                    if not chosen:
                        continue
                    bntx = decomp(read_file(chosen))
                    meta = list(parse_bntx(bntx).values())[0]
                    tile_img = decode_bntx_texture(bntx, meta)
                    canvas.paste(tile_img, (col * 300, row * 300), tile_img)
            # Save at 2400x2000 (200px per 1000m grid square)
            final_map = canvas.resize((2400, 2000), Image.Resampling.LANCZOS)
            final_map.save(os.path.join(ASSETS_DIR, out_file), optimize=True)
            print(f"  Saved {out_file} ({final_map.size})")

        # 2. Extract Purah Pad Ability Icons from TexToGo/*.txtg
        abilities = [
            ("TexToGo/Icon_Ultrahand_01_Fia.txtg", "ability_ultrahand.png", (255, 235, 120), (255, 95, 25)),
            ("TexToGo/Icon_Scrabuild_01_Fia.txtg", "ability_fuse.png", (210, 255, 245), (30, 225, 185)),
            ("TexToGo/Icon_Tooreroof_01_Fia.txtg", "ability_ascend.png", (220, 255, 200), (65, 235, 115)),
            ("TexToGo/Icon_Modoreco_01_Fia.txtg", "ability_recall.png", (255, 248, 175), (240, 195, 40)),
            ("TexToGo/Icon_Blueprint_01_Fia.txtg", "ability_autobuild.png", (235, 210, 255), (175, 95, 255)),
        ]
        for txtg_path, out_name, core_c, glow_c in abilities:
            data = read_file(txtg_path)
            w, h = struct.unpack("<HH", data[8:12])
            mips = data[14]
            zstd_pos = 0x50 + mips * 12
            comp_sz = struct.unpack("<I", data[0x70:0x74])[0]
            raw = zstd.ZstdDecompressor().decompress(data[zstd_pos : zstd_pos + comp_sz])
            meta = {"width": w, "height": h, "format": 0x1E01, "block_height_log2": 2, "channels": [2, 3, 4, 5], "mip0": 0}
            bc5_img = decode_bntx_texture(raw, meta)
            col_img = colorize_bc5_ability(bc5_img, core_c, glow_c)
            col_img.save(os.path.join(ASSETS_DIR, out_name))
            print(f"  Saved {out_name} ({col_img.size})")

        # 3. Extract Real UI Icons & Sprites from Common.Product.100.Nin_NX_NVN.blarc.zs
        common_sarc = parse_sarc(decomp(read_file("UI/LayoutArchive/Common.Product.100.Nin_NX_NVN.blarc.zs")))
        common_bntx = common_sarc["timg/__Combined.bntx"]
        common_meta = parse_bntx(common_bntx)

        # Direct RGBA textures (^w)
        rgba_exports = [
            ("Nt_RupeeIconNew_00^w", "icon_rupee.png"),
            ("NumDisplay_82x82_MinusRupee^w", "icon_poe.png"),
            ("NumDisplay_82x82_EnergyMaterial^w", "icon_crystallized_charge.png"),
            ("NumDisplay_82x82_Energy_Material_01^w", "icon_zonai_charge.png"),
            ("Nt_HeartNew_00^w", "icon_heart_raw.png"),
            ("BonusIcon72_HeartHalfColor_00^w", "icon_heart.png"),
            ("BonusIcon72_GanbariEx_00^w", "icon_stamina_ex.png"),
            ("Nt_PauseIconGanbari_00^w", "icon_stamina.png"),
            ("LoadEnergy_00^w", "icon_battery.png"),
            ("LoadArrivalPoint_00^w", "marker_lightroot.png"),
            ("Nt_MapDungeonNew_02^w", "marker_shrine.png"),
            ("Nt_MapDungeonNewF_01^w", "marker_shrine_lg.png"),
            ("Nt_MapTowerNewF_01^w", "marker_tower.png"),
            ("MapIconKorok^w", "marker_korok.png"),
            ("Nt_KologNuts_00^w", "icon_korok_seed.png"),
            ("MapIconBuildingStableInn_58x58^w", "marker_stable.png"),
            ("MapIconBuildingVillage_58x58^w", "marker_village.png"),
            ("MapIconBuildingCastle_58x58^w", "marker_castle.png"),
            ("MapIconCaveL_72x72^w", "marker_cave.png"),
            ("MapIconStar_72x72^w", "marker_star.png"),
            ("MapIconTreasureBox_72x72^w", "marker_chest.png"),
            ("MapIconSkull_72x72^w", "marker_skull.png"),
            ("MapIconWeapon_72x72^w", "marker_weapon.png"),
            ("MapIconCuisine_72x72^w", "marker_cooking.png"),
            ("Nt_MapIconPlayer_01^w", "marker_player.png"),
            ("Nt_MapPinNewFL_00^w", "marker_pin_red.png"),
            ("Nt_MapPinNew2FL_00^w", "marker_pin_blue.png"),
            ("Nt_MapPinNew3FL_00^w", "marker_pin_yellow.png"),
            ("Nt_MapPinNew4FL_00^w", "marker_pin_green.png"),
            ("Nt_MapPinNew5FL_00^w", "marker_pin_purple.png"),
            ("Logo_EN_L_Full_00^w", "totk_logo.png"),
            ("Amiibo^w", "ability_amiibo.png"),
            ("BonusIcon72_AttackUp_00^w", "badge_attack.png"),
            ("BonusIcon72_ShieldUp_00^w", "badge_defense.png"),
            ("BonusIcon72_Bow5_00^w", "badge_bow5.png"),
            ("HiddenScrollPouchIcon_00^w", "icon_earthwake.png"),
        ]
        for tex_name, out_name in rgba_exports:
            if tex_name in common_meta:
                img = decode_bntx_texture(common_bntx, common_meta[tex_name])
                img.save(os.path.join(ASSETS_DIR, out_name))
                print(f"  Extracted Common RGBA: {tex_name} -> {out_name} ({img.size})")

        # Single-channel BC4 masks (^s) tinted to authentic Purah Pad colors
        mask_exports = [
            ("MapIconDragonTears_00^s", "marker_tear.png", (145, 245, 215)),
            ("MapTabIcon_Sky^s", "tab_sky.png", (140, 235, 255)),
            ("MapTabIcon_Ground^s", "tab_surface.png", (130, 240, 185)),
            ("MapTabIcon_Cave^s", "tab_depths.png", (215, 145, 255)),
            ("IconWeapon_72x72^s", "cat_weapon.png", (235, 228, 200)),
            ("IconBow_72x72^s", "cat_bow.png", (235, 228, 200)),
            ("IconShield_72x72^s", "cat_shield.png", (235, 228, 200)),
            ("IconEquipment_72x72^s", "cat_armor.png", (235, 228, 200)),
            ("IconMaterial_72x72^s", "cat_material.png", (235, 228, 200)),
            ("IconCuisine_72x72^s", "cat_food.png", (235, 228, 200)),
            ("IconBluePrint_72x72^s", "cat_zonai.png", (110, 235, 195)),
            ("IconSystem_72x72^s", "cat_key.png", (245, 215, 125)),
            ("CategoryIconSh_MainChallenge_160x160^s", "quest_main.png", (245, 210, 105)),
            ("CategoryIconSh_ImportantMiniChallenge^s", "quest_adventure.png", (110, 235, 195)),
            ("CategoryIconSh_ShrineChallenge_140x140^s", "quest_shrine.png", (115, 215, 255)),
            ("CategoryIconSh_MiniChallenge_140x140^s", "quest_side.png", (215, 225, 210)),
            ("CategoryIconSh_Memory_140x140^s", "quest_memory.png", (165, 245, 215)),
            ("Logo_Element_L^s", "ouroboros_ring.png", (75, 210, 165)),
            ("DecoPatternRipplesL800^s", "purah_ripples.png", (65, 190, 155)),
            ("AppLineSplit_00^s", "purah_divider.png", (195, 175, 115)),
            ("Nt_WeatherIcon_00^s", "weather_sun.png", (255, 220, 100)),
            ("Nt_WeatherIcon_01^s", "weather_cloud.png", (200, 215, 225)),
            ("Nt_WeatherIcon_02^s", "weather_rain.png", (115, 195, 255)),
            ("Nt_WeatherIcon_03^s", "weather_storm.png", (245, 230, 95)),
            ("Nt_WeatherIcon_04^s", "weather_snow.png", (220, 245, 255)),
            ("CameraFocusQ_00^s", "ability_camera.png", (115, 225, 255)),
            ("SageSoulIcon_Wind^s", "sage_wind.png", (120, 245, 195)),
            ("SageSoulIcon_Fire^s", "sage_fire.png", (255, 135, 85)),
            ("SageSoulIcon_Water^s", "sage_water.png", (105, 205, 255)),
            ("SageSoulIcon_Thunder^s", "sage_thunder.png", (255, 230, 95)),
            ("SageSoulIcon_Soul^s", "sage_spirit.png", (205, 165, 255)),
            ("MapIconDungeonLarge_L_Rito^s", "marker_temple_wind.png", (120, 245, 195)),
            ("MapIconDungeonLarge_L_Golon^s", "marker_temple_fire.png", (255, 135, 85)),
            ("MapIconDungeonLarge_L_Zola^s", "marker_temple_water.png", (105, 205, 255)),
            ("MapIconDungeonLarge_L_Geldo^s", "marker_temple_thunder.png", (255, 230, 95)),
            ("MapIconDungeonLarge_L_Laumi^s", "marker_temple_spirit.png", (205, 165, 255)),
        ]
        for tex_name, out_name, rgb in mask_exports:
            if tex_name in common_meta:
                raw_img = decode_bntx_texture(common_bntx, common_meta[tex_name])
                tinted = tint_alpha_mask(raw_img, rgb)
                tinted.save(os.path.join(ASSETS_DIR, out_name))
                print(f"  Extracted Common Mask: {tex_name} -> {out_name} ({tinted.size})")

        # 4. Extract Weapon, Bow, Shield, Zonai Device, Key Item, Material, and base Armor icons from UI/Tex/Icon/*.bntx.zs
        dyes = ("_Black", "_Blue", "_Brown", "_Crimson", "_Gray", "_Green", "_LightBlue", "_LightYellow", "_Navy", "_Orange", "_Pink", "_Purple", "_Red", "_White", "_Yellow")
        icon_files = [
            p for p in sorted(files.keys())
            if p.startswith("UI/Tex/Icon/") and not any(p.endswith(d + ".bntx.zs") for d in dyes)
        ]
        # Filter out duplicate upgraded armor icons (only keep the canonical Armor_XXX that appears in base sets or non-star duplicates)
        extracted_icons = 0
        for p in icon_files:
            actor_name = p.split("/")[-1].replace(".bntx.zs", "")
            # Skip fused weapon combinations (Weapon_Sword_001_Item_Enemy_...) so we extract the ~950 base actors fast
            if actor_name.startswith("Weapon_") and actor_name.count("_") > 2:
                continue
            bntx = decomp(read_file(p))
            meta = list(parse_bntx(bntx).values())[0]
            img = decode_bntx_texture(bntx, meta)
            # Resize from 256x256 to 96x96 for crisp display on 1240x1080 and compact package size
            img_small = img.resize((96, 96), Image.Resampling.LANCZOS)
            img_small.save(os.path.join(ASSETS_DIR, "icons", f"{actor_name}.png"), optimize=True)
            extracted_icons += 1
        print(f"Extracted {extracted_icons} real TOTK item icons into {os.path.join(ASSETS_DIR, 'icons')}!")

if __name__ == "__main__":
    main()
