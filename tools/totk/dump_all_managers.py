import struct

with open('totk_extracted/main_1.0.0.bin', 'rb') as f:
    bin_data = f.read()

# Check entries before 0x2e63c00
p = 0x2e63c00
while p >= 0x2e60000:
    g_ptr, flags, s_ptr = struct.unpack('<QQQ', bin_data[p-0x18:p])
    if 0x4000000 <= s_ptr <= 0x4500000 and 0x4000000 <= g_ptr <= 0x4500000:
        p -= 0x18
    else:
        break

print('Table really starts at:', hex(p))
# Dump all entries from p until end of table
count = 0
while True:
    entry = p + count * 0x18
    g_ptr, flags, s_ptr = struct.unpack('<QQQ', bin_data[entry:entry+0x18])
    if not (0x4000000 <= s_ptr <= 0x4500000 and 0x4000000 <= g_ptr <= 0x4500000):
        break
    end = bin_data.find(b'\x00', s_ptr)
    name = bin_data[s_ptr:end].decode('ascii', errors='ignore')
    print(f'[{count:2d}] g_ptr=0x{g_ptr:x} s_ptr=0x{s_ptr:x} flags=0x{flags:x} -> "{name}"')
    count += 1
