import re
import struct

def mmh3(key_bytes, seed=0):
    length = len(key_bytes)
    nblocks = length // 4
    h1 = seed & 0xFFFFFFFF
    c1 = 0xCC9E2D51
    c2 = 0x1B873593
    for block_start in range(0, nblocks * 4, 4):
        k1 = struct.unpack_from('<I', key_bytes, block_start)[0]
        k1 = (k1 * c1) & 0xFFFFFFFF
        k1 = ((k1 << 15) | (k1 >> 17)) & 0xFFFFFFFF
        k1 = (k1 * c2) & 0xFFFFFFFF
        h1 ^= k1
        h1 = ((h1 << 13) | (h1 >> 19)) & 0xFFFFFFFF
        h1 = (h1 * 5 + 0xE6546B64) & 0xFFFFFFFF
    tail_index = nblocks * 4
    k1 = 0
    tail_size = length & 3
    if tail_size >= 3:
        k1 ^= key_bytes[tail_index + 2] << 16
    if tail_size >= 2:
        k1 ^= key_bytes[tail_index + 1] << 8
    if tail_size >= 1:
        k1 ^= key_bytes[tail_index]
        k1 = (k1 * c1) & 0xFFFFFFFF
        k1 = ((k1 << 15) | (k1 >> 17)) & 0xFFFFFFFF
        k1 = (k1 * c2) & 0xFFFFFFFF
        h1 ^= k1
    h1 ^= length
    h1 ^= h1 >> 16
    h1 = (h1 * 0x85EBCA6B) & 0xFFFFFFFF
    h1 ^= h1 >> 13
    h1 = (h1 * 0xC2B2AE35) & 0xFFFFFFFF
    h1 ^= h1 >> 16
    return h1

target_hashes = {
    0x94ce9bbf: 'IntArray[43]',
    0xc88d0a1e: 'IntArray[44]',
    0x632017b5: 'IntArray[45]',
    0x35ebdbb6: 'IntArray[46]',
    0x53b27d94: 'IntArray[47]',
    0xd6c79114: 'IntArray[48]',
    0x2cf18d2b: 'IntArray[51]',
    0x39f8615e: 'IntArray[62]',
    0x350ad90e: 'IntArray[68]',
    0xc66bfed5: 'IntArray[72]',
    0xb80e3dbb: 'IntArray[80]',
    0x0fe7698f: 'IntArray[581]'
}

with open('totk_extracted/main_1.0.0.bin', 'rb') as f:
    d = f.read()

found = {}
# Extract all printable ASCII strings
for m in re.finditer(rb'[A-Za-z0-9_.]{3,64}', d):
    s = m.group(0)
    h = mmh3(s)
    if h in target_hashes and h not in found:
        found[h] = s.decode('latin1')
        print(f"MATCH {target_hashes[h]} (0x{h:08x}): '{found[h]}'")

print(f"Found {len(found)} / {len(target_hashes)}")
