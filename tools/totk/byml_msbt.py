import struct

def parse_msbt(data):
    if len(data) < 0x20 or data[:8] != b"MsgStdBn":
        return {}
    bom = "<" if struct.unpack("<H", data[8:10])[0] == 0xFEFF else ">"
    encoding = data[12]
    sec_count = struct.unpack(bom + "H", data[14:16])[0]
    file_size = struct.unpack(bom + "I", data[18:22])[0]
    pos = 0x20
    lbl1 = None
    txt2 = None
    while pos + 16 <= len(data):
        tag = data[pos : pos + 4]
        sz = struct.unpack(bom + "I", data[pos + 4 : pos + 8])[0]
        body = data[pos + 16 : pos + 16 + sz]
        if tag == b"LBL1":
            lbl1 = body
        elif tag == b"TXT2":
            txt2 = body
        pos += 16 + ((sz + 15) & ~15)
    if not lbl1 or not txt2:
        return {}
    txt_cnt = struct.unpack(bom + "I", txt2[:4])[0]
    strings = []
    for i in range(txt_cnt):
        s_off = struct.unpack(bom + "I", txt2[4 + i * 4 : 8 + i * 4])[0]
        e_off = struct.unpack(bom + "I", txt2[4 + (i + 1) * 4 : 8 + (i + 1) * 4])[0] if i + 1 < txt_cnt else len(txt2)
        raw = txt2[s_off:e_off]
        # Parse UTF-16 message stripping control tags (0x000E = tag start, 0x000F = tag end)
        chars = []
        p = 0
        while p + 2 <= len(raw):
            ch = struct.unpack(bom + "H", raw[p : p + 2])[0]
            p += 2
            if ch == 0:
                break
            elif ch == 0x000E:
                # Control code: group(u16), type(u16), param_size(u16), params(param_size)
                if p + 6 <= len(raw):
                    grp, typ, p_sz = struct.unpack(bom + "HHH", raw[p : p + 6])
                    p += 6 + p_sz
                else:
                    break
            elif ch == 0x000F:
                # Closing control code: group(u16), type(u16)
                p += 4
            else:
                chars.append(chr(ch))
        strings.append("".join(chars).strip())

    buckets = struct.unpack(bom + "I", lbl1[:4])[0]
    out = {}
    for b in range(buckets):
        cnt, off = struct.unpack(bom + "II", lbl1[4 + b * 8 : 12 + b * 8])
        cur = off
        for _ in range(cnt):
            nlen = lbl1[cur]
            name = lbl1[cur + 1 : cur + 1 + nlen].decode("utf-8", errors="ignore")
            idx = struct.unpack(bom + "I", lbl1[cur + 1 + nlen : cur + 5 + nlen])[0]
            cur += 5 + nlen
            if idx < len(strings):
                out[name] = strings[idx]
    return out


class BymlParser:
    def __init__(self, data):
        self.data = data
        magic = data[:2]
        self.bom = "<" if magic == b"YB" else ">"
        self.version = struct.unpack(self.bom + "H", data[2:4])[0]
        hk_off, st_off, root_off = struct.unpack(self.bom + "III", data[4:16])
        self.hash_keys = self._read_string_table(hk_off) if hk_off else []
        self.strings = self._read_string_table(st_off) if st_off else []
        self.root = self._parse_container(root_off) if root_off else None

    def _u24(self, b):
        if self.bom == "<":
            return b[0] | (b[1] << 8) | (b[2] << 16)
        return (b[0] << 16) | (b[1] << 8) | b[2]

    def _read_string_table(self, off):
        if off == 0 or self.data[off] != 0xC2:
            return []
        cnt = self._u24(self.data[off + 1 : off + 4])
        res = []
        for i in range(cnt):
            s_rel = struct.unpack(self.bom + "I", self.data[off + 4 + i * 4 : off + 8 + i * 4])[0]
            start = off + s_rel
            end = self.data.find(b"\x00", start)
            res.append(self.data[start:end].decode("utf-8", errors="ignore"))
        return res

    def _parse_value(self, ntype, val_off):
        d = self.data
        b = self.bom
        if ntype == 0xA0:  # String
            idx = struct.unpack(b + "I", d[val_off : val_off + 4])[0]
            return self.strings[idx] if idx < len(self.strings) else ""
        if ntype == 0xA1:  # Binary data
            off = struct.unpack(b + "I", d[val_off : val_off + 4])[0]
            sz = struct.unpack(b + "I", d[off : off + 4])[0]
            return d[off + 4 : off + 4 + sz]
        if ntype in (0xC0, 0xC1, 0xC3, 0xC4, 0x20, 0x21):
            off = struct.unpack(b + "I", d[val_off : val_off + 4])[0]
            return self._parse_container(off)
        if ntype == 0xD0:
            return struct.unpack(b + "I", d[val_off : val_off + 4])[0] != 0
        if ntype == 0xD1:
            return struct.unpack(b + "i", d[val_off : val_off + 4])[0]
        if ntype == 0xD2:
            return struct.unpack(b + "f", d[val_off : val_off + 4])[0]
        if ntype == 0xD3:
            return struct.unpack(b + "I", d[val_off : val_off + 4])[0]
        if ntype == 0xD4:
            off = struct.unpack(b + "I", d[val_off : val_off + 4])[0]
            return struct.unpack(b + "q", d[off : off + 8])[0]
        if ntype == 0xD5:
            off = struct.unpack(b + "I", d[val_off : val_off + 4])[0]
            return struct.unpack(b + "Q", d[off : off + 8])[0]
        if ntype == 0xD6:
            off = struct.unpack(b + "I", d[val_off : val_off + 4])[0]
            return struct.unpack(b + "d", d[off : off + 8])[0]
        if ntype == 0xFF:
            return None
        return None

    def _parse_container(self, off):
        d = self.data
        b = self.bom
        ntype = d[off]
        cnt = self._u24(d[off + 1 : off + 4])
        if ntype == 0xC0:  # Array
            types = d[off + 4 : off + 4 + cnt]
            vals_base = off + 4 + ((cnt + 3) & ~3)
            return [self._parse_value(types[i], vals_base + i * 4) for i in range(cnt)]
        if ntype == 0xC1:  # Dict (24-bit key index + 8-bit type + 32-bit value)
            out = {}
            cur = off + 4
            for _ in range(cnt):
                k_idx = self._u24(d[cur : cur + 3])
                vt = d[cur + 3]
                key = self.hash_keys[k_idx] if k_idx < len(self.hash_keys) else f"k_{k_idx}"
                out[key] = self._parse_value(vt, cur + 4)
                cur += 8
            return out
        if ntype in (0x20, 0xC3):  # HashMap u32 (8 bytes per entry: u32 hash + u32 value, followed by types array)
            out = {}
            types_off = off + 4 + cnt * 8
            types = d[types_off : types_off + cnt]
            for i in range(cnt):
                e_off = off + 4 + i * 8
                h = struct.unpack(b + "I", d[e_off : e_off + 4])[0]
                out[h] = self._parse_value(types[i], e_off + 4)
            return out
        if ntype in (0x21, 0xC4):  # Remapped Dict / HashMap u64
            out = {}
            types_off = off + 4 + cnt * 12
            types = d[types_off : types_off + cnt]
            for i in range(cnt):
                e_off = off + 4 + i * 12
                h = struct.unpack(b + "Q", d[e_off : e_off + 8])[0]
                out[h] = self._parse_value(types[i], e_off + 8)
            return out
        return None
