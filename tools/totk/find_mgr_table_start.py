import struct

with open('totk_extracted/main_1.0.0.bin', 'rb') as f:
    bin_data = f.read()

# Each entry is 24 bytes (0x18).
# string pointer, void** global_ptr, uint64 flags
p = 0x2e63c00
while p > 0:
    s_ptr, g_ptr, flags = struct.unpack('<QQQ', bin_data[p-0x18:p])
    if 0x4000000 <= s_ptr <= 0x4500000 and 0x4000000 <= g_ptr <= 0x4500000:
        p -= 0x18
    else:
        break

print('Table starts at:', hex(p))
# Print the first few entries
for i in range(10):
    entry = p + i * 0x18
    s_ptr, g_ptr, flags = struct.unpack('<QQQ', bin_data[entry:entry+0x18])
    end = bin_data.find(b'\x00', s_ptr)
    name = bin_data[s_ptr:end].decode('ascii', errors='ignore')
    print(f'[{i}] at 0x{entry:x}: name="{name}" g_ptr=0x{g_ptr:x} flags=0x{flags:x}')
