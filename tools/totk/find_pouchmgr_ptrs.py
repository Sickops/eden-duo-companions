import struct

with open('totk_extracted/main_1.0.0.bin', 'rb') as f:
    bin_data = f.read()

for str_pos in [0x364f7b7, 0x36c2460, 0x36c2481]:
    ptr = struct.pack('<Q', str_pos)
    pos = 0
    found = False
    while True:
        p = bin_data.find(ptr, pos)
        if p == -1: break
        found = True
        print(f'Pointer to PouchMgr (0x{str_pos:x}) at 0x{p:x}')
        # dump 48 bytes around p
        for k in range(-24, 48, 8):
            val = struct.unpack('<Q', bin_data[p+k:p+k+8])[0]
            print(f'   0x{p+k:x}: 0x{val:016x}')
        pos = p + 1
    if not found:
        print(f'No direct pointer to 0x{str_pos:x}')
