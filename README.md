# field-guides

Practical guides to reverse engineering, malware analysis and DFIR methods, distilled from 40+
hands-on labs. Each guide is a method, not a walkthrough: no lab is named, no lab artifact is
reproduced, and every example is built from scratch so you can run it yourself.

## Guides

| # | Guide | Status |
|---|---|---|
| 01 | The first 15 minutes with an unknown binary | planned |
| 02 | [Find the key, don't break the crypto](guides/02-find-the-key.md) | draft |
| 03 | Peeling dropper chains, one layer at a time | planned |
| 04 | Windows timelines: what each artifact proves | planned |
| 05 | Memory forensics, from process to artifact | planned |
| 06 | Linux, rootkits and supply chain | planned |
| 07 | [Reversing x86 and ARM binaries on an Apple Silicon Mac](guides/07-cross-arch-on-apple-silicon.md) | draft |

## Format

Every guide has the same parts: the mental model, a decision checklist, commands, **what cost me
hours**, and a synthetic example under `examples/`.

## Safety

Examples are harmless toys written for teaching. No real malware is stored here, only methods.
