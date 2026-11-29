import struct

def find_const(target):
    with open('totk_extracted/main_1.0.0.bin', 'rb') as f:
        data = f.read()
    u32s = struct.unpack_from(f"<{len(data)//4}I", data, 0)
    for i in range(len(u32s) - 2):
        # Case 1: MOVZ/MOVN + MOVK
        # Case 2: literal pool LDR
        pass

# Let's search for the literal 4 bytes in .rodata
with open('totk_extracted/main_1.0.0.bin', 'rb') as f:
    data = f.read()

for h in [0xDC0CAC64, 0x1D31A0D0, 0xAFD01D68]:
    b = struct.pack('<I', h)
    pos = 0
    while True:
        p = data.find(b, pos)
        if p == -1: break
        print(f"0x{h:08x} found at 0x{p:07x}")
        pos = p + 1
