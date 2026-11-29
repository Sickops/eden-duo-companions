import struct
sys_path = r'eden-duo-companions/tools/totk'
import sys; sys.path.insert(0, sys_path)
from find_mgr_xrefs import disasm_arm64

with open('totk_extracted/main_1.0.0.bin', 'rb') as f:
    data = f.read()

for pc in range(0x0f0d630, 0x0f0d660, 4):
    w = struct.unpack_from('<I', data, pc)[0]
    print(f'  0x{pc:07x}: 0x{w:08x} -> {disasm_arm64(w, pc)}')
