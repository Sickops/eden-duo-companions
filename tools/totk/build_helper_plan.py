#!/usr/bin/env python3
"""Assemble native/helper/totk/totk-hook.S and emit TotK 1.2.0 format-2 load plan JSON."""
import os
import json
import struct
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ASM_PATH = ROOT / "native" / "helper" / "totk" / "totk-hook.S"
OBJ_PATH = Path(os.environ.get("TEMP", str(ROOT / "native" / "helper" / "totk"))) / "totk-hook.o"
OUT_PLAN = ROOT / "packages" / "TearsOfTheKingdom" / "dualscreen" / "load-plans" / "6F32C68DD3BC7D77AA714B80E92A096A737CDA77000000000000000000000000.json"

CLANG = Path(r"C:\Users\Sick8\AppData\Local\Android\Sdk\ndk\28.2.13676358\toolchains\llvm\prebuilt\windows-x86_64\bin\clang.exe")

BUILD_ID = "6F32C68DD3BC7D77AA714B80E92A096A737CDA77000000000000000000000000"
# Verified NSO segments + bss_size for TotK 1.2.0 main
SEGMENTS = [
    {"location": 0, "size": 45132352},
    {"location": 45133824, "size": 23656420},
    {"location": 68792320, "size": 5006208},
]
BSS_SIZE = 765056

# ELF64 AArch64 relocation IDs
R_AARCH64_ADR_PREL_PG_HI21 = 275
R_AARCH64_ADD_ABS_LO12_NC = 277
R_AARCH64_LDST32_ABS_LO12_NC = 285
R_AARCH64_LDST64_ABS_LO12_NC = 286
R_AARCH64_JUMP26 = 282
R_AARCH64_CALL26 = 283

RELOC_KIND_MAP = {
    R_AARCH64_ADR_PREL_PG_HI21: "aarch64_adrp",
    R_AARCH64_ADD_ABS_LO12_NC: "aarch64_add_lo12",
    R_AARCH64_LDST32_ABS_LO12_NC: "aarch64_ldr32_lo12",
    R_AARCH64_LDST64_ABS_LO12_NC: "aarch64_ldr64_lo12",
    R_AARCH64_JUMP26: "aarch64_branch26",
    R_AARCH64_CALL26: "aarch64_branch26",
}

def parse_elf64_rela_text(elf_bytes: bytes):
    assert elf_bytes[:4] == b"\x7fELF", "not ELF"
    assert elf_bytes[4] == 2, "not ELF64"
    e_shoff = struct.unpack_from("<Q", elf_bytes, 40)[0]
    e_shentsize, e_shnum, e_shstrndx = struct.unpack_from("<HHH", elf_bytes, 58)
    sections = []
    for i in range(e_shnum):
        off = e_shoff + i * e_shentsize
        sh_name, sh_type, sh_flags, sh_addr, sh_offset, sh_size, sh_link, sh_info, sh_addralign, sh_entsize = struct.unpack_from(
            "<IIQQQQIIQQ", elf_bytes, off
        )
        sections.append({
            "idx": i, "name_off": sh_name, "type": sh_type, "flags": sh_flags,
            "offset": sh_offset, "size": sh_size, "link": sh_link, "info": sh_info, "entsize": sh_entsize,
        })
    shstr_off = sections[e_shstrndx]["offset"]
    def get_str(tbl_off, idx):
        end = elf_bytes.find(b"\x00", tbl_off + idx)
        return elf_bytes[tbl_off + idx : end].decode("utf-8", errors="ignore")
    for s in sections:
        s["name"] = get_str(shstr_off, s["name_off"])
    by_name = {s["name"]: s for s in sections}

    text_sec = by_name[".text"]
    text_bytes = elf_bytes[text_sec["offset"] : text_sec["offset"] + text_sec["size"]]

    symtab_sec = by_name[".symtab"]
    strtab_sec = sections[symtab_sec["link"]]
    syms = []
    for pos in range(0, symtab_sec["size"], symtab_sec["entsize"]):
        st_name, st_info, st_other, st_shndx, st_value, st_size = struct.unpack_from("<IBBHQQ", elf_bytes, symtab_sec["offset"] + pos)
        syms.append({
            "name": get_str(strtab_sec["offset"], st_name),
            "shndx": st_shndx,
            "value": st_value,
        })

    relocs = []
    rela_sec = by_name.get(".rela.text")
    if rela_sec:
        for pos in range(0, rela_sec["size"], rela_sec["entsize"]):
            r_offset, r_info, r_addend = struct.unpack_from("<QQq", elf_bytes, rela_sec["offset"] + pos)
            r_sym = r_info >> 32
            r_type = r_info & 0xFFFFFFFF
            if r_type not in RELOC_KIND_MAP:
                raise ValueError(f"Unsupported ELF relocation type {r_type} at text+0x{r_offset:x} ({syms[r_sym]['name']})")
            sym = syms[r_sym]
            sname = sym["name"]
            if sname == "totk_mailbox":
                target = "mailbox"
                addend = r_addend
            elif sname.startswith("totk_main_0x"):
                target = "main"
                addend = int(sname[len("totk_main_"):], 16) + r_addend
            elif sym["shndx"] == text_sec["idx"]:
                target = "code"
                addend = sym["value"] + r_addend
            else:
                raise ValueError(f"Unknown external symbol {sname!r} in totk-hook.S")
            relocs.append({
                "offset": int(r_offset),
                "target": target,
                "kind": RELOC_KIND_MAP[r_type],
                "addend": int(addend),
            })

    hook_sym = next((s for s in syms if s["name"] == "totk_hook"), None)
    if hook_sym is None or hook_sym["shndx"] != text_sec["idx"]:
        raise RuntimeError("totk_hook symbol not found in .text")
    return text_bytes, relocs, int(hook_sym["value"])

def main():
    cmd = [
        str(CLANG),
        "-target", "aarch64-none-elf",
        "-c", str(ASM_PATH),
        "-o", str(OBJ_PATH),
    ]
    subprocess.check_call(cmd)
    elf_bytes = OBJ_PATH.read_bytes()
    code_bytes, relocs, hook_entry = parse_elf64_rela_text(elf_bytes)
    assert len(code_bytes) % 4 == 0 and 0 < len(code_bytes) <= 4096, f"bad code size {len(code_bytes)}"

    # Verify expected word at 0x0C30720 (Scene/StageMgr main-thread calc ret) in main_1.2.0.bin if present
    main_bin = Path(r"D:\Projet IA\Gemini\Mod dual screen zelda totk\totk_extracted\main_1.2.0.bin")
    expected_word = b"\xc0\x03\x5f\xd6"  # RET
    if main_bin.is_file():
        with open(main_bin, "rb") as f:
            f.seek(0x0C30720)
            actual = f.read(4)
            assert actual == expected_word, f"Unexpected word at 0x0c30720: {actual.hex()}"

    plan = {
        "format": 2,
        "title_id": "0100F2C0115B6000",
        "module": "main",
        "build_id": BUILD_ID,
        "layout": {
            "segments": SEGMENTS,
            "bss_size": BSS_SIZE,
        },
        "mailbox_size": 4096,
        "mailbox_epoch_offset": 8,
        "guest_code": {
            "bytes": code_bytes.hex(),
            "relocations": relocs,
        },
        "patches": [
            {
                "offset": 0x0C30720,
                "expected": expected_word.hex(),
                "replacement": "00000014",  # b #0 (patched by aarch64_branch26 -> guest_code + hook_entry)
                "relocations": [
                    {
                        "offset": 0,
                        "target": "code",
                        "kind": "aarch64_branch26",
                        "addend": hook_entry,
                    }
                ],
            }
        ],
    }

    OUT_PLAN.parent.mkdir(parents=True, exist_ok=True)
    OUT_PLAN.write_text(json.dumps(plan, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {OUT_PLAN} (guest_code={len(code_bytes)} bytes, relocs={len(relocs)}, hook_entry=0x{hook_entry:x})")

if __name__ == "__main__":
    main()
