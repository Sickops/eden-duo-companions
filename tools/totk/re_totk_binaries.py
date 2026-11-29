"""
Deep reverse engineering of TOTK main_1.0.0.bin, main_1.1.0.bin, main_1.2.0.bin
and GameData/GameDataList.Product.100.byml.zs.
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

def inspect_gamedata_list():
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
        gd = BymlParser(gd_raw).root
        for p in sorted(files.keys()):
            if p.startswith("UI/Map/MainField/G_02-"):
                print("Map col 02 file:", p)
        print("GameDataList keys:", list(gd.keys()) if isinstance(gd, dict) else type(gd))
        if isinstance(gd, dict) and "Data" in gd:
            for dtype, entries in gd["Data"].items():
                print(f"  Data[{dtype}]: len={len(entries) if isinstance(entries, (list, dict)) else type(entries)}")
                if isinstance(entries, list) and entries:
                    print(f"    sample entry: {entries[0]}")

def find_string_xrefs(data, target_bytes, exact=False):
    str_addrs = []
    pos = 0
    while True:
        idx = data.find(target_bytes, pos)
        if idx == -1:
            break
        if not exact or (idx == 0 or data[idx - 1] == 0):
            str_addrs.append(idx)
        pos = idx + 1
    return str_addrs

def scan_all_adrp_add_to_targets(data, text_end, target_set):
    target_pages = {t & ~0xFFF for t in target_set}
    u32s = struct.unpack_from(f"<{text_end // 4}I", data, 0)
    hits = []
    for i in range(len(u32s) - 1):
        insn = u32s[i]
        if (insn & 0x9F000000) == 0x90000000:
            pc = i * 4
            immlo = (insn >> 29) & 0x3
            immhi = (insn >> 5) & 0x7FFFF
            imm = (immhi << 2) | immlo
            if imm & (1 << 20):
                imm -= (1 << 21)
            page = (pc & ~0xFFF) + (imm << 12)
            if page in target_pages:
                rd = insn & 0x1F
                for j in range(1, min(6, len(u32s) - i)):
                    insn2 = u32s[i + j]
                    if (insn2 & 0xFFC00000) == 0x91000000:
                        rn = (insn2 >> 5) & 0x1F
                        if rn == rd:
                            imm12 = (insn2 >> 10) & 0xFFF
                            addr = page + imm12
                            if addr in target_set:
                                hits.append((addr, pc))
    return hits

def dump_context_globals(data, pc, window=45):
    start = max(0, pc - window * 4)
    end = min(len(data), pc + window * 4)
    count = (end - start) // 4
    insns = struct.unpack_from(f"<{count}I", data, start)
    reg_pages = {}
    globals_found = []
    for i, insn in enumerate(insns):
        cur_pc = start + i * 4
        if (insn & 0x9F000000) == 0x90000000:
            rd = insn & 0x1F
            immlo = (insn >> 29) & 0x3
            immhi = (insn >> 5) & 0x7FFFF
            imm = (immhi << 2) | immlo
            if imm & (1 << 20):
                imm -= (1 << 21)
            reg_pages[rd] = (cur_pc & ~0xFFF) + (imm << 12)
        elif (insn & 0xFFC00000) == 0xF9400000:  # LDR Xd, [Xn, #imm12*8]
            rn = (insn >> 5) & 0x1F
            imm12 = ((insn >> 10) & 0xFFF) * 8
            if rn in reg_pages:
                gaddr = reg_pages[rn] + imm12
                if gaddr >= 0x3600000:
                    globals_found.append((cur_pc, "LDR", gaddr))
                del reg_pages[rn]
        elif (insn & 0xFFC00000) == 0x91000000:  # ADD Xd, Xn, #imm12
            rn = (insn >> 5) & 0x1F
            imm12 = (insn >> 10) & 0xFFF
            if rn in reg_pages:
                gaddr = reg_pages[rn] + imm12
                if gaddr >= 0x4000000:
                    globals_found.append((cur_pc, "ADD", gaddr))
                del reg_pages[rn]
    return globals_found

def analyze_binaries():
    strings_to_search = [
        b"PouchMgr",
        b"GameDataMgr",
        b"WorldMgr",
        b"PlayerMgr",
        b"ActorSystem",
        b"StageMgr",
        b"CameraMgr",
        b"UI/Tex/Icon/",
        b"Player",
        b"LocationArea",
    ]
    for ver in ["1.0.0", "1.1.0", "1.2.0"]:
        path = os.path.join(OUT_DIR, f"main_{ver}.bin")
        with open(path, "rb") as f:
            data = f.read()
        print(f"\n==================== {ver} (size=0x{len(data):x}) ====================")
        target_map = {}
        for s in strings_to_search:
            exact = (s == b"Player")
            addrs = find_string_xrefs(data, s + (b"\x00" if exact else b""), exact=exact)
            for a in addrs[:10]:
                target_map[a] = s.decode("ascii", errors="ignore")
        hits = scan_all_adrp_add_to_targets(data, 0x3600000, set(target_map.keys()))
        for s_addr, pc in hits:
            sname = target_map[s_addr]
            glist = dump_context_globals(data, pc, window=45)
            g_str = ", ".join(f"{op}:0x{ga:x}" for _, op, ga in glist)
            print(f"  [{sname}] str@0x{s_addr:x} referenced at PC=0x{pc:07x} -> {g_str}")

if __name__ == "__main__":
    inspect_gamedata_list()
    analyze_binaries()
