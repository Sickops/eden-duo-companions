import os, struct, zstandard as zstd, sys
sys_path = r'eden-duo-companions/tools/totk'
sys.path.insert(0, sys_path)
from inspect_totk_nca import load_keys, parse_fs0, inspect_nca, XCI_PATH, KEYS_PATH, TITLE_KEYS_PATH
from extract_exefs import aes_ctr_read, OUT_DIR
from inspect_pouch_code import parse_sarc
from byml_msbt import BymlParser
from test_equip_hashes import murmur3_32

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
    gd = parser.root['Data']

    hash_map = {}
    for dtype, entries in gd.items():
        if isinstance(entries, list):
            for idx, e in enumerate(entries):
                if isinstance(e, dict) and "Hash" in e:
                    hash_map[e["Hash"]] = (dtype, idx, e)

    known_field_names = [
        "Content", "Name", "Life", "StockNum", "ValidNum", "Combined", "AttachmentName",
        "Modifier", "ModifierValue", "EffectType", "EffectValue", "Price", "LifeRecover",
        "Head", "Upper", "Bottom", "Weapon", "Bow", "Arrow", "Shield", "Armor",
        "Material", "Food", "KeyItem", "SpecialParts", "SpecialPower", "Equip", "IsEquip",
        "EquipIndex", "Index", "SubWeapon", "Tool", "SubTool", "CurrentPos", "Rotate",
        "Pos", "Dir", "Angle", "Yaw", "Attachment", "Fuse", "FuseName"
    ]
    field_name_by_hash = {murmur3_32(s.encode("utf-8")): s for s in known_field_names}

    def print_struct_recursive(h, indent=0):
        if h not in hash_map:
            print("  " * indent + f"0x{h:08x}: NOT FOUND")
            return
        dtype, idx, e = hash_map[h]
        if dtype != "Struct":
            dv = e.get("DefaultValue")
            if isinstance(dv, list) and len(dv) > 5:
                dv = f"list(len={len(dv)}, sample={dv[0]})"
            print("  " * indent + f"-> {dtype}[{idx}] (hash=0x{h:08x}, default={dv})")
            return
        print("  " * indent + f"Struct[{idx}] (hash=0x{h:08x}):")
        for sf in e.get("DefaultValue", []):
            fh = sf["Hash"]
            vh = sf["Value"]
            fname = field_name_by_hash.get(fh, f"0x{fh:08x}")
            print("  " * (indent + 1) + f".{fname} (0x{fh:08x}):")
            print_struct_recursive(vh, indent + 2)

    # Search for Pouch struct
    for idx, st in enumerate(gd["Struct"]):
        for sf in st.get("DefaultValue", []):
            fname = field_name_by_hash.get(sf["Hash"], "")
            if fname in ("Weapon", "Bow", "Shield") and any(field_name_by_hash.get(s["Hash"], "") == "EquipIndex" for s in gd.get("Struct", [])[idx].get("DefaultValue", [])):
                print(f"\n=== POUCH STRUCT [{idx}] (hash=0x{st['Hash']:08x}) ===")
                print_struct_recursive(st["Hash"])
                break
