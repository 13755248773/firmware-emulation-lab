# Embedded Firmware Lab

**A vendor-neutral methodology and toolkit for extracting, emulating, and validating embedded firmware vulnerabilities in a two-layer QEMU lab.**

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.9%2B-blue.svg)](https://www.python.org/)
[![Docs](https://img.shields.io/badge/docs-included-informational.svg)](docs/)

> **Authorized use only.** Use this project only on devices you own or have explicit written
> permission to test. It is intended for security research, CTF labs, and defensive validation.
> The repository contains **no vendor firmware, keys, credentials, or target-specific exploit
> addresses**; the example profile is synthetic.

---

## Why this exists

Embedded firmware research usually fails for environmental reasons before it fails for
vulnerability reasons:

- The firmware is an opaque container (vendor encryption, multi-stage images, LZ4/cpio,
  SquashFS, UBI/JFFS2, vendor flash layouts).
- The interesting service is a native binary running under a **vendor QEMU** or a custom
  RTOS/loader, not under the host kernel.
- The guest exposes a console or serial channel, but the host-side command reader, network
  taps, checksums, and warm-up timing have to be reconstructed.
- A PoC that works on one build silently breaks on the next because addresses, padding,
  shellcode mode, or the runtime layout changed.

This repository distills a private, authorized research workflow into a **profile-driven,
vendor-neutral toolkit**. It does not ship a target-specific exploit; it gives you the lab,
the checklists, and the templates to build and validate one without fooling yourself.

---

## Architecture

```
┌──────────────────┐    SSH / local port forward    ┌─────────────────────────────────┐
│ Analyst host     │ ─────────────────────────────▶ │ Layer-1 Linux VM                │
│ (Kali, Ubuntu…)  │                                │  ├─ vendor QEMU / user-mode     │
│                  │                                │  ├─ bridge + tap devices        │
│                  │                                │  ├─ serial command bridge       │
│                  │                                │  └─ checksum / marker harness   │
└──────────────────┘                                └───────────────┬─────────────────┘
                                                                    │ QEMU devices
                                                    ┌───────────────▼─────────────────┐
                                                    │ Layer-2 guest firmware          │
                                                    │  native binary / RTOS / web     │
                                                    │  stack + vendor devices         │
                                                    └─────────────────────────────────┘
```

- **Layer 1** is a disposable Linux VM that runs the vendor runtime (QEMU, user-mode
  emulation, or a direct-kernel boot) and the host-side harness.
- **Layer 2** is the guest firmware itself: the native binary, its web/CGI stack, and the
  vendor devices it expects.
- **One guest at a time.** All lab guests usually share the same management IP; namespace
  bridges, taps, ports, and logs per target.

The two-layer split is deliberate: the guest is the target, while the layer-1 VM is the
harness. Evidence from the guest decides whether a PoC is valid; the harness only decides
what kind of shell or side effect you get after it fires.

---

## Features

- **Target profiles** (`templates/target.json`, `templates/profile.schema.json`) that capture
  artifacts, hashes, emulation mode, ports, PoC addresses, padding, shellcode mode, data-plane
  patches, and evidence expectations.
- **Extraction helpers**: firmware container scan (`fw_scan.py`) and a safe extraction wrapper
  (`fw_extract.sh`).
- **Runtime helpers**: vendor binary under user-mode emulation (`qemu_user.sh`), serial command
  bridge (`serial_bridge.py`), checksum fixer (`checksum_fix.py`).
- **Validation helpers**: raw HTTP marker probe (`marker_probe.py`), stable SSH port forward
  (`port_forward.sh`), profile validator (`validate_profile.py`).
- **Lab templates**: bridge/tap setup, inner QEMU launch, start/wait/patch/ready flow, GDB RSP
  patch stub, systemd unit.
- **Documentation**: extraction, address discovery, lab assembly, PoC validation,
  portability, troubleshooting, evidence/fidelity, publishing/redaction.
- **Agent-ready**: `SKILL.md` at the repository root; the repo can be copied into an agent
  skills directory and used as a vendor-neutral skill.

---

## Quick start

```bash
git clone https://github.com/<your-org>/firmware-emulation-lab.git
cd firmware-emulation-lab

# Sanity check the toolkit
make lint
make validate-example

# Start a target profile from the synthetic example
cp examples/example-target/target.json profiles/my-target.local.json
$EDITOR profiles/my-target.local.json

# Inspect a firmware image
python3 scripts/fw_scan.py firmware.bin
scripts/fw_extract.sh firmware.bin extracted/

# Build the lab from templates/lab/
# Then validate in this order:
#   1. console/banner
#   2. HTTP/service reachability
#   3. non-destructive marker
#   4. rebound shell
```

The example profile is **synthetic**: all addresses are `0x00000000`, all hashes are zero
placeholders, and the command tokens are placeholders. Replace every value with the target's
own artifacts.

---

## Repository layout

```
.
├── README.md                  # this file
├── README.zh-CN.md            # Chinese quick start
├── SKILL.md                   # agent-facing workflow and guardrails
├── LICENSE
├── SECURITY.md
├── CONTRIBUTING.md
├── CHANGELOG.md
├── Makefile
├── profiles/                  # local target profiles (*.local.json ignored)
├── .github/                   # issue/PR templates
├── docs/
│   ├── README.md
│   ├── architecture.md
│   ├── firmware-extraction.md
│   ├── address-discovery.md
│   ├── lab-assembly.md
│   ├── poc-validation.md
│   ├── portability.md
│   ├── troubleshooting.md
│   ├── evidence-and-fidelity.md
│   └── publishing-and-redaction.md
├── scripts/
│   ├── fw_scan.py
│   ├── fw_extract.sh
│   ├── qemu_user.sh
│   ├── serial_bridge.py
│   ├── checksum_fix.py
│   ├── marker_probe.py
│   ├── port_forward.sh
│   └── validate_profile.py
├── templates/
│   ├── target.json
│   ├── profile.schema.json
│   └── lab/
│       ├── network.sh.tmpl
│       ├── run_inner.sh.tmpl
│       ├── start.sh.tmpl
│       ├── patch_stub.py.tmpl
│       └── unit.service.tmpl
└── examples/
    ├── README.md
    └── example-target/
        ├── README.md
        └── target.json
```

Local target profiles live in `profiles/` (not committed by default; `*.local.json` is ignored).
The toolkit uses the Python standard library only; extraction also needs the external tools you
choose (unblob, binwalk, unsquashfs, cpio, 7z, etc.).

---

## Core rules

1. **Authorization first.** Only test devices you own or have written permission to test.
2. **One target, one profile.** Do not mix artifacts, addresses, or runtime assets between
   builds.
3. **Per-target assets.** Extract the target's own rootfs, native binary, QEMU, firmware
   parameters, and device files. Reuse methodology, not environments.
4. **SHA-256 gate.** An address table is reusable only when the binary hash matches. If the
   hash differs, re-derive the addresses and padding.
5. **Do not patch the vulnerability path.** Lab stability patches must not touch the parser,
   dispatch, output routine, or serial harness that the PoC depends on. Disclose every patch.
6. **Guest evidence vs harness evidence.** The guest's console/serial/breakpoint evidence
   decides whether the bug fires; the host-side shell container is a harness, not proof of the
   bug.
7. **Marker first, shell second.** Validate the sink and return site with a non-destructive
   marker before attempting a rebound shell.
8. **Respect the payload limit.** Serial/console readers often truncate; keep the command
   within the documented limit and test the exact length.
9. **One guest at a time.** Namespace bridges, taps, ports, shared memory, logs, and service
   names per target.
10. **No vendor binaries in this repository.** Publish methodology, profiles with synthetic or
    authorized metadata, and redacted evidence only.

---

## Validation loop

```
scope/authorization
        │
        ▼
acquire firmware ──► hash ──► extract ──► identify native binary/arch/load
        │
        ▼
choose emulation mode (vendor QEMU / direct kernel / user-mode)
        │
        ▼
build profile ──► assemble two-layer lab ──► boot to console
        │
        ▼
locate sink + return site ──► calibrate padding + shellcode mode
        │
        ▼
marker ──► rebound shell ──► capture guest + harness evidence
        │
        ▼
port to another build: new hash? ──► re-derive addresses/padding
```

See [`docs/poc-validation.md`](docs/poc-validation.md) and
[`docs/portability.md`](docs/portability.md) for the detailed checklists.

---

## Agent skill

`SKILL.md` is written for agent runtimes that load skills from a directory
(e.g. `~/.agents/skills/<name>/SKILL.md`).

```bash
cp -a firmware-emulation-lab ~/.agents/skills/embedded-firmware-lab
```

Or point the agent at the repository path directly. The skill contains the workflow,
guardrails, stop conditions, and links to the docs and templates.

---

## What this repository does not do

- It does not include vendor firmware, decryption keys, credentials, or live target data.
- It does not contain target-specific exploit addresses or a turnkey exploit.
- It does not guarantee that a PoC is portable across builds.
- It does not replace authorization, responsible disclosure, or legal review.

---

## Contributing

See [`CONTRIBUTING.md`](CONTRIBUTING.md). Contributions must be vendor-neutral, redacted, and
must not include firmware blobs, secrets, or unauthorized target data.

## Publishing

This folder is ready to become a GitHub repository. It contains no firmware binaries or target
secrets; verify with:

```bash
git status --short
find . -type f -size +5M -not -path './.git/*'
```

Then initialize and push with your own account/repository:

```bash
git init
git add .
git commit -m "Initial commit: vendor-neutral embedded firmware lab toolkit"
gh repo create <your-org>/firmware-emulation-lab --public --source=. --push
```

Or upload the folder through GitHub's web UI. Review
[`docs/publishing-and-redaction.md`](docs/publishing-and-redaction.md) before making the
repository public.

## License

MIT. See [`LICENSE`](LICENSE).
