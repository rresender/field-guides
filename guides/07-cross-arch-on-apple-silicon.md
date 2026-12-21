# Reversing x86 and ARM binaries on an Apple Silicon Mac

*Field guide 07. Distilled from 40+ hands-on reverse engineering and DFIR labs worked on an
M-series Mac. No lab is named and nothing from any lab appears here: the example in
[`examples/07-cross-arch`](../examples/07-cross-arch/) is built from scratch.*

## The mental model

**Reading code does not depend on your CPU. Running it does.**

Most analysis is reading: file headers, strings, imports, disassembly, data sections. All of that
works on an ARM Mac for any architecture, as long as you pick tools that understand the *target*
and not just the *host*. Running is the exception, and it comes in four sizes:

| You need to... | Use | Notes |
|---|---|---|
| **Read** x86 or ARM code | `llvm-objdump`, radare2, Ghidra, cross binutils | Host-independent. Always the first step |
| **Run a snippet** (one function, a blob, shellcode) | Unicorn | A CPU emulator library. No OS, no loader, any host |
| **Run one Linux process** | `qemu-x86_64` (user mode), Rosetta inside a Linux VM, or a real x86 Linux box | User-mode QEMU runs on Linux hosts, not on macOS itself |
| **Run a whole OS** | A VM (UTM, Parallels) or a real/cloud x86 machine | x86 Windows on ARM is emulated: fine for tools, unreliable for low-level runtime answers |

Climb that table only as far as the question needs. Most questions are answered on the first row.

## Step 1: identify the architecture

```sh
file sample                       # ELF/PE/Mach-O, 32/64-bit, machine
llvm-readelf -h sample            # e_machine: X86-64 (62), AArch64 (183), ARM (40)
```

For a raw blob with no header (shellcode, a dumped region, a payload from the network), recognise
it by eye:

| Pattern in the hex | Likely |
|---|---|
| `55 48 89 e5`, many `48`/`4c` prefixes, `c3` | x86-64 (function prologue, REX prefixes, `ret`) |
| Every 4th byte starts with `e` (`e0`–`ef`) | 32-bit ARM, little-endian, condition "always" |
| Fixed 4-byte words, `c0 03 5f d6` | AArch64 (`ret`) |
| `fd 7b bf a9` near the start of functions | AArch64 (`stp x29, x30, [sp, #-16]!`) |

Confirm by disassembling a few bytes as each candidate (`rasm2 -a x86 -b 64 -d <hex>`, then `-a arm`):
the right one produces sensible code, the wrong ones produce noise.

## Step 2: read it with a tool that knows the target

| Tool | Why it works on an ARM host |
|---|---|
| `llvm-objdump` (Homebrew `llvm`) | One binary, every LLVM target. `-M intel` for Intel syntax |
| radare2 | Multi-architecture by design |
| Ghidra | Processor modules for everything common |
| `x86_64-linux-gnu-objdump` (Linux VM) | From `binutils-x86-64-linux-gnu`, or `binutils-multiarch` for all targets |

The same C does not look the same on two CPUs. In the example, one line becomes `rol`, `xor`, `sar`
and `add` on x86-64, and the rotate folds into a single `eor ..., ror #27` on AArch64. Read the
**semantics**, not the instruction count.

## Step 3: run only what you must

**A snippet: emulate, don't calculate.** If you need the output of a function, run its exact bytes
in Unicorn instead of rewriting the logic in Python. The emulator gets rotations, wrap-around,
carries and sign extension right for free. Hand-ported code is where the bugs hide (Python's
integers don't wrap at 32 bits, and its `>>` doesn't know your type was signed). Setup per call:
map the code, map a stack, put the argument in the ABI register (`edi` on x86-64 System V, `x0` on
AArch64), point the return address at a fake address, and stop the emulation there.

**One Linux process.** Inside an ARM Linux VM:

```sh
qemu-x86_64 ./static_binary
qemu-x86_64 -L /usr/x86_64-linux-gnu ./dynamic_binary   # needs libc6-amd64-cross
qemu-x86_64 -g 1234 ./binary &  gdb-multiarch ./binary   # then: target remote :1234
```

Static binaries are painless; dynamic ones need an x86 sysroot (`-L`). User-mode QEMU delivers
signals to the guest's handlers like a real kernel. If you already have an x86 Linux box (a cloud
dev environment, a spare PC), use it: native beats emulated.

**A whole OS.** Windows 11 for ARM runs x64 programs through emulation, which is fine for most
analysis tools. For answers that only exist at runtime (stack addresses, decrypted buffers in
memory, exact timing), use a real x86-64 Windows machine. Compatibility layers like Wine give
different addresses than real Windows.

**Malware rule:** emulation is not isolation. Untrusted code runs only in a disposable VM with the
network off, never in a container or user-mode emulator on your own host.

## What cost me hours

- **`objdump: can't disassemble for architecture UNKNOWN!`** The distro `objdump` on an ARM VM only
  knows ARM. Install the cross binutils, or use radare2 or `llvm-objdump`.
- **`Exec format error`** is not a broken file. It's the wrong CPU. Stay static, or move to a
  row further down the table.
- **Looking for `qemu-x86_64` on macOS.** Homebrew's QEMU ships full-system emulators only.
  User-mode emulation needs a Linux (or BSD) host.
- **Dynamic binaries under QEMU** fail until you point `-L` at an x86-64 sysroot.
- **radare2 output breaks `grep`.** Colour codes and UTF-8 box drawing sit between tokens:
  `-e scr.color=0 -e scr.utf8=false`, and `2>/dev/null` for the `INFO:` lines.
- **Symbol names don't resolve in r2.** Rust and C++ names stay mangled there; `nm -C` shows the
  demangled one. Seek by address instead.
- **Jump targets named after the wrong symbol** in a relocatable object (`.o`, `.ko`): apply
  relocations (`-e bin.relocs.apply=true`) or compute `next_instruction + displacement` by hand.
- **`aes` in `/proc/cpuinfo` on AArch64 is not AES-NI.** It's the ARMv8 crypto extension. It does
  nothing for x86 code.
- **`pip install` refused (`externally-managed-environment`).** Use a venv. And remember
  `python3 -I` ignores user site-packages.

## Try it

```sh
cd examples/07-cross-arch
make LLVM=/opt/homebrew/opt/llvm/bin/        # x86-64 and AArch64 ELF objects, from a Mac
make LLVM=/opt/homebrew/opt/llvm/bin/ disasm # read both
```

Without reading `mystery.c` or porting the logic by hand, find what `transform(0x1337)` returns on
**both** architectures. Then prove it with `make ... ref`, which runs the same C natively. A
reference emulator is in `solutions/emulate.py`.

## Checklist

- [ ] Architecture identified from the header, or from byte patterns for a raw blob
- [ ] Disassembler chosen for the target, not the host
- [ ] Question answered at the lowest row possible: read → snippet → process → OS
- [ ] Behaviour taken from the exact bytes (emulated), not from a hand port
- [ ] Untrusted code only ever executed in a disposable, offline VM
