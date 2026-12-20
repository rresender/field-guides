#!/usr/bin/env python3
"""Recover a file encrypted with a time-seeded libc rand() keystream.

The seed was never stored, but it was the encryption time, and the file's mtime
records roughly when it was written. One day is only 86,400 candidate seeds.
For each one, regenerate the first keystream bytes and test them against the
format's magic (%PDF-). Use the platform's own libc rand(), not Python's random.

Run it on the same OS family the locker was built on (glibc on Linux, libSystem on
macOS): the two rand() implementations produce different sequences.

usage: solve_seed.py samples/invoice.pdf.locked
"""
import ctypes
import ctypes.util
import hashlib
import os
import sys

MAGIC = b"%PDF-"
libc = ctypes.CDLL(ctypes.util.find_library("c"))


def keystream(seed: int, n: int) -> bytes:
    libc.srand(ctypes.c_uint(seed))
    return bytes((libc.rand() >> 8) & 0xFF for _ in range(n))


def main() -> None:
    path = sys.argv[1]
    data = open(path, "rb").read()
    mtime = int(os.stat(path).st_mtime)

    # search outward from mtime: encryption time is almost always just before it
    for seed in range(mtime + 60, mtime - 86_400, -1):
        if bytes(c ^ k for c, k in zip(data, keystream(seed, len(MAGIC)))) == MAGIC:
            break
    else:
        sys.exit("no seed found in the window; widen it or check the magic")
    print(f"seed  : {seed}  ({mtime - seed}s before mtime)")

    plain = bytes(c ^ k for c, k in zip(data, keystream(seed, len(data))))
    out = path.removesuffix(".locked")
    with open(out, "wb") as f:
        f.write(plain)
    print("head  :", plain[:40])

    digest = hashlib.sha256(plain).hexdigest()
    expected = os.path.join(os.path.dirname(path), "expected.sha256")
    if os.path.exists(expected):
        ok = digest in open(expected).read()
        print("sha256:", digest, "MATCH" if ok else "MISMATCH")


if __name__ == "__main__":
    main()
