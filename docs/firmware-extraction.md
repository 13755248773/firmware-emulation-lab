# Firmware extraction

## 1. Identify before extracting

Start with the artifact, not the tool:

```bash
python3 scripts/fw_scan.py firmware.bin
sha256sum firmware.bin
```

`fw_scan.py` reports magic signatures, candidate offsets, and high-entropy regions. It does not
extract; it tells you which extraction path is plausible.

Common containers:

| Family | Signatures / hints | Tools |
|---|---|---|
| gzip/xz/zstd/lz4 | `1f 8b`, `fd 37 7a 58 5a`, `28 b5 2f fd`, `04 22 4d 18` | `gzip`, `xz`, `zstd`, `lz4` |
| cpio | `070701`, `070702`, `070707` | `cpio -idm` |
| SquashFS | `hsqs`/`sqsh` | `unsquashfs` |
| UBI/UBIFS | `UBI#`, `UBI!` | `ubireader`, `ubinize` |
| JFFS2 | `85 19`, `19 85` | `jefferson`, `mkfs.jffs2` |
| TRX/uImage/FIT | vendor headers, `27 05 19 56` | vendor tools, `dumpimage` |
| ZIP/7z/TAR | standard signatures | `7z`, `tar` |
| vendor container | opaque header, encrypted body | vendor unpacker, known crypto, published research |

High entropy alone does not prove encryption; it can be compressed data. Check for a decompressor
or a vendor tool before assuming crypto.

## 2. Prefer the vendor's own unpacker

If the firmware ships an unpacker (common in vendor rootfs or update tools), run it with the
vendor's own libraries. For a foreign architecture:

```bash
scripts/qemu_user.sh <VENDOR_ROOTFS> <VENDOR_UNPACKER> -i firmware.bin -o out/
```

Record the vendor tool's hash and the exact command line. A vendor tool is target-specific
provenance; do not claim a generic extractor did the work.

## 3. Safe extraction

```bash
scripts/fw_extract.sh firmware.bin extracted/
```

The wrapper:

- refuses to write into an existing non-empty directory unless explicitly allowed;
- prefers `unblob` when available, then `binwalk -e`, then format-specific tools;
- prints every command it runs;
- leaves the original image untouched.

After extraction, find the root filesystem and the native binary:

```bash
find extracted -maxdepth 4 -type f \( -name 'busybox' -o -name '*.so' -o -perm -111 \) | head
file extracted/**/usr/sbin/* 2>/dev/null
```

## 4. Verify identity

Record, for every artifact:

- original firmware name, size, SHA-256;
- unpacker/tool and version;
- rootfs path and size;
- native binary path, size, SHA-256, ELF class, architecture, load address, stripped/not;
- vendor QEMU/loader path and hash, if present.

Addresses and padding are only reusable when the native binary hash matches a validated entry.

## 5. Rootfs and runtime dependencies

- The guest binary may need the vendor's glibc/uClibc, plugins, fonts, or config files.
- The vendor QEMU may need its own `-L` data directory (BIOS/ROM/DTB) and libraries.
- Keep the rootfs read-only for analysis; write only to a scratch copy or a chroot overlay.
- Do not copy another target's rootfs to fill a missing library; extract the target's own.

## 6. Encrypted or vendor-specific containers

- Use only public tools and authorized keys/procedures.
- Document the decryption step and its provenance; do not publish keys or customer data.
- If the tool is a foreign-architecture binary, run it under user-mode emulation with its own
  rootfs.
- If the container cannot be opened with available authorization, stop; do not guess.

## 7. Extraction checklist

- [ ] Firmware SHA-256 recorded.
- [ ] Container family identified (signature + entropy + tool).
- [ ] Vendor unpacker used if available; command line/tool hash recorded.
- [ ] Rootfs extracted to a new directory; original untouched.
- [ ] Native binary identified; hash/arch/load address recorded.
- [ ] Vendor runtime (QEMU/loader/DTB) identified and hashed.
- [ ] No dependency on another target's rootfs or runtime.
- [ ] Any encryption/keys handled within authorization and not published.
