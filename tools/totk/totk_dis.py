import sys
from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM
data = open("totk_extracted/main_1.0.0.bin", "rb").read()
md = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
a = int(sys.argv[1], 16); n = int(sys.argv[2])
for ins in md.disasm(data[a:a + n * 4], a):
    print(f"  {ins.address:#09x}: {ins.mnemonic:7s} {ins.op_str}")
