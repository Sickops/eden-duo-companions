import struct

with open('totk_extracted/main_1.0.0.bin', 'rb') as f:
    bin_data = f.read()

sys_path = r'eden-duo-companions/tools/totk'
import sys; sys.path.insert(0, sys_path)
from find_mgr_xrefs import disasm_arm64

# Check after 0x1a71158 or 0x1a761f0 or 0x1d3b294 where X0 = PlayerActor
targets = [0x1a71158, 0x1a761f0, 0x1d3b294, 0x1a8e510, 0x0b90398, 0x0c891c4]
for pc in targets:
    print(f"=== PC=0x{pc:07x} ===")
    for k in range(0, 15):
        p = pc + k * 4
        w = struct.unpack('<I', bin_data[p:p+4])[0]
        print(f"  0x{p:07x}: {disasm_arm64(w, p)}")
