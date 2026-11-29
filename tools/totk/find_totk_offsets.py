import os
import sys
import struct
import zstandard as zstd

sys.path.insert(0, r"d:\Projet IA\Gemini\Mod dual screen zelda totk\eden-duo-companions\tools\totk")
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

def find_string_xrefs(bin_data, text_end, rodata_start, rodata_end, target_strings):
    # First find exact offsets of target strings in rodata
    str_offs = {}
    for s in target_strings:
        b = s.encode("utf-8") + b"\x00"
        pos = bin_data.find(b, rodata_start, rodata_end)
        if pos != -1:
            str_offs[pos] = s
        else:
            # Also try substring search
            pos = bin_data.find(s.encode("utf-8"), rodata_start, rodata_end)
            if pos != -1:
                str_offs[pos] = s

    print(f"Found {len(str_offs)}/{len(target_strings)} strings in .rodata:")
    for off, s in sorted(str_offs.items()):
        print(f"  0x{off:07x}: {s!r}")

    # Group target pages (4KB pages) for fast ADRP scanning in .text
    target_pages = {}
    for off, s in str_offs.items():
        target_pages.setdefault(off & ~0xFFF, []).append((off, s))

    # Scan .text in 4-byte steps for ADRP instructions targeting any of target_pages
    u32s = struct.unpack(f"<{text_end // 4}I", bin_data[:text_end])
    for idx, insn in enumerate(u32s):
        if (insn & 0x9F000000) == 0x90000000:  # ADRP
            pc = idx * 4
            rd = insn & 0x1F
            immlo = (insn >> 29) & 3
            immhi = (insn >> 5) & 0x7FFFF
            imm = (immhi << 2) | immlo
            if imm & (1 << 20):
                imm -= 1 << 21
            page = (pc & ~0xFFF) + (imm << 12)
            if page in target_pages:
                # Check next 1..6 instructions for ADD Rd, Rd, #lo12
                for look in range(1, 7):
                    if idx + look >= len(u32s):
                        break
                    nxt = u32s[idx + look]
                    if (nxt & 0xFFC00000) == 0x91000000:  # ADD (64-bit immediate)
                        rn = (nxt >> 5) & 0x1F
                        imm12 = (nxt >> 10) & 0xFFF
                        if rn == rd:
                            full_addr = page + imm12
                            for t_off, t_str in target_pages[page]:
                                if full_addr == t_off:
                                    # Also look around pc (-12..+20 insns) for ADRP+LDR/STR/ADD into .data/.bss (>= rodata_end)
                                    globals_near = []
                                    for w in range(max(0, idx - 16), min(len(u32s) - 1, idx + 24)):
                                        wi = u32s[w]
                                        if (wi & 0x9F000000) == 0x90000000:
                                            w_pc = w * 4
                                            w_rd = wi & 0x1F
                                            w_immlo = (wi >> 29) & 3
                                            w_immhi = (wi >> 5) & 0x7FFFF
                                            w_imm = (w_immhi << 2) | w_immlo
                                            if w_imm & (1 << 20):
                                                w_imm -= 1 << 21
                                            w_page = (w_pc & ~0xFFF) + (w_imm << 12)
                                            if w_page >= rodata_end:
                                                # Check next insn for LDR/STR/ADD
                                                for wl in range(1, 4):
                                                    if w + wl >= len(u32s):
                                                        break
                                                    wn = u32s[w + wl]
                                                    w_rn = (wn >> 5) & 0x1F
                                                    if w_rn == w_rd:
                                                        if (wn & 0xFFC00000) in (0xF9400000, 0xF9000000):  # LDR/STR X
                                                            off12 = ((wn >> 10) & 0xFFF) * 8
                                                            globals_near.append(f"0x{w_page + off12:07x}")
                                                        elif (wn & 0xFFC00000) == 0x91000000:  # ADD X
                                                            off12 = (wn >> 10) & 0xFFF
                                                            globals_near.append(f"0x{w_page + off12:07x}(+)")
                                    print(f"    xref {t_str!r} at PC=0x{pc:07x} -> nearby globals: {globals_near}")

def main():
    # 1. Inspect GameDataList.Product.100.byml.zs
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
            return aes_ctr_read(f, nca_info["offset"], sec_start, romfs_base + off, sz, nca_info["ctr_key"], upper_iv)

        zsdic_sarc = parse_sarc(zstd.ZstdDecompressor().decompress(read_file("Pack/ZsDic.pack.zs")))
        dicts = {k: zstd.ZstdCompressionDict(v) for k, v in zsdic_sarc.items()}
        zs_decomp = zstd.ZstdDecompressor(dict_data=dicts["zs.zsdic"])

        def decomp(data):
            try:
                return zstd.ZstdDecompressor().decompress(data)
            except Exception:
                return zs_decomp.decompress(data)

        atbl = BymlParser(decomp(read_file("System/AddressTable/Product.100.Nin_NX_NVN.atbl.byml.zs"))).root
        print("AddressTable sample:", list(atbl.items())[:10] if isinstance(atbl, dict) else atbl[:10])

    # 2. Search main_1.1.0.bin and main_1.2.0.bin for key engine singleton strings
    targets = [
        "GameDataMgr",
        "PouchContentMgr",
        "PouchMgr",
        "PlayerMgr",
        "WorldMgr",
        "LocationMarker",
        "Pouch.Weapon.Content.Name",
        "Pouch.Bow.Content.Name",
        "Pouch.Shield.Content.Name",
        "Pouch.Armor.Content.Name",
        "Pouch.Material.Content.Name",
        "PlayerStatus.MaxLife",
        "PlayerStatus.Life",
        "PlayerStatus.MaxStamina",
        "CarryBox",
    ]
    for ver, t_end, r_start, r_end in [
        ("1.0.0", 0x2AA6A10, 0x2AA7000, 0x40DF7A4),
        ("1.1.0", 0x2B1FCB0, 0x2B20000, 0x41ACA74),
        ("1.2.0", 0x2B0AA40, 0x2B0B000, 0x419A7E4),
    ]:
        print(f"\n=== Analyzing main_{ver}.bin ===")
        with open(os.path.join(OUT_DIR, f"main_{ver}.bin"), "rb") as bf:
            bdata = bf.read()
        find_string_xrefs(bdata, t_end, r_start, r_end, targets)

if __name__ == "__main__":
    main()
