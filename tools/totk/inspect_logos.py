import sys, os, struct
sys.path.insert(0, r"d:\Projet IA\Gemini\Mod dual screen zelda totk\eden-duo-companions\tools\totk")
from inspect_totk_nca import load_keys, parse_fs0, inspect_nca, XCI_PATH, KEYS_PATH, TITLE_KEYS_PATH
from extract_exefs import aes_ctr_read
import zstandard as zstd
from bntx_decoder import parse_bntx
from extract_totk_assets import parse_sarc

with open(r"d:\Projet IA\Gemini\Mod dual screen zelda totk\totk_extracted\romfs_files.txt", "r", encoding="utf-8") as f:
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
    off, sz = files["UI/LayoutArchive/Common.Product.100.Nin_NX_NVN.blarc.zs"]
    raw = aes_ctr_read(f, nca_info["offset"], sec_start, romfs_base + off, sz, nca_info["ctr_key"], upper_iv)
    zsdic_raw = aes_ctr_read(f, nca_info["offset"], sec_start, romfs_base + files["Pack/ZsDic.pack.zs"][0], files["Pack/ZsDic.pack.zs"][1], nca_info["ctr_key"], upper_iv)
    zsdic_sarc = parse_sarc(zstd.ZstdDecompressor().decompress(zsdic_raw))
    zs_decomp = zstd.ZstdDecompressor(dict_data=zstd.ZstdCompressionDict(zsdic_sarc["zs.zsdic"]))
    sarc_data = zs_decomp.decompress(raw)
    sarc = parse_sarc(sarc_data)
    bntx = sarc["timg/__Combined.bntx"]
    meta = parse_bntx(bntx)
    from bntx_decoder import decode_bntx_texture
    img = decode_bntx_texture(bntx, meta["Logo_EN_L_Full_00^w"])
    img.save(r"d:\Projet IA\Gemini\Mod dual screen zelda totk\eden-duo-companions\tools\totk\out_logo_full.png")
    print("Saved out_logo_full.png:", img.size)
