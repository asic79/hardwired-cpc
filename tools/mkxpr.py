"""Build a .xpr cartridge image (PicoGX, RASM's BUILDCPR EXTENDED layout):
up to 96 pages of 16K = three 512K blocks of 32 pages.  Layout and block
switch: konCePCja's docs/hardware/picogx.md section 6.  Page 0 of every
block is the page the CPU boots and switches blocks from, so the kernel goes
into pages 0, 32 and 64.  Every page is present in the file: a real PicoGX
serves stale memory for missing ones.

    mkxpr.py OUT.xpr KERNEL.bin N:FILE [N:FILE ...]   (FILE may span pages)
N+OFFSET:FILE fills a hole of page N (zeros so far; of one kernel copy, too).
"""
from __future__ import annotations
import struct
import sys

BLOCK = 0x4000


def pack(pages: list[bytes]) -> bytes:
    if len(pages) > 96:
        raise ValueError("an .xpr for the PicoGX holds at most 96 pages")
    body = bytearray(b"CXME") + b"NBBK" + struct.pack("<I", 2) + b"\x00\x20"
    for n, data in enumerate(pages):
        if len(data) > BLOCK:
            raise ValueError(f"page {n} is {len(data)} bytes")
        body += b"CX" + bytes((n >> 8, n & 255)) + struct.pack("<I", BLOCK)
        body += data + bytes(BLOCK - len(data))
    return b"RIFF" + struct.pack("<I", len(body)) + bytes(body)


def main(argv: list[str]) -> int:
    if len(argv) < 3:
        print(__doc__)
        return 2
    kernel = open(argv[2], "rb").read()
    if len(kernel) > 0x3FFC:
        raise ValueError("the kernel reaches the block switch at 0x3FFC")
    pages: dict[int, bytes] = {0: kernel, 32: kernel, 64: kernel}
    for arg in sorted(argv[3:], key=lambda a: "+" in a.partition(":")[0]):     # the fillers last
        n, _, path = arg.partition(":")
        data = open(path, "rb").read()
        if "+" in n:
            n, a = (int(v, 0) for v in n.split("+")); old = pages.get(n, b"").ljust(BLOCK, b"\0")
            if a + len(data) > BLOCK or any(old[a:a + len(data)]):
                raise ValueError(f"page {n} is not free there ({arg})")
            pages[n] = old[:a] + data + old[a + len(data):]
            continue
        p = int(n) - 1
        for i in range(0, len(data), BLOCK):
            p += 2 if (p + 1) % 32 == 0 and p + 1 else 1   # over the kernel's copies
            if p in pages:
                raise ValueError(f"page {p} is already taken ({arg})")
            pages[p] = data[i:i + BLOCK]
    top = max(pages) + 1
    with open(argv[1], "wb") as f:
        f.write(pack([pages.get(i, b"") for i in range(top)]))
    print(f"{argv[1]}: {top} pages, {len(pages)} used ({len(pages) * 16} of 1536 KB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
