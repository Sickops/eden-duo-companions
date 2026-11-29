import struct, re

def murmur3_32(key_bytes, seed=0):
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

targets = {
    0x4369807a: 'BoolArray 533',
    0x95328ec8: 'BoolArray 534',
    0xb80e3dbb: 'IntArray 80',
    0x4fa64128: 'BoolArray 521',
    0x6dd16f26: 'BoolArray 522',
    0x2cf18d2b: 'IntArray 51',
    0xdd7525ff: 'BoolArray 528',
    0x09ebd0e6: 'BoolArray 529',
    0x6a7d536b: 'BoolArray 519'
}

prefixes = ['', 'Pouch.', 'Pouch', 'Equip.', 'Equip', 'Item.', 'Player.', 'PlayerStatus.', 'Inventory.', 'Weapon.', 'Bow.', 'Shield.', 'Armor.']
words = [
    'Weapon', 'Bow', 'Shield', 'Armor', 'Equip', 'Equipped', 'EquipItem', 'EquipSlot',
    'WeaponEquip', 'BowEquip', 'ShieldEquip', 'HeadArmor', 'UpperArmor', 'LowerArmor',
    'EquipIndex', 'EquipSlotIndex', 'IsEquip', 'IsEquipped', 'WeaponIndex', 'BowIndex', 'ShieldIndex',
    'PouchWeapon', 'PouchBow', 'PouchShield', 'PouchArmor',
    'WeaponEquipIndex', 'BowEquipIndex', 'ShieldEquipIndex',
    'EquipWeapon', 'EquipBow', 'EquipShield', 'EquipHead', 'EquipUpper', 'EquipLower',
    'IsEquipWeapon', 'IsEquipBow', 'IsEquipShield',
    'Weapon_Equip', 'Bow_Equip', 'Shield_Equip', 'Armor_Equip'
]

for p in prefixes:
    for w in words:
        for s in [f'{p}{w}', f'{p}{w}Index', f'{p}{w}Slot', f'{p}{w}Flag', f'{p}Is{w}']:
            h = murmur3_32(s.encode('utf-8'))
            if h in targets:
                print(f'MATCH {targets[h]} (0x{h:08x}): "{s}"')
