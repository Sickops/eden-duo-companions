import struct

with open("totk_extracted/main_1.0.0.bin", "rb") as f:
    data = f.read()

for target in [0x3708be3, 0x3708bd7, 0x37427cb, 0x37427d2]:
    b = struct.pack("<Q", target)
    idx = 0
    while True:
        pos = data.find(b, idx)
        if pos == -1: break
        print(f"Pointer to 0x{target:x} found at 0x{pos:x}")
        idx = pos + 8
