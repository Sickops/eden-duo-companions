"""
Dumps the complete Pouch, Equipment, Armor, Shrine, Lightroot, Tower, and PlayerStatus
hashes from GameDataList, and disassembles the exact ChangeableDataStore getter functions
for Bool, Int, Float, Vector3, String64, IntArray, String64Array!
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

        known_field_names = [
            "Content", "Name", "Life", "StockNum", "ValidNum", "Combined", "AttachmentName",
            "Modifier", "ModifierValue", "EffectType", "EffectValue", "Price", "LifeRecover",
            "Head", "Upper", "Bottom", "Weapon", "Bow", "Arrow", "Shield", "Armor",
            "Material", "Food", "KeyItem", "SpecialParts", "SpecialPower", "Equip", "IsEquip",
            "EquipIndex", "Index", "SubWeapon", "Tool", "SubTool", "CurrentPos", "Rotate",
            "Pos", "Dir", "Angle", "Yaw",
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

        print("=== POUCH (Struct[984] 0x123f62a0) ===")
        print_struct_recursive(0x123f62a0)

        print("\n=== EQUIPPED ARMOR (Struct[987] 0x8c7389b2) ===")
        print_struct_recursive(0x8c7389b2)

        print("\n=== EQUIPPED WEAPONS (Struct[1023] 0x712b8abe) ===")
        print_struct_recursive(0x712b8abe)

        # Also check where Struct[987] (0x8c7389b2) and Struct[1023] (0x712b8abe) are referenced!
        for idx, st in enumerate(gd["Struct"]):
            for sf in st.get("DefaultValue", []):
                if sf["Value"] in (0x8c7389b2, 0x712b8abe):
                    print(f"Parent of 0x{sf['Value']:08x}: Struct[{idx}] (hash=0x{st['Hash']:08x}) field=0x{sf['Hash']:08x}")
                    print_struct_recursive(st["Hash"])

    with open(os.path.join(OUT_DIR, "main_1.0.0.bin"), "rb") as bf:
        d100 = bf.read()

    # Let's check the contiguous getter functions in 0x081f600 .. 0x0822000!
    # Notice in steps/784/output.txt:
    #   PC=0x081f704: [X0, #0xc20], [X0, #0xc2c], [X0, #0xc10], [X0, #0xc18]
    #   PC=0x0820048: [X0, #0x7a0], [X0, #0x7ac], [X0, #0x7b0], [X0, #0x7b8]
    #   PC=0x08201d0: [X0, #0x800], [X0, #0x80c], [X0, #0x7f0], [X0, #0x7f8]
    #   PC=0x0820cbc: [X0, #0x260], [X0, #0x26c], [X0, #0x270], [X0, #0x278]
    #   PC=0x0820ed8: [X0, #0x1a0], [X0, #0x1ac], [X0, #0x1b0], [X0, #0x1b8]
    #   PC=0x0821530: [X0, #0x920], [X0, #0x92c], [X0, #0x930], [X0, #0x938]
    # And also check 0x06eacf0 .. 0x06fb000:
    #   PC=0x06eacf0: [X0, #0x80], [X0, #0x8c], [X0, #0x70], [X0, #0x78]
    #   PC=0x06f1050: [X0, #0x20], [X0, #0x2c]
    dump_range(d100, 0x06eacd0, 50, "Getter [X0, #0x70/#0x80] (0x06eacd0)")
    dump_range(d100, 0x0820ca0, 45, "Getter [X0, #0x260/#0x270] (0x0820ca0)")
    dump_range(d100, 0x0820ec0, 45, "Getter [X0, #0x1a0/#0x1b0] (0x0820ec0)")
    dump_range(d100, 0x0f2e488, 45, "Getter [X0, #0x250/#0x260] (0x0f2e488)")
    dump_range(d100, 0x0e704b0, 45, "Getter [X0, #0x790/#0x7a0] (0x0e704b0)")
    dump_range(d100, 0x10f12f0, 45, "Getter [X0, #0x910/#0x920] (0x10f12f0)")

if __name__ == "__main__":
    main()
