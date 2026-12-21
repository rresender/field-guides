#!/usr/bin/env python3
"""Run transform() from an x86-64 or AArch64 ELF object on any host, with Unicorn.

Emulate, don't calculate: the CPU emulator gets rotation, wrap-around and
sign extension right for free. Rewriting the logic by hand is where bugs hide.

  python3 -m venv .venv && .venv/bin/pip install unicorn
  .venv/bin/python solutions/emulate.py mystery_x86_64.o 0x1337
  .venv/bin/python solutions/emulate.py mystery_aarch64.o 0x1337
"""
import struct
import sys

from unicorn import UC_ARCH_ARM64, UC_ARCH_X86, UC_MODE_64, UC_MODE_ARM, Uc
from unicorn.arm64_const import UC_ARM64_REG_LR, UC_ARM64_REG_SP, UC_ARM64_REG_W0, UC_ARM64_REG_X0
from unicorn.x86_const import UC_X86_REG_EAX, UC_X86_REG_EDI, UC_X86_REG_RSP

CODE, STACK, RET = 0x10000, 0x80000, 0xDEAD0000  # RET: fake return address, stop there


def text_section(path: str) -> tuple:
    """Return (e_machine, .text bytes) from a 64-bit little-endian ELF, no dependencies."""
    data = open(path, "rb").read()
    if data[:4] != b"\x7fELF" or data[4] != 2:
        sys.exit("not a 64-bit ELF")
    machine = struct.unpack_from("<H", data, 0x12)[0]
    shoff, = struct.unpack_from("<Q", data, 0x28)
    shentsize, shnum, shstrndx = struct.unpack_from("<HHH", data, 0x3A)

    def section(i):
        # sh_name, sh_type, sh_flags, sh_addr, sh_offset, sh_size
        return struct.unpack_from("<IIQQQQ", data, shoff + i * shentsize)

    names_off = section(shstrndx)[4]
    for i in range(shnum):
        name_idx, _, _, _, off, size = section(i)
        name = data[names_off + name_idx:].split(b"\0", 1)[0]
        if name == b".text":
            return machine, data[off:off + size]
    sys.exit(".text not found")


def run(path: str, arg: int) -> int:
    machine, code = text_section(path)
    if machine == 62:  # EM_X86_64
        uc = Uc(UC_ARCH_X86, UC_MODE_64)
        arg_reg, ret_reg = UC_X86_REG_EDI, UC_X86_REG_EAX
    elif machine == 183:  # EM_AARCH64
        uc = Uc(UC_ARCH_ARM64, UC_MODE_ARM)
        arg_reg, ret_reg = UC_ARM64_REG_X0, UC_ARM64_REG_W0
    else:
        sys.exit(f"unsupported e_machine {machine}")

    uc.mem_map(CODE, 0x10000)
    uc.mem_map(STACK, 0x10000)
    uc.mem_map(RET, 0x1000)
    uc.mem_write(CODE, code)
    sp = STACK + 0x8000

    if machine == 62:
        sp -= 8
        uc.mem_write(sp, struct.pack("<Q", RET))  # `ret` pops this
        uc.reg_write(UC_X86_REG_RSP, sp)
    else:
        uc.reg_write(UC_ARM64_REG_SP, sp)
        uc.reg_write(UC_ARM64_REG_LR, RET)  # `ret` jumps to LR

    uc.reg_write(arg_reg, arg)
    uc.emu_start(CODE, RET)  # transform() is the first (only) function in .text
    return uc.reg_read(ret_reg) & 0xFFFFFFFF


def main() -> None:
    path = sys.argv[1]
    arg = int(sys.argv[2], 0) if len(sys.argv) > 2 else 0x1337
    arch = {62: "x86-64 ", 183: "aarch64"}[text_section(path)[0]]
    print(f"{arch} transform(0x{arg:x}) = 0x{run(path, arg):08x}")


if __name__ == "__main__":
    main()
