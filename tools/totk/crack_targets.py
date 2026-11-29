import os, re, sys
sys_path = r'eden-duo-companions/tools/totk'
sys.path.insert(0, sys_path)
from test_equip_hashes import murmur3_32

targets = {
    0x7b2b5333: 'Weapon',
    0xc10af0d8: 'Head',
    0xecdef5f9: 'Upper',
    0x26a351cd: 'Lower',
    0x1b39e32f: 'String64[29]',
    0x1d6189da: 'String64[30]',
    0xa242ccc2: 'String64[31]',
    0xee27bf71: 'String64[32]',
    0x51a20c78: 'String64[33]',
    0xcae23f81: 'String64[34]',
    0x7620eaf1: 'String64[35]',
    0xdaa74f5d: 'String64[36]',
    0x770131f9: 'String64[37]',
    0x1df63e75: 'String64[38]',
    0xc036f3bb: 'String64[39]',
    0x5db6834a: 'String64[40]',
    0x1f580889: 'String64[41]',
    0x58e02405: 'String64[42]',
}

# Scan main_1.0.0.bin for all strings
with open('totk_extracted/main_1.0.0.bin', 'rb') as f:
    bin_data = f.read()

found = {}
for m in re.finditer(rb'[A-Za-z0-9_.:/]{3,64}', bin_data):
    s = m.group(0)
    h = murmur3_32(s)
    if h in targets:
        found[h] = s.decode('latin1')
        print(f"MATCH 0x{h:08x}: {targets[h]} == '{found[h]}'")

for h in targets:
    if h not in found:
        print(f"UNRESOLVED: 0x{h:08x} ({targets[h]})")
