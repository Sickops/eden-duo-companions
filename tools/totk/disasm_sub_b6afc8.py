import struct
sys_path = r'eden-duo-companions/tools/totk'
import sys; sys.path.insert(0, sys_path)
from find_mgr_xrefs import disasm_arm64

with open('totk_extracted/main_1.0.0.bin', 'rb') as f:
    bin_data = f.read()

pc = 0x0b6afc8
print(f"=== PC=0x{pc:07x} ===")
for k in range(0, 30):
    p = pc + k * 4
    w = struct.unpack('<I', bin_data[p:p+4])[0]
    print(f"  0x{p:07x}: {disasm_arm64(w, p)}")
