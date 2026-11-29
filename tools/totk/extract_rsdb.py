import os
import sys
import struct
import zstandard as zstd

sys.path.insert(0, r"eden-duo-companions/tools/totk")
from extract_exefs import aes_ctr_read, OUT_DIR
from inspect_totk_nca import load_keys, parse_fs0, inspect_nca, XCI_PATH, KEYS_PATH, TITLE_KEYS_PATH
from byml_msbt import BymlParser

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
        return aes_ctr_read(f, sec_files["9d827368992a2faafa9062aa5458b7ec.nca"][0], sec_start, romfs_base + off, sz, nca_info["ctr_key"], upper_iv)

    zsdic_sarc = parse_sarc(zstd.ZstdDecompressor().decompress(read_file("Pack/ZsDic.pack.zs")))
    dicts = {k: zstd.ZstdCompressionDict(v) for k, v in zsdic_sarc.items()}
    zs_decomp = zstd.ZstdDecompressor(dict_data=dicts["zs.zsdic"])

    def decompress_zs(data):
        try:
            return zs_decomp.decompress(data)
        except Exception:
            return zstd.ZstdDecompressor().decompress(data)

    pouch_raw = decompress_zs(read_file("RSDB/PouchActorInfo.Product.100.rstbl.byml.zs"))
    attach_raw = decompress_zs(read_file("RSDB/AttachmentActorInfo.Product.100.rstbl.byml.zs"))

    with open(os.path.join(OUT_DIR, "PouchActorInfo.byml"), "wb") as pf:
        pf.write(pouch_raw)
    with open(os.path.join(OUT_DIR, "AttachmentActorInfo.byml"), "wb") as af:
        af.write(attach_raw)

    print(f"Saved PouchActorInfo.byml ({len(pouch_raw)} bytes) and AttachmentActorInfo.byml ({len(attach_raw)} bytes)")

    pouch_byml = BymlParser(pouch_raw).root
    attach_byml = BymlParser(attach_raw).root

    print("PouchActorInfo entries:", len(pouch_byml))
    if pouch_byml:
        print("Sample Pouch entry:", pouch_byml[0])
    print("AttachmentActorInfo entries:", len(attach_byml))
    if attach_byml:
        print("Sample Attachment entry:", attach_byml[0])
