# Find the key, don't break the crypto

*Field guide 02. Distilled from 40+ hands-on reverse engineering and DFIR labs. No lab is
named and nothing from any lab appears here: every example is built from scratch in
[`examples/02-crypto`](../examples/02-crypto/).*

## The mental model

In analysis work you almost never break AES, ChaCha20 or RC4. What breaks is everything around
the cipher: where the key comes from, where it is stored, how it is derived, and how predictable
the plaintext is. So the job has two parts of very different size:

1. **Identify the algorithm.** This should take minutes.
2. **Follow the key's life**: birth, storage, use. This is where the time goes.

If you catch yourself reading the internals of a cipher for an hour, stop and go back to step 2.

## Step 1: identify the algorithm fast

**Imports and strings, before any disassembly**

| What you see | What it usually means |
|---|---|
| File I/O imports and no crypto library | Home-made crypto: XOR, a rand()-based keystream, a custom routine |
| `time` + `srand` + `rand` in something that encrypts | A reproducible keystream. Find the seed |
| `VirtualAlloc` + `VirtualProtect` in a small program | Code decrypted at runtime. Follow the xrefs of `VirtualAlloc` |
| `BCrypt*` / `CryptAcquireContext` / `CryptDecrypt` | Windows CNG/CryptoAPI. Breakpoint the call, read the key from the arguments |
| Rust binary: `strings \| grep -oE '\.cargo/registry/src/[^/]+/[^/]+'` | The dependency list, often naming the cipher crate |
| Go binary: `crypto/aes`, `crypto/cipher`, `golang.org/x/crypto/...` | The standard library names the algorithm |

**Constants and instructions**

| Signature | Algorithm |
|---|---|
| `"expand 32-byte k"` / `"expand 16-byte k"` | ChaCha20 or Salsa20 |
| Rotations 16, 12, 8, 7 | ChaCha20 |
| Rotations 7, 9, 13, 18 | Salsa20 |
| S-box starting `63 7c 77 7b` | AES (software) |
| `aesenc`, `aesdec`, `aesdeclast`, `aeskeygenassist` | AES-NI, even for non-standard round counts |
| A 256-step loop doing `S[i] = i`, then swaps | RC4 key schedule |
| `0x9E3779B9` | TEA / XTEA |
| `x << n \| x >> (8 - n)` | 8-bit rotate (ROL), common in home-made ciphers |

**Lengths**

| Clue | Likely |
|---|---|
| Key of 16/24/32 bytes, ciphertext a multiple of 16 | AES |
| 16 extra bytes in front of the data | AES-CBC with the IV prepended |
| Key of arbitrary length, ciphertext any length | RC4 or plain XOR |
| Multiples of 8, key of 8 or 24 bytes | DES / 3DES |
| Visible repeating pattern in the hex dump | Repeating-key XOR |

Shortcuts: CyberChef `Magic` for encoding chains (Base64, XOR, gzip), the FindCrypt plugin in
Ghidra, and `capa` for a first guess at capabilities.

## Step 2: follow the key

Check these five places, in this order:

1. **Hardcoded in the binary.** Strings, `.rodata`, and immediates: a `movabs` with printable
   bytes is a string in little-endian, so reverse the byte order to read it. Encryption with a
   hardcoded key is obfuscation, not protection.
2. **Stored next to the ciphertext.** A file header, a prepended IV, the first `fwrite`. Ask
   "where does every `fwrite` / `send` go, and what is in the buffer?"
3. **Derived from something predictable.** `time()` has one-second resolution, so one day is only
   86,400 seeds. Replay the *exact* PRNG of the target (glibc `rand()` through `ctypes`, not
   Python's `random`).
4. **Derived from input or environment.** A path, a hostname, a user name. Attack the derivation,
   which is usually a small search space, never the cipher. Malware calls this environmental
   keying (MITRE ATT&CK T1480.001).
5. **In memory.** In a process dump or a RAM image, search by **structure**, not by eye. If you
   know the layout (length field, then exactly that many printable bytes, then NUL), scan for that
   shape. It works for any length-prefixed secret.

If you recover source code (a C2 server, a script), read the crypto call carefully, including the
**defaults you don't see**: mode, padding, IV handling.

## Step 3: no key anywhere? Use the plaintext

Repeating-key XOR falls to known plaintext: `plaintext XOR ciphertext = key`.

- Pick the file with the **longest predictable start**: XML or HTML declarations beat PDF (`%PDF-1.`)
  beat PNG (8 fixed bytes, then `IHDR`) beat ZIP (`PK\x03\x04`).
- Better still, formats full of NUL bytes (tar, PE, disk images): `0x00 XOR k = k`, so the key
  appears in the clear. Combine that with the period (the ciphertext repeats with the key length)
  and you need no guess at all. See `solve_xor_period.py`.
- When the recovered key "breaks" at byte N, **doubt your plaintext guess first** (`'` vs `"`,
  `\r\n` vs `\n`), not the method. A repeating key lets you correct the guess.

## Step 4: prove it

A candidate is not the key until it decrypts. From strongest to weakest:

1. The SHA-256 of the recovered file matches a known value. Key, algorithm, offset and length are
   then all correct at once.
2. The output has valid structure: the format parses, or decrypted code starts with a real
   function prologue.
3. Your re-implementation produces output identical to the original program's.
4. One byte worked by hand, in binary, matches. Do this before trusting a script.

## What cost me hours

- **A string that looks like hex is not always hex.** A 32-character key was used as 32 ASCII
  bytes. Check the size the algorithm expects before converting.
- **Python `random` is not libc `rand()`.** Also, glibc and macOS libc produce different
  sequences: replay on the same libc family as the target.
- **Endianness.** `78 56 34 12` on disk is `0x12345678`. Use `struct.unpack("<I", ...)`.
- **Per-record encryption.** When each line or record is encrypted separately, decrypt record by
  record and strip Windows `\r` before Base64-decoding.
- **OpenSSL 3 hides old ciphers.** DES needs `-provider legacy -provider default`.
- **A truncated carve gives a wrong hash with no warning.** Check for lost segments before hashing
  a file carved from a capture.
- **CRT noise is not anti-debug.** `IsDebuggerPresent` and `QueryPerformanceCounter` come with
  every MSVC binary.
- **SIMD noise is not logic.** Hundreds of branch-free vector lines between two understood blocks
  are the compiler moving bytes.
- **`python3 -I` ignores user site-packages.** Install crypto libraries system-wide or in a venv
  when running analysis scripts isolated.

## Try it

```sh
cd examples/02-crypto
make lab          # builds two lockers, creates victim files, locks them, deletes the originals
```

Recover both `samples/*.locked` without reading the sources, then compare with
`samples/expected.sha256`. Reference solutions are in `solutions/`.

## Checklist

- [ ] Imports and strings read before opening a disassembler
- [ ] Algorithm named from constants, instructions or lengths
- [ ] All five key locations checked: binary, beside the ciphertext, predictable seed, derived, memory
- [ ] Known plaintext or NUL runs tried if no key was found
- [ ] Result proven by hash or structure, not by "looks right"
