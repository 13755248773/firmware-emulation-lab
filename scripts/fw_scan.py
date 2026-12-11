#!/usr/bin/env python3
"""Scan a firmware image for container signatures and entropy regions.

This is a triage tool, not an extractor. It reports candidate offsets and suggests
extraction paths so you can choose the right tool for the target's own format.

Usage:
    python3 scripts/fw_scan.py firmware.bin [--json] [--block-size 4096]
"""
import argparse
import hashlib
import json
import math
import os
import sys

SIGNATURES = [
    ("gzip", b"\x1f\x8b\x08"),
    ("xz", b"\xfd7zXZ\x00"),
    ("zstd", b"\x28\xb5\x2f\xfd"),
    ("lz4-legacy", b"\x02\x21\x4c\x18"),
    ("lz4-frame", b"\x04\x22\x4d\x18"),
    ("squashfs-le", b"hsqs"),
    ("squashfs-be", b"sqsh"),
    ("cpio-newc", b"070701"),
    ("cpio-crc", b"070702"),
    ("cpio-odc", b"070707"),
    ("ubi", b"UBI#"),
    ("uimage", b"\x27\x05\x19\x56"),
    ("elf", b"\x7fELF"),
    ("pe", b"MZ"),
    ("macho-64", b"\xcf\xfa\xed\xfe"),
    ("macho-32", b"\xce\xfa\xed\xfe"),
    ("zip", b"PK\x03\x04"),
    ("7z", b"7z\xbc\xaf\x27\x1c"),
    ("cramfs", b"\x45\x3d\xcd\x28"),
    ("fdt", b"\xd0\x0d\xfe\xed"),
    ("tar-ustar", b"ustar"),
]

MAX_OFFSETS = 8


def entropy(block):
    if not block:
        return 0.0
    counts = [0] * 256
    for b in block:
        counts[b] += 1
    n = len(block)
    return -sum((c / n) * math.log2(c / n) for c in counts if c)


def find_signatures(data):
    out = {}
    for name, sig in SIGNATURES:
        offsets = []
        start = 0
        while len(offsets) < MAX_OFFSETS:
            idx = data.find(sig, start)
            if idx < 0:
                break
            offsets.append(idx)
            start = idx + 1
        if offsets:
            out[name] = offsets
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("image")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--block-size", type=int, default=4096)
    args = ap.parse_args()

    path = args.image
    if not os.path.isfile(path):
        print("not a file: %s" % path, file=sys.stderr)
        return 2
    data = open(path, "rb").read()
    sigs = find_signatures(data)
    size = len(data)
    sha = hashlib.sha256(data).hexdigest()

    blocks = []
    for off in range(0, size, args.block_size):
        block = data[off:off + args.block_size]
        blocks.append((off, round(entropy(block), 3), len(block)))

    high = [b for b in blocks if b[1] >= 7.2]
    low = [b for b in blocks if b[1] <= 1.0]

    result = {
        "file": os.path.abspath(path),
        "size": size,
        "sha256": sha,
        "signatures": sigs,
        "entropy": {
            "block_size": args.block_size,
            "blocks": len(blocks),
            "high_entropy_blocks": high[:20],
            "low_entropy_blocks": low[:20],
            "high_count": len(high),
            "low_count": len(low),
        },
    }

    if args.json:
        print(json.dumps(result, indent=2))
        return 0

    print("file      : %s" % result["file"])
    print("size      : %d" % size)
    print("sha256    : %s" % sha)
    print("blocks    : %d x %d bytes" % (len(blocks), args.block_size))
    print("entropy   : high=%d low=%d" % (len(high), len(low)))
    if sigs:
        print("signatures:")
        for name, offsets in sigs.items():
            print("  %-14s %s" % (name, ", ".join("0x%x" % o for o in offsets)))
    else:
        print("signatures: none recognized (vendor container? encrypted? try entropy map)")

    print("suggested next steps:")
    if any(k.startswith("squashfs") for k in sigs):
        print("  - unsquashfs -d out/rootfs <squashfs offset or extracted image>")
    if any(k.startswith("cpio") for k in sigs):
        print("  - extract the surrounding archive, then: cpio -idm < initramfs.cpio")
    if "gzip" in sigs or "xz" in sigs or "zstd" in sigs or "lz4-legacy" in sigs:
        print("  - decompress the matching stream (gzip/xz/zstd/lz4), then rescan")
    if "ubi" in sigs:
        print("  - use ubireader/ubinize to list/extract UBI volumes")
    print("  - prefer the vendor's own unpacker if the image ships one")
    return 0


if __name__ == "__main__":
    sys.exit(main())
