import struct

with open('totk_extracted/main_1.0.0.bin', 'rb') as f:
    bin_data = f.read()

start = 0x2e63c00
for i in range(0, 0x100, 8):
    val = struct.unpack('<Q', bin_data[start+i:start+i+8])[0]
    comment = ''
    if 0 <= val < len(bin_data):
        try:
            end = bin_data.find(b'\x00', val)
            s = bin_data[val:end].decode('ascii')
            if len(s) > 1 and s.isprintable():
                comment = f'-> str "{s}"'
        except:
            pass
    print(f'0x{start+i:x}: 0x{val:016x} {comment}')
