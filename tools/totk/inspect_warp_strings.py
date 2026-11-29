import struct, re

with open('totk_extracted/main_1.0.0.bin', 'rb') as f:
    bin_data = f.read()

# Let's search for strings containing Warp
pattern = re.compile(b'[A-Za-z0-9_]*Warp[A-Za-z0-9_]*')
warp_strings = set()
for m in pattern.finditer(bin_data):
    s = m.group(0)
    if len(s) >= 4:
        warp_strings.add(s)

print(f'Found {len(warp_strings)} Warp strings')
for s in sorted(warp_strings):
    if any(k in s.lower() for k in [b'request', b'exec', b'start', b'play', b'mgr', b'to', b'teleport', b'map']):
        print('  ', s.decode('latin1'))
