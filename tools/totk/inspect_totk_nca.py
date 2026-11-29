import os
import struct
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

WORKSPACE = r"d:\Projet IA\Gemini\Mod dual screen zelda totk"
XCI_PATH = os.path.join(WORKSPACE, "The Legend of Zelda Tears of the Kingdom v1.1.0 Eur SuperXCi - CLC.xci")
NSP_PATH = os.path.join(WORKSPACE, r"The_Legend_of_Zelda_Tears_of_the_Kingdom_Update_v1.2.0_NSW-SUXXORS\sxs-the_legend_of_zelda_tears_of_the_kingdom_v327680.nsp")
KEYS_PATH = os.path.join(WORKSPACE, r"ProdKeys.NET-v22.5.0\prod.keys")
TITLE_KEYS_PATH = os.path.join(WORKSPACE, r"ProdKeys.NET-v22.5.0\title.keys")

def load_keys(path):
    keys = {}
    if not os.path.exists(path):
        return keys
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            keys[k.strip().lower()] = bytes.fromhex(v.strip())
    return keys

def nintendo_xts_decrypt(data, key_32, start_sector=0, sector_size=0x200):
    # Nintendo NCA header XTS uses big-endian 128-bit sector number in tweak (bytes 8..16 big-endian, i.e. 16-byte big-endian int)
    # Wait: let's check AesXtsStorage::MakeAesXtsIv:
    # *reinterpret_cast<s64_be*>(out_addr + sizeof(s64)) = offset / block_size;
    # Cryptography's modes.XTS(tweak) takes a 16-byte tweak!
    # Wait: inside a 0x200 sector, XTS increments tweak as little-endian, whereas Nintendo sets initial 16-byte tweak with big-endian sector index in the second 8 bytes!
    out = bytearray(len(data))
    for i in range(0, len(data), sector_size):
        sec = start_sector + (i // sector_size)
        tweak = struct.pack(">QQ", 0, sec)
        cipher = Cipher(algorithms.AES(key_32), modes.XTS(tweak))
        dec = cipher.decryptor()
        out[i:i+sector_size] = dec.update(data[i:i+sector_size]) + dec.finalize()
    return bytes(out)

def aes_ecb_decrypt(data, key_16):
    cipher = Cipher(algorithms.AES(key_16), modes.ECB())
    dec = cipher.decryptor()
    return dec.update(data) + dec.finalize()

def parse_fs0(f, base_offset):
    f.seek(base_offset)
    hdr = f.read(0x10)
    magic, num_entries, strtab_size, _ = struct.unpack("<4sIII", hdr)
    if magic not in (b"PFS0", b"HFS0"):
        raise ValueError(f"Bad FS0 magic: {magic} at {hex(base_offset)}")
    is_hfs = (magic == b"HFS0")
    entry_size = 0x40 if is_hfs else 0x18
    entries_raw = f.read(num_entries * entry_size)
    strtab = f.read(strtab_size)
    data_offset = base_offset + 0x10 + num_entries * entry_size + strtab_size
    files = {}
    for i in range(num_entries):
        e = entries_raw[i*entry_size : (i+1)*entry_size]
        offset, size, str_off = struct.unpack("<QQI", e[:20])
        end = strtab.find(b"\x00", str_off)
        name = strtab[str_off:end].decode("utf-8", errors="ignore")
        files[name] = (data_offset + offset, size)
    return files

def inspect_nca(f, nca_offset, nca_size, prod_keys, title_keys, name=""):
    f.seek(nca_offset)
    enc_hdr = f.read(0xC00)
    hdr_key = prod_keys["header_key"]
    dec_hdr = nintendo_xts_decrypt(enc_hdr, hdr_key, 0, 0x200)
    magic = dec_hdr[0x200:0x204]
    if magic != b"NCA3":
        # Maybe NCA2?
        if magic not in (b"NCA2", b"NCA3"):
            return None
    dist_type = dec_hdr[0x204]
    content_type = dec_hdr[0x205]
    key_gen1 = dec_hdr[0x206]
    key_index = dec_hdr[0x207]
    content_size, prog_id, content_idx, sdk_ver, key_gen2 = struct.unpack("<QQIIB", dec_hdr[0x208:0x221])
    key_gen = max(key_gen1, key_gen2)
    master_key_id = max(key_gen, 1) - 1
    rights_id = dec_hdr[0x230:0x240]
    has_rights_id = any(b != 0 for b in rights_id)

    # Decrypt key area or titlekey
    ctr_key = None
    if has_rights_id:
        rid_hex = rights_id.hex().lower()
        tk_enc = title_keys.get(rid_hex)
        if tk_enc:
            tkek = prod_keys.get(f"titlekek_{master_key_id:02x}")
            if tkek:
                ctr_key = aes_ecb_decrypt(tk_enc, tkek)
    else:
        kak_name = f"key_area_key_application_{master_key_id:02x}"
        kak = prod_keys.get(kak_name)
        if kak:
            key_area_dec = aes_ecb_decrypt(dec_hdr[0x300:0x340], kak)
            ctr_key = key_area_dec[0x20:0x30]

    ctype_names = {0: "Program", 1: "Meta", 2: "Control", 3: "Manual", 4: "Data", 5: "PublicData"}
    print(f"  NCA {name}: prog_id={prog_id:016X} type={ctype_names.get(content_type, content_type)} size={content_size/1048576:.1f}MB key_gen={key_gen} (mk={master_key_id:02x}) rights_id={rights_id.hex() if has_rights_id else 'None'} ctr_key={'OK' if ctr_key else 'MISSING'}")

    sections = []
    for s in range(4):
        start_sec, end_sec, hash_sec, _ = struct.unpack("<IIII", dec_hdr[0x240 + s*16 : 0x250 + s*16])
        if start_sec == 0 and end_sec == 0:
            continue
        fsh = dec_hdr[0x400 + s*0x200 : 0x600 + s*0x200]
        version, fs_type, hash_type, enc_type, meta_hash_type = struct.unpack("<HBBBB", fsh[:6])
        upper_iv = struct.unpack("<Q", fsh[0x140:0x148])[0]
        # Patch info at 0x100
        ind_off, ind_size = struct.unpack("<qq", fsh[0x100:0x110])
        ctrex_off, ctrex_size = struct.unpack("<qq", fsh[0x120:0x130])
        print(f"    Section {s}: start={start_sec*0x200:#x} end={end_sec*0x200:#x} fs_type={fs_type} hash_type={hash_type} enc_type={enc_type} upper_iv={upper_iv:#x} ind=({ind_off:#x},{ind_size:#x}) ctrex=({ctrex_off:#x},{ctrex_size:#x})")
        sections.append((s, start_sec*0x200, end_sec*0x200, fsh))
    return {
        "offset": nca_offset,
        "size": nca_size,
        "prog_id": prog_id,
        "content_type": content_type,
        "ctr_key": ctr_key,
        "sections": sections,
        "dec_hdr": dec_hdr,
    }

def main():
    prod_keys = load_keys(KEYS_PATH)
    title_keys = load_keys(TITLE_KEYS_PATH)
    print(f"Loaded {len(prod_keys)} prod.keys and {len(title_keys)} title.keys")

    print("\n--- Inspecting XCI (v1.1.0) ---")
    with open(XCI_PATH, "rb") as f:
        # Check HEAD at 0x100 or 0x1100
        f.seek(0x100)
        if f.read(4) == b"HEAD":
            hdr_off = 0
        else:
            hdr_off = 0x1000
        f.seek(hdr_off + 0x130)
        hfs_offset, hfs_size = struct.unpack("<QQ", f.read(16))
        print(f"XCI HFS0 at {hfs_offset + hdr_off:#x}")
        parts = parse_fs0(f, hfs_offset + hdr_off)
        for pname, (poff, psize) in parts.items():
            print(f"Partition '{pname}' at {poff:#x} ({psize/1048576:.1f} MB)")
            if pname == "secure":
                sec_files = parse_fs0(f, poff)
                for fname, (foff, fsize) in sec_files.items():
                    if fname.endswith(".nca"):
                        inspect_nca(f, foff, fsize, prod_keys, title_keys, fname)
                    elif fname.endswith(".tik"):
                        f.seek(foff + 0x180)
                        tk = f.read(16)
                        f.seek(foff + 0x2A0)
                        rid = f.read(16)
                        title_keys[rid.hex().lower()] = tk
                        print(f"  Found Ticket {fname}: rights_id={rid.hex()} titlekey={tk.hex()}")

    print("\n--- Inspecting Update NSP (v1.2.0) ---")
    with open(NSP_PATH, "rb") as f:
        nsp_files = parse_fs0(f, 0)
        # First pass: load tickets
        for fname, (foff, fsize) in nsp_files.items():
            if fname.endswith(".tik"):
                f.seek(foff + 0x180)
                tk = f.read(16)
                f.seek(foff + 0x2A0)
                rid = f.read(16)
                title_keys[rid.hex().lower()] = tk
                print(f"  Found Ticket {fname}: rights_id={rid.hex()} titlekey={tk.hex()}")
        for fname, (foff, fsize) in nsp_files.items():
            if fname.endswith(".nca"):
                inspect_nca(f, foff, fsize, prod_keys, title_keys, fname)

if __name__ == "__main__":
    main()
