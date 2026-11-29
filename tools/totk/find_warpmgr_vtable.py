import struct

with open('totk_extracted/main_1.0.0.bin', 'rb') as f:
    bin_data = f.read()

# Let's search for typeinfo for WarpMgr
# In C++ (Itanium ABI), typeinfo name is _ZTS7WarpMgr or similar
for s in [b'7WarpMgr', b'WarpMgr', b'_ZTV7WarpMgr', b'_ZTI7WarpMgr']:
    pos = 0
    while True:
        p = bin_data.find(s, pos)
        if p == -1: break
        print(f"Found {s.decode()} at 0x{p:07x}")
        # Check if pointed to by a vtable or typeinfo
        ptr = struct.pack('<Q', p)
        pos2 = 0
        while True:
            p2 = bin_data.find(ptr, pos2)
            if p2 == -1: break
            print(f"   Pointed to at 0x{p2:07x}")
            pos2 = p2 + 1
        pos = p + 1
