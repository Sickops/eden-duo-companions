"""
Checks:
1. String64Array element indexing in sub_fdf2d0 (0x0fdf2d0) and Slot 15 (String64 scalar)
2. Shield.Content.Life hash from GameDataList
3. Quest (Challenge) and Shrine/Tower/Lightroot state hashes in GameDataList
4. Live Player / Camera world position and rotation in 1.0.0, 1.1.0, 1.2.0
"""
import os
import sys
import struct
import zstandard as zstd

sys.path.insert(0, r"d:\Projet IA\Gemini\Mod dual screen zelda totk\eden-duo-companions\tools\totk")
from extract_exefs import aes_ctr_read, OUT_DIR
from inspect_totk_nca import load_keys, parse_fs0, inspect_nca, XCI_PATH, KEYS_PATH, TITLE_KEYS_PATH
from extract_totk_assets import parse_sarc
from byml_msbt import BymlParser
from inspect_gamedata_struct import murmur3_32
from disasm_totk_structs import dump_range

def main():
    with open(os.path.join(OUT_DIR, "main_1.0.0.bin"), "rb") as bf:
        d100 = bf.read()

    # 1. Disassemble 0x0fdf2d0 (String64Array element getter) and 0x0b0dfa0..0x0b0dfe0
    dump_range(d100, 0x0fdf2d0, 60, "1.0.0 sub_fdf2d0 (String64Array element getter)")

    # Also check Slot 15 (0x5a0: 0x5b0/0x5b8/0x5c0/0x5cc) or Slot 14 (0x540: 0x550/0x558/0x560/0x56c) for scalar String64!
    dump_range(d100, 0x15ccc20, 45, "1.0.0 Slot 14 (0x558/0x560/0x588/0x594)")
    dump_range(d100, 0x1064aa8, 45, "1.0.0 Slot 15/16 (0x5d0/0x5d8/0x600/0x60c)")

    # Check 0x1f572d0..0x1f57380 (what 0x1f571b0 does with Player position & rotation!)
    dump_range(d100, 0x1f572d0, 55, "1.0.0 Live Player pos/rot math (0x1f572d0)")

    # 2. Check Shield.Content.Life hash and Challenge / Location hashes in GameDataList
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
        gd = BymlParser(gd_raw).root["Data"]
        hash_map = {}
        for dtype, entries in gd.items():
            if isinstance(entries, list):
                for idx, e in enumerate(entries):
                    if isinstance(e, dict) and "Hash" in e:
                        hash_map[e["Hash"]] = (dtype, idx, e)

        # Shield Content (Struct[1002])
        st_shield = gd["Struct"][1002]
        print("\n=== Shield.Content (Struct[1002]) ===")
        for sf in st_shield.get("DefaultValue", []):
            fh = sf["Hash"]
            vh = sf["Value"]
            print(f"  field=0x{fh:08x} -> target=0x{vh:08x} ({hash_map.get(vh, ('?', -1))[0]}[{hash_map.get(vh, ('?', -1))[1]}])")

        # Also check all Vector3 and Float fields in PlayerStatus (Struct[972])!
        st_ps = gd["Struct"][972]
        print("\n=== PlayerStatus Vector3 & Float Fields (Struct[972]) ===")
        cand_ps_names = [
            "CurrentPos", "Pos", "LastPos", "GroundPos", "SavePos", "RespawnPos", "WarpPos",
            "Rotate", "CurrentRotate", "Dir", "Angle", "Yaw", "Forward", "Velocity", "Speed",
            "Life", "MaxLife", "ExtraLife", "BreakLife", "Stamina", "MaxStamina", "ExtraStamina",
            "Energy", "MaxEnergy", "ExtraEnergy", "CurrentRupee", "Rupee",
        ]
        ps_hash_names = {murmur3_32(s.encode("utf-8")): s for s in cand_ps_names}
        for sf in st_ps.get("DefaultValue", []):
            fh = sf["Hash"]
            vh = sf["Value"]
            dtype, idx, e = hash_map.get(vh, ("?", -1, {}))
            if dtype in ("Vector3", "Float", "Int"):
                print(f"  .{ps_hash_names.get(fh, f'0x{fh:08x}')} -> {dtype}[{idx}] target=0x{vh:08x} default={e.get('DefaultValue')}")

if __name__ == "__main__":
    main()
