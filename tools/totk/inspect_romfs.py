import os
import struct
from extract_exefs import aes_ctr_read, OUT_DIR
from inspect_totk_nca import load_keys, parse_fs0, inspect_nca, XCI_PATH, KEYS_PATH, TITLE_KEYS_PATH

ROMFS_EMPTY = 0xFFFFFFFF

class TotkBaseRomFS:
    def __init__(self, f, nca_info):
        self.f = f
        self.nca_offset = nca_info["offset"]
        self.ctr_key = nca_info["ctr_key"]
        sec1 = nca_info["sections"][1]
        _, self.sec_start, self.sec_end, fsh = sec1
        self.upper_iv = struct.unpack("<Q", fsh[0x140:0x148])[0]
        # IntegrityMetaInfo at fsh[0x08..]:
        # magic(4), version(4), master_hash_size(4), max_layers(4) -> at 0x08+0x10 = 0x18: 6 levels of (offset(8), size(8), block_order(4), res(4)) = 24 bytes each
        max_layers = struct.unpack("<I", fsh[0x14:0x18])[0]
        # Data level is level (max_layers - 2)
        lvl_off = 0x18 + (max_layers - 2) * 24
        self.romfs_base, self.romfs_size, block_order = struct.unpack("<QQI", fsh[lvl_off:lvl_off+20])
        print(f"RomFS base at rel={self.romfs_base:#x}, size={self.romfs_size/1048576:.1f} MB")

        hdr = self.read_romfs(0, 0x50)
        (self.hdr_size,
         self.dir_hash_off, self.dir_hash_sz,
         self.dir_meta_off, self.dir_meta_sz,
         self.file_hash_off, self.file_hash_sz,
         self.file_meta_off, self.file_meta_sz,
         self.data_off) = struct.unpack("<QQQQQQQQQQ", hdr)
        print(f"RomFS Header: size={self.hdr_size:#x}, dir_meta={self.dir_meta_sz/1024:.1f}KB, file_meta={self.file_meta_sz/1024:.1f}KB, data_off={self.data_off:#x}")
        self.dir_meta = self.read_romfs(self.dir_meta_off, self.dir_meta_sz)
        self.file_meta = self.read_romfs(self.file_meta_off, self.file_meta_sz)
        self.files = {}
        self._walk_dir(0, "")

    def read_romfs(self, offset, size):
        return aes_ctr_read(self.f, self.nca_offset, self.sec_start, self.romfs_base + offset, size, self.ctr_key, self.upper_iv)

    def _walk_dir(self, dir_off, prefix):
        while dir_off != ROMFS_EMPTY:
            parent, sibling, child_dir, child_file, h, nlen = struct.unpack("<IIIIII", self.dir_meta[dir_off:dir_off+24])
            name = self.dir_meta[dir_off+24 : dir_off+24+nlen].decode("utf-8", errors="ignore")
            cur_path = f"{prefix}/{name}" if prefix else name
            if child_file != ROMFS_EMPTY:
                self._walk_files(child_file, cur_path)
            if child_dir != ROMFS_EMPTY:
                self._walk_dir(child_dir, cur_path)
            dir_off = sibling

    def _walk_files(self, file_off, dir_path):
        while file_off != ROMFS_EMPTY:
            parent, sibling, f_off, f_sz, h, nlen = struct.unpack("<IIQQII", self.file_meta[file_off:file_off+32])
            name = self.file_meta[file_off+32 : file_off+32+nlen].decode("utf-8", errors="ignore")
            full_path = f"{dir_path}/{name}" if dir_path else name
            self.files[full_path] = (self.data_off + f_off, f_sz)
            file_off = sibling

    def read_file(self, path):
        off, sz = self.files[path]
        return self.read_romfs(off, sz)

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
        info_100 = inspect_nca(f, *sec_files["9d827368992a2faafa9062aa5458b7ec.nca"], prod_keys, title_keys, "1.0.0")
        romfs = TotkBaseRomFS(f, info_100)
        print(f"Total files in RomFS: {len(romfs.files)}")
        top_dirs = {}
        for p, (_, sz) in romfs.files.items():
            top = p.split("/")[0]
            top_dirs[top] = top_dirs.get(top, 0) + 1
        print("Top-level directories:")
        for k, v in sorted(top_dirs.items()):
            print(f"  {k}: {v} files")

        # Save file list to disk for fast searching
        index_path = os.path.join(OUT_DIR, "romfs_files.txt")
        with open(index_path, "w", encoding="utf-8") as wf:
            for p in sorted(romfs.files.keys()):
                off, sz = romfs.files[p]
                wf.write(f"{p}\t{off}\t{sz}\n")
        print(f"Saved file list to {index_path}")

        # Print interesting UI, Font, Map, Location, Mals files
        for kw in ["Font", "Layout", "UI", "Tex", "Map", "Location", "Static", "Pack", "Mals"]:
            matches = [p for p in romfs.files if kw.lower() in p.lower()]
            print(f"\nMatches for '{kw}' ({len(matches)} total, first 25):")
            for m in sorted(matches)[:25]:
                print(f"  {m} ({romfs.files[m][1]} B)")

if __name__ == "__main__":
    main()
