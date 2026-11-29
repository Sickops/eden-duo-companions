"""
Inspects GameDataMgr (0x4557b40 in 1.0.0, 0x4630aa0 in 1.1.0, 0x461f1c8 in 1.2.0),
disassembles 0x0b0de74 (GameDataMgr getter), and matches GameDataList CRC32 hashes!
"""
import os
import sys
import struct
import zlib
import zstandard as zstd

sys.path.insert(0, r"d:\Projet IA\Gemini\Mod dual screen zelda totk\eden-duo-companions\tools\totk")
from extract_exefs import aes_ctr_read, OUT_DIR
from inspect_totk_nca import load_keys, parse_fs0, inspect_nca, XCI_PATH, KEYS_PATH, TITLE_KEYS_PATH
from extract_totk_assets import parse_sarc
from byml_msbt import BymlParser
from disasm_totk_structs import dump_range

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

        gd_raw = zs_decomp.decompress(read_file("GameData/GameDataList.Product.100.byml.zs"))
        gd_root = BymlParser(gd_raw).root
        print("MetaData:", gd_root.get("MetaData"))
        gd = gd_root["Data"]

        hash_to_info = {}
        for dtype, entries in gd.items():
            if isinstance(entries, list):
                for idx, e in enumerate(entries):
                    if isinstance(e, dict) and "Hash" in e:
                        hash_to_info[e["Hash"]] = (dtype, idx, e)

        print("0x25efa387 in GameDataList:", hash_to_info.get(0x25efa387))

        # Check all Int, Float, Vector3, String64Array entries with interesting DefaultValues!
        print("\n=== Float entries in GameDataList ===")
        for idx, e in enumerate(gd.get("Float", [])):
            print(f"  Float[{idx}]: hash=0x{e['Hash']:08x} default={e.get('DefaultValue')} reset={e.get('ResetTypeValue')}")

        print("\n=== Vector3 entries in GameDataList ===")
        for idx, e in enumerate(gd.get("Vector3", [])):
            print(f"  Vector3[{idx}]: hash=0x{e['Hash']:08x} default={e.get('DefaultValue')} reset={e.get('ResetTypeValue')}")

        print("\n=== Int entries with default > 0 in GameDataList ===")
        for idx, e in enumerate(gd.get("Int", [])):
            dv = e.get("DefaultValue", 0)
            if dv in (3, 4, 12, 16, 100, 1000, 300):
                print(f"  Int[{idx}]: hash=0x{e['Hash']:08x} default={dv} reset={e.get('ResetTypeValue')}")

    with open(os.path.join(OUT_DIR, "main_1.0.0.bin"), "rb") as bf:
        d100 = bf.read()

    # Disassemble 0x0b0de74 (called right after loading 0x4557b40 and W3=0x25efa387!)
    dump_range(d100, 0x0b0de74, 55, "1.0.0 sub_b0de74 (GameDataMgr String64Array getter)")
    # Disassemble 0x1a79b20 .. 0x1a79f00 (other UI/Tex/Icon & Pouch references)
    dump_range(d100, 0x1a79b20, 75, "1.0.0 Pouch UI/Tex/Icon (0x1a79b20)")
    dump_range(d100, 0x1a67a20, 65, "1.0.0 Pouch UI/Tex/Icon (0x1a67a20)")

if __name__ == "__main__":
    main()
