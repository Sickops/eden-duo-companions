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

hash_map = {}
for dtype, entries in gd.items():
    if isinstance(entries, list):
        for idx, e in enumerate(entries):
            if isinstance(e, dict) and 'Hash' in e:
                hash_map[e['Hash']] = (dtype, idx, e)

pouch_substructs = [
    0x11fbdcca, 0x6270aaa3, 0xa78829a7, 0x0e96c599, 0x1cb951d4, 0x8c7389b2, 0x2debc5e8, 0xab96e315, 0xc55dba0b, 0x8d34ddf8
]

for s_hash in pouch_substructs:
    info = hash_map.get(s_hash)
    if not info:
        continue
    dtype, s_idx, st = info
    print(f"\n=== Struct Hash=0x{s_hash:08x} ({dtype}[{s_idx}]) ===")
    for sf in st.get('DefaultValue', []):
        vh = sf['Value']
        tinfo = hash_map.get(vh, ('Unknown', -1, {}))
        defval = tinfo[2].get('DefaultValue') if isinstance(tinfo[2], dict) else ''
        print(f"  field=0x{sf['Hash']:08x} -> value_hash=0x{vh:08x} ({tinfo[0]}[{tinfo[1]}] def={defval})")


