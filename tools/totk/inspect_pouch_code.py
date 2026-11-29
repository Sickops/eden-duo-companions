import os
import sys
import struct
import zstandard as zstd

sys.path.insert(0, r"d:\Projet IA\Gemini\Mod dual screen zelda totk\eden-duo-companions\tools\totk")
from extract_exefs import aes_ctr_read, OUT_DIR
from inspect_totk_nca import load_keys, parse_fs0, inspect_nca, XCI_PATH, KEYS_PATH, TITLE_KEYS_PATH

def parse_sarc(data):
    if data[:4] != b"SARC": return {}
    hdr_len, bom = struct.unpack_from("<HH", data, 4)
    data_off = struct.unpack_from("<I", data, 12)[0]
    sfat_off = 0x14
    node_count = struct.unpack_from("<H", data, sfat_off + 6)[0]
    sfnt_off = sfat_off + 0xC + node_count * 0x10
    str_base = sfnt_off + 8
    res = {}
    for i in range(node_count):
        off = sfat_off + 0xC + i * 0x10
        name_off, beg, end = struct.unpack_from("<III", data, off + 4)
        name_off = (name_off & 0xFFFFFF) * 4
        s_end = data.find(b"\x00", str_base + name_off)
        name = data[str_base + name_off:s_end].decode("ascii")
        res[name] = data[data_off + beg:data_off + end]
    return res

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

    # Read AI/PouchPlayer.changeequipment.module.ainb
    ainb_raw = read_file("AI/PouchPlayer.changeequipment.module.ainb")
    print(f"Read PouchPlayer.changeequipment.module.ainb ({len(ainb_raw)} bytes)")
    
    import re
    strings = [m.group(0).decode('latin1') for m in re.finditer(rb'[A-Za-z0-9_.:/]{3,64}', ainb_raw)]
    print("Strings in PouchPlayer.changeequipment:")
    for s in strings:
        if any(k in s.lower() for k in ['equip', 'pouch', 'weapon', 'armor', 'bow', 'shield', 'item', 'fuse', 'change']):
            print("  ", s)

    # Read Event/EventFlow/ChangePouch.bfevfl.zs
    ev_raw = zs_decomp.decompress(read_file("Event/EventFlow/ChangePouch.bfevfl.zs"))
    print(f"\nRead ChangePouch.bfevfl ({len(ev_raw)} bytes)")
    strings_ev = [m.group(0).decode('latin1') for m in re.finditer(rb'[A-Za-z0-9_.:/]{3,64}', ev_raw)]
    for s in strings_ev:
        if any(k in s.lower() for k in ['equip', 'pouch', 'weapon', 'armor', 'bow', 'shield', 'item', 'fuse', 'change']):
            print("  [Event]", s)
