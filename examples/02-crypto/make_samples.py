#!/usr/bin/env python3
"""Create the victim files in samples/ and record their SHA-256 for later verification."""
import hashlib
import io
import os
import tarfile

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "samples")


def make_tar(path: str) -> None:
    files = {
        "notes/todo.txt": b"rotate backup keys\npatch the VPN appliance\n",
        "notes/contacts.csv": b"name,team\nana,finance\nbruno,it\n",
    }
    with tarfile.open(path, "w", format=tarfile.USTAR_FORMAT) as tar:
        for name, body in files.items():
            info = tarfile.TarInfo(name)
            info.size = len(body)
            info.mtime = 1_700_000_000
            tar.addfile(info, io.BytesIO(body))


def make_pdf(path: str) -> None:
    body = (
        b"%PDF-1.4\n1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n"
        b"2 0 obj << /Type /Pages /Kids [] /Count 0 >> endobj\n"
        b"trailer << /Root 1 0 R >>\n%%EOF\n"
    )
    with open(path, "wb") as f:
        f.write(body)


def main() -> None:
    os.makedirs(OUT, exist_ok=True)
    targets = {"report.tar": make_tar, "invoice.pdf": make_pdf}
    sums = []
    for name, maker in targets.items():
        p = os.path.join(OUT, name)
        maker(p)
        with open(p, "rb") as f:
            sums.append(f"{hashlib.sha256(f.read()).hexdigest()}  {name}\n")
    with open(os.path.join(OUT, "expected.sha256"), "w") as f:
        f.writelines(sums)
    print("samples/ ready:", ", ".join(targets))


if __name__ == "__main__":
    main()
