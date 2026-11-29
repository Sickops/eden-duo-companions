import struct
import texture2ddecoder
from PIL import Image

def block_linear_offset(x, y, bpp, block_height, gobs_per_row):
    gob = ((y // (8 * block_height)) * 512 * block_height * gobs_per_row +
           (x * bpp // 64) * 512 * block_height +
           ((y % (8 * block_height)) // 8) * 512)
    xb = x * bpp
    return (gob +
            ((xb % 64) // 32) * 256 +
            ((y % 8) // 2) * 64 +
            ((xb % 32) // 16) * 32 +
            (y % 2) * 16 +
            (xb % 16))

ASTC_BLOCKS = {
    0x2D: (4, 4),
    0x2E: (5, 4),
    0x2F: (5, 5),
    0x30: (6, 5),
    0x31: (6, 6),
    0x32: (8, 5),
    0x33: (8, 6),
    0x34: (8, 8),
    0x35: (10, 5),
    0x36: (10, 6),
    0x37: (10, 8),
    0x38: (10, 10),
    0x39: (12, 10),
    0x3A: (12, 12),
}

def describe_format(fmt):
    t = fmt >> 8
    if t == 0x02: return ("raw", 1, 1, 1, "R8")
    if t == 0x07: return ("raw", 1, 1, 2, "R5G6B5")
    if t == 0x09: return ("raw", 1, 1, 2, "R8G8")
    if t == 0x0B: return ("raw", 1, 1, 4, "R8G8B8A8")
    if t == 0x0C: return ("raw", 1, 1, 4, "B8G8R8A8")
    if t == 0x0F: return ("raw", 1, 1, 2, "B5G6R5")
    if t == 0x1A: return ("bc1", 4, 4, 8, "BC1")
    if t == 0x1B: return ("bc2", 4, 4, 16, "BC2")
    if t == 0x1C: return ("bc3", 4, 4, 16, "BC3")
    if t == 0x1D: return ("bc4", 4, 4, 8, "BC4")
    if t == 0x1E: return ("bc5", 4, 4, 16, "BC5")
    if t == 0x20: return ("bc7", 4, 4, 16, "BC7")
    if t in ASTC_BLOCKS:
        bw, bh = ASTC_BLOCKS[t]
        return ("astc", bw, bh, 16, f"ASTC{bw}x{bh}")
    return (None, 1, 1, 0, f"Unknown_{fmt:#x}")

def parse_bntx(bntx):
    if bntx[:4] != b"BNTX" or bntx[0x20:0x24] != b"NX  ":
        return {}
    count = struct.unpack("<I", bntx[0x24:0x28])[0]
    table = struct.unpack("<Q", bntx[0x28:0x30])[0]
    out = {}
    for i in range(count):
        info = struct.unpack("<Q", bntx[table + i * 8 : table + (i + 1) * 8])[0]
        if bntx[info : info + 4] != b"BRTI":
            continue
        mip_count = struct.unpack("<H", bntx[info + 0x16 : info + 0x18])[0]
        fmt = struct.unpack("<I", bntx[info + 0x1C : info + 0x20])[0]
        w, h, d = struct.unpack("<III", bntx[info + 0x24 : info + 0x30])
        block_height_log2 = struct.unpack("<I", bntx[info + 0x34 : info + 0x38])[0] & 7
        channels = list(bntx[info + 0x58 : info + 0x5C])
        name_at = struct.unpack("<Q", bntx[info + 0x60 : info + 0x68])[0]
        mips_at = struct.unpack("<Q", bntx[info + 0x70 : info + 0x78])[0]
        nlen = struct.unpack("<H", bntx[name_at : name_at + 2])[0]
        name = bntx[name_at + 2 : name_at + 2 + nlen].decode("utf-8", errors="ignore")
        mip0 = struct.unpack("<Q", bntx[mips_at : mips_at + 8])[0]
        out[name] = {
            "name": name,
            "width": w,
            "height": h,
            "format": fmt,
            "block_height_log2": block_height_log2,
            "channels": channels,
            "mip0": mip0,
        }
    return out

def decode_bntx_texture(bntx, tex_meta):
    w = tex_meta["width"]
    h = tex_meta["height"]
    fmt = tex_meta["format"]
    kind, bw, bh, bpp, _ = describe_format(fmt)
    if kind is None:
        raise ValueError(f"Unsupported format {fmt:#x}")

    grid_w = (w + bw - 1) // bw
    grid_h = (h + bh - 1) // bh
    block_height = 1 << tex_meta["block_height_log2"]
    gobs_per_row = (grid_w * bpp + 63) // 64
    group_rows = (grid_h + 8 * block_height - 1) // (8 * block_height)
    layer_bytes = group_rows * 512 * block_height * gobs_per_row
    offset = tex_meta["mip0"]
    tiled = bntx[offset : offset + layer_bytes]

    # Untile block-linear to linear row-major blocks
    linear = bytearray(grid_w * grid_h * bpp)
    t_len = len(tiled)
    for y in range(grid_h):
        row_off = y * grid_w * bpp
        for x in range(grid_w):
            gob = ((y // (8 * block_height)) * 512 * block_height * gobs_per_row +
                   (x * bpp // 64) * 512 * block_height +
                   ((y % (8 * block_height)) // 8) * 512)
            xb = x * bpp
            at = (gob +
                  ((xb % 64) // 32) * 256 +
                  ((y % 8) // 2) * 64 +
                  ((xb % 32) // 16) * 32 +
                  (y % 2) * 16 +
                  (xb % 16))
            if at + bpp <= t_len:
                linear[row_off + x * bpp : row_off + (x + 1) * bpp] = tiled[at : at + bpp]

    linear_bytes = bytes(linear)
    # Note: texture2ddecoder outputs BGRA bytes!
    if kind == "astc":
        bgra = bytearray(texture2ddecoder.decode_astc(linear_bytes, w, h, bw, bh))
    elif kind == "bc1":
        bgra = bytearray(texture2ddecoder.decode_bc1(linear_bytes, w, h))
    elif kind == "bc3":
        bgra = bytearray(texture2ddecoder.decode_bc3(linear_bytes, w, h))
    elif kind == "bc4":
        bgra = bytearray(texture2ddecoder.decode_bc4(linear_bytes, w, h))
        # BC4 in texture2ddecoder puts decoded red into R,G,B (or B,G,R) and A=255.
        # In Switch GPU (mod_nx_assets.cpp line 470), BC4 raw output has R=val, G=0, B=0, A=255 before swizzle!
        for i in range(0, len(bgra), 4):
            # bgra[i+2] is R
            bgra[i] = 0     # B = 0
            bgra[i+1] = 0   # G = 0
            bgra[i+3] = 255 # A = 255
    elif kind == "bc5":
        bgra = bytearray(texture2ddecoder.decode_bc5(linear_bytes, w, h))
        for i in range(0, len(bgra), 4):
            bgra[i] = 0     # B = 0
            bgra[i+3] = 255 # A = 255
    elif kind == "bc7":
        bgra = bytearray(texture2ddecoder.decode_bc7(linear_bytes, w, h))
    elif kind == "raw":
        t = fmt >> 8
        bgra = bytearray(w * h * 4)
        for i in range(w * h):
            s = linear_bytes[i * bpp : (i + 1) * bpp]
            if t == 0x02: # R8
                bgra[i*4 + 2] = s[0]
                bgra[i*4 + 3] = 255
            elif t == 0x09: # R8G8
                bgra[i*4 + 2] = s[0]
                bgra[i*4 + 1] = s[1]
                bgra[i*4 + 3] = 255
            elif t == 0x0B: # R8G8B8A8
                bgra[i*4 + 2] = s[0]
                bgra[i*4 + 1] = s[1]
                bgra[i*4 + 0] = s[2]
                bgra[i*4 + 3] = s[3]
            elif t == 0x0C: # B8G8R8A8
                bgra[i*4 : i*4 + 4] = s
    else:
        raise ValueError(f"Unhandled kind {kind}")

    # Convert BGRA -> RGBA and apply channel swizzle (0->0, 1->255, 2->R, 3->G, 4->B, 5->A)
    img = Image.frombytes("RGBA", (w, h), bytes(bgra), "raw", "BGRA")
    ch = tex_meta["channels"]
    if ch != [2, 3, 4, 5]:
        r_band, g_band, b_band, a_band = img.split()
        zero_band = Image.new("L", (w, h), 0)
        one_band = Image.new("L", (w, h), 255)
        src_bands = [zero_band, one_band, r_band, g_band, b_band, a_band]
        out_bands = [src_bands[c] if 0 <= c <= 5 else src_bands[i + 2] for i, c in enumerate(ch)]
        img = Image.merge("RGBA", out_bands)
    return img
