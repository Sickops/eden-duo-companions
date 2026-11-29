import sys, os, struct, zstandard as zstd
sys.path.insert(0, r"d:\Projet IA\Gemini\Mod dual screen zelda totk\eden-duo-companions\tools\totk")
from extract_exefs import aes_ctr_read, OUT_DIR
from inspect_totk_nca import load_keys, parse_fs0, inspect_nca, XCI_PATH, KEYS_PATH, TITLE_KEYS_PATH
from extract_totk_assets import parse_sarc
from byml_msbt import BymlParser
from inspect_gamedata_struct import murmur3_32

with open(os.path.join(OUT_DIR, 'romfs_files.txt'), 'r', encoding='utf-8') as f:
    files = {l.split('\t')[0]: (int(l.split('\t')[1]), int(l.split('\t')[2])) for l in f if l.strip()}
prod_keys = load_keys(KEYS_PATH)
title_keys = load_keys(TITLE_KEYS_PATH)
with open(XCI_PATH, 'rb') as f:
    f.seek(0x100)
    hdr_off = 0 if f.read(4) == b'HEAD' else 0x1000
    f.seek(hdr_off + 0x130)
    hfs_offset, _ = struct.unpack('<QQ', f.read(16))
    parts = parse_fs0(f, hfs_offset + hdr_off)
    sec_files = parse_fs0(f, parts['secure'][0])
    nca_info = inspect_nca(f, *sec_files['9d827368992a2faafa9062aa5458b7ec.nca'], prod_keys, title_keys, '1.0.0')
    _, sec_start, sec_end, fsh = nca_info['sections'][1]
    upper_iv = struct.unpack('<Q', fsh[0x140:0x148])[0]
    max_layers = struct.unpack('<I', fsh[0x14:0x18])[0]
    romfs_base, _, _ = struct.unpack('<QQI', fsh[0x18 + (max_layers - 2) * 24 : 0x18 + (max_layers - 2) * 24 + 20])
    def read_file(path):
        off, sz = files[path]
        return aes_ctr_read(f, nca_info['offset'], sec_start, romfs_base + off, sz, nca_info['ctr_key'], upper_iv)
    zsdic_sarc = parse_sarc(zstd.ZstdDecompressor().decompress(read_file('Pack/ZsDic.pack.zs')))
    zs_decomp = zstd.ZstdDecompressor(dict_data=zstd.ZstdCompressionDict(zsdic_sarc['zs.zsdic']))
    gd_raw = zs_decomp.decompress(read_file('GameData/GameDataList.Product.100.byml.zs'))
    gd = BymlParser(gd_raw).root['Data']

with open(os.path.join(OUT_DIR, "main_1.0.0.bin"), "rb") as bf:
    bdata = bf.read()
rodata = bdata[0x3600000:0x4250000]
import re
words = set()
for m in re.finditer(rb"[A-Za-z0-9_.\-]{3,60}", rodata):
    s = m.group(0).decode("ascii")
    if any(k in s.lower() for k in ["energy", "battery", "zonau", "stamina"]):
        words.add(s)

print(f"Testing {len(words)} energy/battery/stamina words against GameDataList...")
for w in sorted(words):
    h = murmur3_32(w.encode('utf-8'))
    for dtype, entries in gd.items():
        if isinstance(entries, list):
            for idx, e in enumerate(entries):
                if isinstance(e, dict) and e.get("Hash") == h:
                    print(f"  MATCH: '{w}' -> Hash=0x{h:08x} ({dtype}[{idx}] def={e.get('DefaultValue')})")
