import os, struct, zstandard as zstd, sys
sys_path = r'eden-duo-companions/tools/totk'
sys.path.insert(0, sys_path)
from inspect_totk_nca import load_keys, parse_fs0, inspect_nca, XCI_PATH, KEYS_PATH, TITLE_KEYS_PATH
from extract_exefs import aes_ctr_read, OUT_DIR
from inspect_pouch_code import parse_sarc
from byml_msbt import BymlParser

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
    dicts = {k: zstd.ZstdCompressionDict(v) for k, v in zsdic_sarc.items()}
    zs_decomp = zstd.ZstdDecompressor(dict_data=dicts['zs.zsdic'])

    gd_raw = read_file('GameData/GameDataList.Product.100.byml.zs')
    gd_data = zs_decomp.decompress(gd_raw)
    parser = BymlParser(gd_data)
    data = parser.root['Data']

    print("=== String64 entries ===")
    for i, e in enumerate(data['String64']):
        print(f"[{i:2d}] Hash=0x{e['Hash']:08x} Default='{e.get('DefaultValue', '')}'")

    print("\n=== String32 entries ===")
    for i, e in enumerate(data.get('String32', [])):
        print(f"[{i:2d}] Hash=0x{e['Hash']:08x} Default='{e.get('DefaultValue', '')}'")
