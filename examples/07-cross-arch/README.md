# Example 07: one function, two CPUs, any host

Companion to [guide 07](../../guides/07-cross-arch-on-apple-silicon.md).

```sh
make LLVM=/opt/homebrew/opt/llvm/bin/          # macOS (Homebrew LLVM); plain `make` on Linux
make LLVM=/opt/homebrew/opt/llvm/bin/ disasm
```

**Exercise:** find `transform(0x1337)` on both architectures, from the objects alone. Don't read
`mystery.c` past its header and don't port the logic to Python by hand.

**Proof:** `make LLVM=/opt/homebrew/opt/llvm/bin/ ref` runs the C natively. Your two emulated
answers and the native one must match. Also try `0x0`, `0xffffffff` and `0x80000000`.

**Reference solution:** `solutions/emulate.py` (needs `pip install unicorn` in a venv).
