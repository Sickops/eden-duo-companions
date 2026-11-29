"""
1. Finds all GameDataMgr ChangeableDataStore hash-table getters in main_1.0.0.bin
   (giving us the exact struct offsets in *(*(main_base + 0x4557b20)) for Bool, Int, UInt, Float, Enum, Vector3, String64Array, IntArray, etc.!)
2. Extracts all string tokens from main_1.0.0.bin and RomFS to reverse-lookup MurmurHash3 hashes in GameDataList.Product.100.byml.zs!
"""
import os
import sys
import re
import struct
import zstandard as zstd

sys.path.insert(0, r"d:\Projet IA\Gemini\Mod dual screen zelda totk\eden-duo-companions\tools\totk")
from extract_exefs import aes_ctr_read, OUT_DIR
from inspect_totk_nca import load_keys, parse_fs0, inspect_nca, XCI_PATH, KEYS_PATH, TITLE_KEYS_PATH
from extract_totk_assets import parse_sarc
from byml_msbt import BymlParser
from inspect_gamedata_struct import murmur3_32
from disasm_totk_structs import dump_range

def find_all_hashtable_getters(data):
    """
    In TOTK's ChangeableDataStore, every hash lookup does:
      LDR X_arr, [X_base, #off_buckets]
      ...
      LDR W_cap, [X_base, #(off_buckets + 12)]
      ...
      UDIV W_q, W_hash, W_cap
      MSUB W_rem, W_q, W_cap, W_hash
    Let's scan .text for UDIV + MSUB and inspect the surrounding LDR offsets!
    """
    text_end = 0x3600000
    u32s = struct.unpack_from(f"<{text_end // 4}I", data, 0)
    getters = []
    for i in range(len(u32s) - 2):
        insn1 = u32s[i]
        insn2 = u32s[i + 1]
        # UDIV Wd, Wn, Wm: (insn & 0xFFE0FC00) == 0x1AC00800
        if (insn1 & 0xFFE0FC00) == 0x1AC00800:
            # Check if MSUB follows within 3 instructions
            for j in range(1, 4):
                if (u32s[i + j] & 0xFFE08000) == 0x1B008000:
                    pc = i * 4
                    # Look back 8 instructions for LDR X, [X0, #imm] and LDR W, [X0, #imm]
                    ldrs = []
                    for k in range(max(0, i - 10), min(len(u32s), i + 45)):
                        ik = u32s[k]
                        if (ik & 0xFFC003E0) == 0xF9400000:  # LDR Xd, [X0, #imm]
                            imm = ((ik >> 10) & 0xFFF) * 8
                            ldrs.append((k * 4, f"LDR X{ik&0x1f}, [X0, #0x{imm:x}]"))
                        elif (ik & 0xFFC003E0) == 0xB9400000:  # LDR Wd, [X0, #imm]
                            imm = ((ik >> 10) & 0xFFF) * 4
                            ldrs.append((k * 4, f"LDR W{ik&0x1f}, [X0, #0x{imm:x}]"))
                    if any("#0x" in s and int(s.split("#0x")[1].rstrip("]"), 16) >= 0x80 for _, s in ldrs):
                        getters.append((pc, ldrs))
                    break
    print(f"=== Found {len(getters)} Hash-Table Lookups on X0 ===")
    seen_offsets = set()
    for pc, ldrs in getters:
        offs = tuple(s.split("#")[1] for _, s in ldrs)
        if offs not in seen_offsets:
            seen_offsets.add(offs)
            print(f"  PC=0x{pc:07x}: {', '.join(s for _, s in ldrs[:6])}")
    return getters

def crack_gamedatalist_hashes():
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

        hash_map = {}
        struct_by_hash = {}
        for dtype, entries in gd.items():
            if isinstance(entries, list):
                for idx, e in enumerate(entries):
                    if isinstance(e, dict) and "Hash" in e:
                        h = e["Hash"]
                        hash_map[h] = (dtype, idx, e)
                        if dtype == "Struct":
                            struct_by_hash[h] = (idx, e)
                            if isinstance(e.get("DefaultValue"), list):
                                for sf in e["DefaultValue"]:
                                    if isinstance(sf, dict):
                                        hash_map.setdefault(sf.get("Hash"), (f"FieldOf({h:08x})", idx, sf))
                                        if sf.get("Value") in hash_map:
                                            pass

        # Print Struct[972] (PlayerStatus) and Struct[984] (Pouch) and Struct[1747]!
        for s_idx in [972, 984, 1022, 1023, 1747]:
            if s_idx < len(gd["Struct"]):
                st = gd["Struct"][s_idx]
                print(f"\n=== Struct[{s_idx}] Hash=0x{st['Hash']:08x} ===")
                for sf in st.get("DefaultValue", []):
                    fh = sf["Hash"]
                    vh = sf["Value"]
                    target_info = hash_map.get(vh, ("Unknown", -1, {}))
                    print(f"  field_hash=0x{fh:08x} -> target_hash=0x{vh:08x} ({target_info[0]}[{target_info[1]}] default={target_info[2].get('DefaultValue') if isinstance(target_info[2], dict) else ''})")

        # Harvest candidate strings from main_1.0.0.bin .rodata and test MurmurHash3 + combinations!
        with open(os.path.join(OUT_DIR, "main_1.0.0.bin"), "rb") as bf:
            bdata = bf.read()
        rodata = bdata[0x3600000:0x4250000]
        words = set()
        for m in re.finditer(rb"[A-Za-z0-9_.\-]{2,80}", rodata):
            s = m.group(0).decode("ascii")
            words.add(s)
            for part in s.replace(".", "_").split("_"):
                if len(part) >= 2:
                    words.add(part)

        print(f"\nTesting {len(words)} strings from .rodata against GameDataList Murmur3 hashes...")
        cracked = {}
        for w in words:
            h = murmur3_32(w.encode("utf-8"))
            if h in hash_map:
                cracked[h] = w

        # Also test prefixes like PlayerStatus., Pouch., Pouch.Weapon., Pouch.Bow., Pouch.Shield., Pouch.Armor., Pouch.Material., Pouch.Food., etc.
        prefixes = [
            "PlayerStatus", "Pouch", "Pouch.Weapon", "Pouch.Bow", "Pouch.Shield", "Pouch.Armor",
            "Pouch.Material", "Pouch.Food", "Pouch.SpecialParts", "Pouch.KeyItem",
            "GameData", "WorldMgr", "Player", "Map", "Camera", "Challenge", "Korok",
        ]
        # Collect CamelCase words from .rodata
        camel_words = set()
        for w in words:
            if w[0].isupper() and len(w) <= 32:
                camel_words.add(w)
        print(f"Collected {len(camel_words)} CamelCase words")
        for w in camel_words:
            for pfx in prefixes:
                cand = f"{pfx}.{w}"
                h = murmur3_32(cand.encode("utf-8"))
                if h in hash_map:
                    cracked[h] = cand

        print(f"\nCracked {len(cracked)} hashes in GameDataList!")
        for h, name in sorted(cracked.items(), key=lambda x: x[1]):
            dtype, idx, entry = hash_map[h]
            if not dtype.startswith("Bool") or any(k in name for k in ["PlayerStatus", "Pouch", "Life", "Stamina", "Energy", "Rupee", "Rubee", "Equip", "Pos", "Rotate"]):
                dv = entry.get("DefaultValue") if isinstance(entry, dict) else ""
                if isinstance(dv, list) and len(dv) > 4:
                    dv = f"list(len={len(dv)})"
                print(f"  0x{h:08x} = '{name}' -> {dtype}[{idx}] default={dv}")

def main():
    with open(os.path.join(OUT_DIR, "main_1.0.0.bin"), "rb") as bf:
        d100 = bf.read()
    find_all_hashtable_getters(d100)
    crack_gamedatalist_hashes()

if __name__ == "__main__":
    main()
