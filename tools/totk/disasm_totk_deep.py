"""
Deep disassembly of TOTK GameDataMgr getter, PouchMgr inventory reader, and Player position/status reader.
"""
import os
import sys
import struct
import zlib

sys.path.insert(0, r"d:\Projet IA\Gemini\Mod dual screen zelda totk\eden-duo-companions\tools\totk")
from extract_exefs import OUT_DIR
from disasm_totk_structs import dump_range, disasm_arm64

def crc32(s):
    return zlib.crc32(s.encode("utf-8")) & 0xFFFFFFFF

def decode_movz_movk_hashes(data, text_end):
    """Find functions that compare or pass specific CRC32 hashes of known GameData flags."""
    known_flags = [
        "PlayerStatus.Life",
        "PlayerStatus.MaxLife",
        "PlayerStatus.ExtraLife",
        "PlayerStatus.Stamina",
        "PlayerStatus.MaxStamina",
        "PlayerStatus.Energy",
        "PlayerStatus.MaxEnergy",
        "CurrentRupee",
        "Rupee",
        "Rubee",
        "Counter.Rupee",
        "Pouch.Weapon.Content.Name",
        "Pouch.Bow.Content.Name",
        "Pouch.Shield.Content.Name",
        "Pouch.Armor.Content.Name",
        "Pouch.Material.Content.Name",
        "Pouch.Food.Content.Name",
        "Pouch.SpecialParts.Content.Name",
        "Pouch.KeyItem.Content.Name",
        "Player.Pos",
        "PlayerPos",
        "LastSavePlayerPos",
        "Obj_UltraHand",
        "Obj_ReverseRecorder",
        "Obj_Camera",
        "Obj_Tooreroof",
    ]
    print("=== Testing CRC32 Hashes ===")
    for s in known_flags:
        print(f"  crc32('{s}') = 0x{crc32(s):08x} ({crc32(s)})")

def find_crc32_in_gamedatalist():
    """Load GameDataList.Product.100.byml.zs and match candidate flag names against actual Hashes in Data."""
    from inspect_totk_nca import load_keys, parse_fs0, inspect_nca, XCI_PATH, KEYS_PATH, TITLE_KEYS_PATH
    from extract_exefs import aes_ctr_read
    from extract_totk_assets import parse_sarc
    from byml_msbt import BymlParser
    import zstandard as zstd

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

        hash_to_type = {}
        for dtype, entries in gd.items():
            if isinstance(entries, list):
                for e in entries:
                    if isinstance(e, dict) and "Hash" in e:
                        hash_to_type[e["Hash"]] = (dtype, e)

        print(f"Total hashes in GameDataList: {len(hash_to_type)}")
        # Scan all strings in main_1.0.0.bin .rodata and check if their CRC32 is in hash_to_type!
        with open(os.path.join(OUT_DIR, "main_1.0.0.bin"), "rb") as bf:
            bdata = bf.read()
        rodata = bdata[0x3600000:0x4200000]
        matched = []
        for raw_s in rodata.split(b"\x00"):
            if 3 <= len(raw_s) <= 80:
                try:
                    s = raw_s.decode("ascii")
                except UnicodeDecodeError:
                    continue
                h = zlib.crc32(raw_s) & 0xFFFFFFFF
                if h in hash_to_type:
                    dtype, entry = hash_to_type[h]
                    matched.append((s, h, dtype, entry))
        print(f"Found {len(matched)} string matches in main_1.0.0 .rodata -> GameDataList!")
        for s, h, dtype, entry in sorted(matched, key=lambda x: x[0]):
            if any(k in s for k in ["Life", "HitPoint", "Heart", "Stamina", "Energy", "Rupee", "Rubee", "Pouch", "Equip", "Weapon", "Bow", "Shield", "Armor", "Player", "Pos", "Rotate", "Korok", "Dungeon", "CheckPoint", "Tower", "Battery"]):
                print(f"  MATCH: '{s}' -> 0x{h:08x} [{dtype}] default={entry.get('DefaultValue')}")

def main():
    decode_movz_movk_hashes(None, 0)
    find_crc32_in_gamedatalist()
    with open(os.path.join(OUT_DIR, "main_1.0.0.bin"), "rb") as f:
        d100 = f.read()
    dump_range(d100, 0x0c9f440, 65, "1.0.0 UI/Tex/Icon continuation (0x0c9f440)")
    dump_range(d100, 0x1a75fa0, 80, "1.0.0 UI/Tex/Icon & Pouch (0x1a75fa0)")
    dump_range(d100, 0x1123b70, 50, "1.0.0 GameDataMgr helper (0x1123b70)")

if __name__ == "__main__":
    main()
