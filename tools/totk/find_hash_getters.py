"""Find which getter function the game calls for a given hash constant
(movz wN,#lo ; ... movk wN,#hi,lsl#16 ; ... bl TARGET)."""
import struct, collections, sys
sys.path.insert(0, r"eden-duo-companions/tools/totk")
from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM

data = open("totk_extracted/main_1.0.0.bin", "rb").read()
words = struct.unpack(f"<{len(data)//4}I", data[: len(data) // 4 * 4])
md = Cs(CS_ARCH_ARM64, CS_MODE_ARM)

HASHES = {
    "S64A Actor field 0x25efa387": 0x25efa387,
    "Life field 0x0355c603": 0x0355c603,
    "Stock field 0x22344481": 0x22344481,
    "Ability 0xf6e7eacd": 0xf6e7eacd,
    "Stamina 0x6eecea3a": 0x6eecea3a,
    "Life int 0x31ab5580": 0x31ab5580,
    "equip idx 0x90b81999": 0x90b81999,
}

def find(hv):
    lo, hi = hv & 0xFFFF, hv >> 16
    tg = collections.Counter()
    sites = []
    for i, w in enumerate(words):
        if (w & 0xFFE00000) == 0x52800000 and ((w >> 5) & 0xFFFF) == lo:
            rd = w & 0x1F
            for j in range(i + 1, min(i + 10, len(words))):
                w2 = words[j]
                if (w2 & 0xFFE00000) == 0x72A00000 and ((w2 >> 5) & 0xFFFF) == hi and (w2 & 0x1F) == rd:
                    for k in range(j + 1, min(j + 16, len(words))):
                        w3 = words[k]
                        if (w3 & 0xFC000000) == 0x94000000:
                            imm = w3 & 0x03FFFFFF
                            if imm & 0x02000000:
                                imm -= 0x04000000
                            tg[k * 4 + imm * 4] += 1
                            sites.append(i * 4)
                            break
                    break
    return tg, sites

for name, hv in HASHES.items():
    tg, sites = find(hv)
    print(f"== {name}: {len(sites)} sites; targets: " +
          ", ".join(f"{t:#x}x{c}" for t, c in tg.most_common(5)))
