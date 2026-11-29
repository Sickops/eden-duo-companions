"""
Checks Struct field hashes in GameDataList, disassembles 0x1a75eb0..0x1a75fc0 and 0x0b0df20..0x0b0e150,
and finds all callers of GameDataMgr getters across main_1.0.0.bin!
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

def murmur3_32(key_bytes, seed=0):
    length = len(key_bytes)
    nblocks = length // 4
    h1 = seed & 0xFFFFFFFF
    c1 = 0xCC9E2D51
    c2 = 0x1B873593
    for block_start in range(0, nblocks * 4, 4):
        k1 = struct.unpack_from("<I", key_bytes, block_start)[0]
        k1 = (k1 * c1) & 0xFFFFFFFF
        k1 = ((k1 << 15) | (k1 >> 17)) & 0xFFFFFFFF
        k1 = (k1 * c2) & 0xFFFFFFFF
        h1 ^= k1
        h1 = ((h1 << 13) | (h1 >> 19)) & 0xFFFFFFFF
        h1 = (h1 * 5 + 0xE6546B64) & 0xFFFFFFFF
    tail_index = nblocks * 4
    k1 = 0
    tail_size = length & 3
    if tail_size >= 3:
        k1 ^= key_bytes[tail_index + 2] << 16
    if tail_size >= 2:
        k1 ^= key_bytes[tail_index + 1] << 8
    if tail_size >= 1:
        k1 ^= key_bytes[tail_index]
        k1 = (k1 * c1) & 0xFFFFFFFF
        k1 = ((k1 << 15) | (k1 >> 17)) & 0xFFFFFFFF
        k1 = (k1 * c2) & 0xFFFFFFFF
        h1 ^= k1
    h1 ^= length
    h1 ^= h1 >> 16
    h1 = (h1 * 0x85EBCA6B) & 0xFFFFFFFF
    h1 ^= h1 >> 13
    h1 = (h1 * 0xC2B2AE35) & 0xFFFFFFFF
    h1 ^= h1 >> 16
    return h1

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
        gd = gd_root["Data"]

        all_hashes = {}
        for dtype, entries in gd.items():
            if isinstance(entries, list):
                for idx, e in enumerate(entries):
                    if isinstance(e, dict) and "Hash" in e:
                        all_hashes[e["Hash"]] = (dtype, idx, e)
                        if dtype == "Struct" and isinstance(e.get("DefaultValue"), list):
                            for sf in e["DefaultValue"]:
                                if isinstance(sf, dict):
                                    all_hashes[sf.get("Hash")] = (f"Struct[{idx}].Field", e["Hash"], sf)
                                    all_hashes[sf.get("Value")] = (f"Struct[{idx}].Target", e["Hash"], sf)

        print("0x25efa387 in all_hashes:", all_hashes.get(0x25efa387))
        # Test MurmurHash3 on common strings!
        for test_s in ["PlayerStatus.Life", "Life", "MaxLife", "CurrentHart", "MaxHart", "Rupee", "Rubee", "Stamina", "Pouch", "Weapon", "Bow", "Shield", "Armor", "Material", "Food", "Name", "ActorName", "SubType"]:
            mh = murmur3_32(test_s.encode("utf-8"))
            ch = zlib.crc32(test_s.encode("utf-8")) & 0xFFFFFFFF
            if mh in all_hashes:
                print(f"  Murmur3 match '{test_s}' -> 0x{mh:08x}: {all_hashes[mh][:2]}")
            if ch in all_hashes:
                print(f"  CRC32 match '{test_s}' -> 0x{ch:08x}: {all_hashes[ch][:2]}")

    with open(os.path.join(OUT_DIR, "main_1.0.0.bin"), "rb") as bf:
        d100 = bf.read()

    dump_range(d100, 0x1a75ee0, 55, "1.0.0 before 0x1a75fa0 (where X20 comes from)")
    dump_range(d100, 0x0b0df20, 75, "1.0.0 sub_b0de74 part 2 & sub_b0dfe0")
    dump_range(d100, 0x0937298, 45, "1.0.0 sub_937298 (called at 0x1a75fb4)")

if __name__ == "__main__":
    main()
