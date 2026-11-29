import struct

with open('totk_extracted/ActorInfo.byml', 'rb') as f:
    pass

# Read PouchPlayer.changeequipment.module.ainb
# We can read it using the helper from inspect_pouch_code.py
import inspect_pouch_code as ipc
with open(ipc.XCI_PATH, 'rb') as f:
    ainb_raw = ipc.read_file('AI/PouchPlayer.changeequipment.module.ainb')

print(f'AINB size: {len(ainb_raw)}')
# AINB header: 'AIB '
magic = ainb_raw[:4]
print('Magic:', magic)
# Print all text in ainb_raw
pos = 0
while pos < len(ainb_raw):
    s_end = ainb_raw.find(b'\x00', pos)
    if s_end != -1 and s_end - pos >= 3:
        try:
            s = ainb_raw[pos:s_end].decode('ascii')
            if all(c.isprintable() for c in s):
                print(f'  [0x{pos:04x}] {s}')
        except: pass
        pos = s_end + 1
    else:
        pos += 1
