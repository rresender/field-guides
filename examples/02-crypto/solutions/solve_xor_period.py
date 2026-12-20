#!/usr/bin/env python3
"""Recover a repeating-key XOR file with no known plaintext, using two facts:

1. A repeating key makes the ciphertext repeat with the key's period wherever the
   plaintext repeats (zero padding, headers, whitespace).
2. In file formats full of NUL bytes (tar, PE, many binaries), the most common
   plaintext byte is 0x00, and 0x00 XOR k = k. The key shows up in the clear.

usage: solve_xor_period.py samples/report.tar.locked
"""
import collections
import hashlib
import io
import os
import sys
import tarfile


def period_scores(data: bytes, max_period: int = 64) -> dict:
    window = data[:65536]
    scores = {}
    for p in range(1, max_period + 1):
        n = len(window) - p
        scores[p] = sum(window[i] == window[i + p] for i in range(n)) / n
    return scores


def main() -> None:
    path = sys.argv[1]
    data = open(path, "rb").read()

    scores = period_scores(data)
    best = max(scores.values())
    # smallest period close to the best score (multiples of the period score just as well)
    period = min(p for p, s in scores.items() if s >= 0.9 * best)
    print(f"period: {period}  (match rate {scores[period]:.2%})")

    key = bytes(
        collections.Counter(data[j::period]).most_common(1)[0][0] for j in range(period)
    )
    print(f"key   : {key!r}")

    plain = bytes(b ^ key[i % period] for i, b in enumerate(data))

    # Proof 1: the format parses
    with tarfile.open(fileobj=io.BytesIO(plain)) as tar:
        print("tar   :", tar.getnames())

    # Proof 2: the hash matches the original
    out = path.removesuffix(".locked")
    with open(out, "wb") as f:
        f.write(plain)
    digest = hashlib.sha256(plain).hexdigest()
    expected = os.path.join(os.path.dirname(path), "expected.sha256")
    if os.path.exists(expected):
        ok = digest in open(expected).read()
        print("sha256:", digest, "MATCH" if ok else "MISMATCH")


if __name__ == "__main__":
    main()
