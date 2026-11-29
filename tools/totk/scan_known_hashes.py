import struct

targets = {
    0x31AB5580: "PlayerStatus.Life (Int)",
    0xFBE01DA1: "PlayerStatus.MaxLife (Int)",
    0x8703CB91: "PlayerStatus.ExtraLife (Int)",
    0x6EECEA3A: "PlayerStatus.Stamina (Float)",
    0xF9212C74: "PlayerStatus.MaxStamina (Float)",
    0xDC0CAC64: "PlayerStatus.Energy (Float)",
    0xAFD01D68: "PlayerStatus.MaxEnergy (Float)",
    0x1D31A0D0: "PlayerStatus.ExtraEnergy (Float)",
    0xA77921D7: "PlayerStatus.CurrentRupee (Int)",
    0x307D7D97: "PlayerStatus.CurrentPos (Vector3)",
    0x65EFD0BE: "Pouch.Weapon.Content.Name (String64Array)",
    0x8B12D062: "Pouch.Weapon.Content.Life (IntArray)",
    0xB80E3DBB: "Pouch.Weapon.EquipIndex (IntArray)",
    0x2CF18D2B: "Pouch.Bow.EquipIndex (IntArray)",
    0x94CE9BBF: "Pouch.Armor.EquipIndex (IntArray)",
    0x4369807A: "Pouch.Weapon.IsEquipped (BoolArray)",
}

lo_map = {h & 0xFFFF: (h, name) for h, name in targets.items()}

with open('totk_extracted/main_1.0.0.bin', 'rb') as f:
    data = f.read()

text_end = 0x3000000
u32s = struct.unpack_from(f"<{text_end // 4}I", data, 0)
print(f"Scanning {text_end // 4} instructions...")

for i in range(len(u32s) - 4):
    insn = u32s[i]
    # MOVZ Wd, #imm16 (0x52800000 | (imm16 << 5) | rd)
    if (insn & 0xFFE00000) == 0x52800000:
        imm_lo = (insn >> 5) & 0xFFFF
        if imm_lo in lo_map:
            rd = insn & 0x1F
            target_h, name = lo_map[imm_lo]
            imm_hi_expected = (target_h >> 16) & 0xFFFF
            # Check next instruction for MOVK Wd, #imm_hi, LSL #16
            next_insn = u32s[i + 1]
            if (next_insn & 0xFFE00000) == 0x72A00000:
                imm_hi = (next_insn >> 5) & 0xFFFF
                rd2 = next_insn & 0x1F
                if imm_hi == imm_hi_expected and rd2 == rd:
                    pc = i * 4
                    print(f"Match at PC=0x{pc:07x}: {name} (0x{target_h:08x}) in W{rd}")
                    # Print 6 insns after
                    for k in range(2, 8):
                        p2 = (i + k) * 4
                        print(f"   0x{p2:07x}: 0x{u32s[i+k]:08x}")
