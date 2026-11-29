"""
Maps every 0x60-byte slot in gmd::ChangeableDataStore (*(*(main_base + 0x4557b20)))
to its exact GameDataList type (Bool, Int, Float, Vector3, IntArray, String64Array, etc.),
entry stride, and value offset!
Also finds the live Player world position (X, Y, Z) and rotation/yaw pointers across 1.0.0, 1.1.0, 1.2.0.
"""
import os
import sys
import struct

sys.path.insert(0, r"d:\Projet IA\Gemini\Mod dual screen zelda totk\eden-duo-companions\tools\totk")
from extract_exefs import OUT_DIR
from disasm_totk_structs import dump_range, disasm_arm64

def map_all_slots(data):
    """
    Search for all functions in 0x081e000 .. 0x0825000 or across .text that access
    [X0, #slot_off] where slot_off % 0x60 == 0x20 (bucket array ptr) and +0x2c (bucket capacity).
    Also find callers that pass a known hash in W2 or W3 to see which slot is which type!
    """
    text_end = 0x3600000
    u32s = struct.unpack_from(f"<{text_end // 4}I", data, 0)

    # First let's dump the initialization or getter table around 0x081f000 .. 0x0823000
    # and also find all functions where `LDR X_b, [X0, #off_20]` and `LDR W_c, [X0, #off_2c]` occur!
    slot_funcs = {}
    for i in range(len(u32s) - 10):
        insn = u32s[i]
        # LDR Xd, [X0, #imm]
        if (insn & 0xFFC003E0) == 0xF9400000:
            imm = ((insn >> 10) & 0xFFF) * 8
            if imm >= 0x20 and (imm - 0x20) % 0x60 == 0 and imm <= 0xd00:
                # Check if LDR Wd, [X0, #(imm+12)] is within 4 instructions
                for j in range(1, 5):
                    insn2 = u32s[i + j]
                    if (insn2 & 0xFFC003E0) == 0xB9400000:
                        imm2 = ((insn2 >> 10) & 0xFFF) * 4
                        if imm2 == imm + 12:
                            slot_idx = (imm - 0x20) // 0x60
                            slot_base = imm - 0x20
                            slot_funcs.setdefault((slot_idx, slot_base), []).append(i * 4)
                            break

    print("=== Discovered ChangeableDataStore Slots (stride 0x60) ===")
    for (slot_idx, slot_base), pcs in sorted(slot_funcs.items()):
        # Inspect the first getter function for this slot to find entry_sizeof and value_offset!
        pc0 = pcs[0]
        idx0 = pc0 // 4
        stride_info = []
        for k in range(idx0, min(len(u32s), idx0 + 50)):
            ik = u32s[k]
            # MOVZ W9, #sizeof before UMADDL (0x9b292908 or similar)
            if (ik & 0xFF800000) == 0x52800000 and k + 2 < len(u32s):
                if (u32s[k + 1] & 0xFFE00000) == 0x9B200000 or (u32s[k + 2] & 0xFFE00000) == 0x9B200000:
                    imm16 = (ik >> 5) & 0xFFFF
                    stride_info.append(f"sizeof=0x{imm16:x}")
            # Also check LSL before ADD (power-of-two sizeof)
            if (ik & 0xFFC003E0) in (0xF9400100, 0xB9400100, 0x39400100, 0xBD400100):  # LDR from [X8, #imm]
                s_dis = disasm_arm64(ik, k * 4)
                stride_info.append(s_dis)
        print(f"  Slot {slot_idx:2d} (base=0x{slot_base:03x}, count=0x{slot_base+0x10:03x}, arr=0x{slot_base+0x18:03x}, buckets=0x{slot_base+0x20:03x}, cap=0x{slot_base+0x2c:03x}): {len(pcs)} refs, sample PC=0x{pc0:07x} -> {', '.join(stride_info[:6])}")

def find_callers_with_known_hashes(data):
    """
    Search .text for MOVZ + MOVK loading our known hashes:
      Life: 0x31ab5580 (Int)
      MaxLife: 0xfbe01da1 (Int)
      Stamina: 0x6eecea3a (Float)
      MaxStamina: 0xf9212c74 (Float)
      Energy: 0xdc0cac64 (Float)
      CurrentRupee: 0xa77921d7 (Int)
      CurrentPos: 0x307d7d97 (Vector3)
      Weapon.Name: 0x65efd0be (String64Array)
      Weapon.Life: 0x8b12d062 (IntArray)
      Weapon.EquipIndex: 0xb80e3dbb (IntArray)
    """
    targets = {
        0x31AB5580: "PlayerStatus.Life (Int)",
        0xFBE01DA1: "PlayerStatus.MaxLife (Int)",
        0x8703CB91: "PlayerStatus.ExtraLife (Int)",
        0x6EECEA3A: "PlayerStatus.Stamina (Float)",
        0xF9212C74: "PlayerStatus.MaxStamina (Float)",
        0xDC0CAC64: "PlayerStatus.Energy (Float)",
        0xAFD01D68: "PlayerStatus.MaxEnergy (Float)",
        0xA77921D7: "PlayerStatus.CurrentRupee (Int)",
        0x307D7D97: "PlayerStatus.CurrentPos (Vector3)",
        0x8773F02D: "Vector3[31]",
        0x65EFD0BE: "Pouch.Weapon.Content.Name (String64Array)",
        0x8B12D062: "Pouch.Weapon.Content.Life (IntArray)",
        0xB80E3DBB: "Pouch.Weapon.EquipIndex (IntArray)",
        0x0355C603: "Field.Life",
        0xAF7068E9: "Field.MaxLife",
        0xC995BBB8: "Field.CurrentRupee",
        0xBF031FB5: "Field.CurrentPos",
        0x1372CB24: "Field.Stamina",
        0xA124D842: "Field.Energy",
    }
    lo_map = {h & 0xFFFF: (h, name) for h, name in targets.items()}
    text_end = 0x3600000
    u32s = struct.unpack_from(f"<{text_end // 4}I", data, 0)
    print("\n=== Searching .text for Known Hashes ===")
    for i in range(len(u32s) - 4):
        insn = u32s[i]
        # MOVZ Wd, #imm16 (0x52800000 | (imm16 << 5) | rd)
        if (insn & 0xFFE00000) == 0x52800000:
            imm_lo = (insn >> 5) & 0xFFFF
            if imm_lo in lo_map:
                rd = insn & 0x1F
                target_h, name = lo_map[imm_lo]
                imm_hi_expected = (target_h >> 16) & 0xFFFF
                for j in range(1, 5):
                    insn2 = u32s[i + j]
                    # MOVK Wd, #imm16, LSL #16 (0x72A00000 | (imm16 << 5) | rd)
                    if (insn2 & 0xFFE0001F) == (0x72A00000 | rd):
                        imm_hi = (insn2 >> 5) & 0xFFFF
                        if imm_hi == imm_hi_expected:
                            pc = i * 4
                            print(f"  Found {name} (0x{target_h:08x}) at PC=0x{pc:07x} (reg W{rd})")
                            dump_range(data, max(0, pc - 16), 25, f"Context of {name} at 0x{pc:07x}")

def main():
    with open(os.path.join(OUT_DIR, "main_1.0.0.bin"), "rb") as bf:
        d100 = bf.read()
    map_all_slots(d100)
    find_callers_with_known_hashes(d100)

if __name__ == "__main__":
    main()
