import os
import struct
import lz4.block
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from inspect_totk_nca import load_keys, parse_fs0, inspect_nca, XCI_PATH, NSP_PATH, KEYS_PATH, TITLE_KEYS_PATH

WORKSPACE = r"d:\Projet IA\Gemini\Mod dual screen zelda totk"
OUT_DIR = os.path.join(WORKSPACE, "totk_extracted")
os.makedirs(OUT_DIR, exist_ok=True)

def aes_ctr_read(f, nca_offset, sec_start, rel_offset, size, key_16, upper_iv):
    # NCA AES-CTR counter uses absolute offset inside the NCA!
    # Wait: let's verify! In AesCtrStorage (fssystem_nca_file_system_driver.cpp):
    # CreateAesCtrStorage passes fs_data_offset!
    # Let's check what offset AesCtrStorage::MakeIv uses:
    # MakeIv(dst, IvSize, upper, offset) where offset is theNCA-relative byte offset (sec_start + rel_offset)!
    nca_rel = sec_start + rel_offset
    aligned_start = (nca_rel // 16) * 16
    aligned_end = ((nca_rel + size + 15) // 16) * 16
    f.seek(nca_offset + aligned_start)
    enc = f.read(aligned_end - aligned_start)
    # Build IV: upper_iv (big-endian 64-bit? Wait: MakeIv writes *reinterpret_cast<u64_be*>(out+0) = upper)
    # Let's check fssystem_nca_header.h:
    # union NcaAesCtrUpperIv { u64 value; struct { u32 generation; u32 secure_value; } part; };
    # Wait: in fsh[0x140:0x148], bytes 0..4 are generation, bytes 4..8 are secure_value!
    # When read as little-endian u64 `upper` and written as `u64_be` to IV[0..8], that swaps the 8 bytes of fsh[0x140:0x148]!
    iv = struct.pack(">QQ", upper_iv, aligned_start // 16)
    cipher = Cipher(algorithms.AES(key_16), modes.CTR(iv))
    dec = cipher.decryptor()
    raw = dec.update(enc) + dec.finalize()
    skip = nca_rel - aligned_start
    return raw[skip : skip + size]

def decompress_nso(nso_bytes):
    magic = nso_bytes[:4]
    if magic != b"NSO0":
        raise ValueError(f"Not NSO0: {magic}")
    flags = struct.unpack("<I", nso_bytes[0x0C:0x10])[0]
    t_foff, t_moff, t_size = struct.unpack("<III", nso_bytes[0x10:0x1C])
    r_foff, r_moff, r_size = struct.unpack("<III", nso_bytes[0x20:0x2C])
    d_foff, d_moff, d_size = struct.unpack("<III", nso_bytes[0x30:0x3C])
    bss_size = struct.unpack("<I", nso_bytes[0x3C:0x40])[0]
    build_id = nso_bytes[0x40:0x60]
    t_csize, r_csize, d_csize = struct.unpack("<III", nso_bytes[0x60:0x6C])
    print(f"    NSO0: build_id={build_id.hex().upper()}")
    print(f"      .text:   mem={t_moff:#x}..{t_moff+t_size:#x} ({t_size/1048576:.2f} MB)")
    print(f"      .rodata: mem={r_moff:#x}..{r_moff+r_size:#x} ({r_size/1048576:.2f} MB)")
    print(f"      .data:   mem={d_moff:#x}..{d_moff+d_size:#x} ({d_size/1048576:.2f} MB), .bss={bss_size:#x} (end={d_moff+d_size+bss_size:#x})")

    text = lz4.block.decompress(nso_bytes[t_foff:t_foff+t_csize], uncompressed_size=t_size) if (flags & 1) else nso_bytes[t_foff:t_foff+t_size]
    rodata = lz4.block.decompress(nso_bytes[r_foff:r_foff+r_csize], uncompressed_size=r_size) if (flags & 2) else nso_bytes[r_foff:r_foff+r_size]
    data = lz4.block.decompress(nso_bytes[d_foff:d_foff+d_csize], uncompressed_size=d_size) if (flags & 4) else nso_bytes[d_foff:d_foff+d_size]

    full_image = bytearray(d_moff + d_size)
    full_image[t_moff:t_moff+t_size] = text
    full_image[r_moff:r_moff+r_size] = rodata
    full_image[d_moff:d_moff+d_size] = data
    return bytes(full_image), build_id.hex().upper(), (t_moff, t_size, r_moff, r_size, d_moff, d_size, bss_size)

def extract_exefs_from_nca(f, nca_info, label):
    sec0 = nca_info["sections"][0]
    s_idx, sec_start, sec_end, fsh = sec0
    upper_iv = struct.unpack("<Q", fsh[0x140:0x148])[0]
    # In HierarchicalSha256Data (fsh[0x08..]), layer_count is at 0x2C, regions at 0x30:
    # region 0 is hash table, region 1 is the PFS0 data!
    layer_count = struct.unpack("<I", fsh[0x2C:0x30])[0]
    pfs0_off, pfs0_size = struct.unpack("<QQ", fsh[0x30 + (layer_count-1)*16 : 0x40 + (layer_count-1)*16])
    print(f"  [{label}] ExeFS PFS0 at rel={pfs0_off:#x} size={pfs0_size/1048576:.2f}MB")
    hdr = aes_ctr_read(f, nca_info["offset"], sec_start, pfs0_off, 0x400, nca_info["ctr_key"], upper_iv)
    magic, num_entries, strtab_size, _ = struct.unpack("<4sIII", hdr[:16])
    print(f"    Magic={magic} entries={num_entries}")
    if magic != b"PFS0":
        raise ValueError(f"Expected PFS0, got {magic}")
    entry_size = 0x18
    strtab_off = 16 + num_entries * entry_size
    data_base = strtab_off + strtab_size
    for i in range(num_entries):
        e_off, e_size, s_off = struct.unpack("<QQI", hdr[16 + i*entry_size : 16 + i*entry_size + 20])
        end = hdr.find(b"\x00", strtab_off + s_off)
        fname = hdr[strtab_off + s_off : end].decode("utf-8", errors="ignore")
        print(f"    File '{fname}': offset={e_off:#x} size={e_size/1048576:.2f}MB")
        if fname == "main":
            nso_bytes = aes_ctr_read(f, nca_info["offset"], sec_start, pfs0_off + data_base + e_off, e_size, nca_info["ctr_key"], upper_iv)
            img, bid, layout = decompress_nso(nso_bytes)
            out_path = os.path.join(OUT_DIR, f"main_{label}.bin")
            with open(out_path, "wb") as wf:
                wf.write(img)
            print(f"    Saved decompressed image to {out_path}")

def main():
    prod_keys = load_keys(KEYS_PATH)
    title_keys = load_keys(TITLE_KEYS_PATH)

    with open(XCI_PATH, "rb") as f:
        f.seek(0x100)
        hdr_off = 0 if f.read(4) == b"HEAD" else 0x1000
        f.seek(hdr_off + 0x130)
        hfs_offset, _ = struct.unpack("<QQ", f.read(16))
        parts = parse_fs0(f, hfs_offset + hdr_off)
        sec_files = parse_fs0(f, parts["secure"][0])
        # Base 1.0.0 NCA
        info_100 = inspect_nca(f, *sec_files["9d827368992a2faafa9062aa5458b7ec.nca"], prod_keys, title_keys, "1.0.0")
        extract_exefs_from_nca(f, info_100, "1.0.0")
        # Update 1.1.0 NCA inside SuperXCI
        info_110 = inspect_nca(f, *sec_files["33f9c792ebd3d627ef086576a6982ca8.nca"], prod_keys, title_keys, "1.1.0")
        extract_exefs_from_nca(f, info_110, "1.1.0")

    with open(NSP_PATH, "rb") as f:
        nsp_files = parse_fs0(f, 0)
        for fname, (foff, fsize) in nsp_files.items():
            if fname.endswith(".tik"):
                f.seek(foff + 0x180)
                tk = f.read(16)
                f.seek(foff + 0x2A0)
                rid = f.read(16)
                title_keys[rid.hex().lower()] = tk
        info_120 = inspect_nca(f, *nsp_files["9094ce19b539f680bea4cdb958fe6745.nca"], prod_keys, title_keys, "1.2.0")
        extract_exefs_from_nca(f, info_120, "1.2.0")

if __name__ == "__main__":
    main()
