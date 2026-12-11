# Documentation

Vendor-neutral methodology for building and validating an embedded-firmware lab.

| Document | What it covers |
|---|---|
| [architecture.md](architecture.md) | Two-layer model, emulation modes, network/serial, isolation |
| [firmware-extraction.md](firmware-extraction.md) | Container identification, vendor unpackers, rootfs/binary inventory |
| [address-discovery.md](address-discovery.md) | Sink/return discovery, dynamic confirmation, padding, shellcode mode |
| [lab-assembly.md](lab-assembly.md) | Profile, QEMU, loaders, devices, bridges, start/patch/ready flow |
| [poc-validation.md](poc-validation.md) | Request construction, marker-first, rebound, evidence, failure reading |
| [portability.md](portability.md) | Per-target assets, SHA gate, minimal patches, porting checklist |
| [troubleshooting.md](troubleshooting.md) | Boot, console, network, PoC, harness, and port problems |
| [evidence-and-fidelity.md](evidence-and-fidelity.md) | Guest vs harness, native vs adapter, what the lab can prove |
| [publishing-and-redaction.md](publishing-and-redaction.md) | Redaction, responsible disclosure, repository hygiene |

## Conventions

- `<ANGLE_BRACKETS>` are placeholders; replace them with the target's own values.
- **Guest evidence** means the console/serial/breakpoint inside the guest firmware.
- **Harness evidence** means the host-side listener, chroot, or shell container.
- Hash, size, and port values in examples are synthetic.
- "Per-target" means exactly one firmware build; a rebuild is a new target.

## Suggested reading order

1. Architecture.
2. Extraction.
3. Lab assembly.
4. Address discovery.
5. PoC validation.
6. Portability and troubleshooting.
7. Evidence and publishing before you share results.
