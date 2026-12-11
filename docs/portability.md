# Portability

Portability is a **method**, not an environment. The same idea applies across builds; the
artifacts do not.

## Rule zero: per-target assets

For every build, extract and use its own:

- rootfs and runtime libraries;
- native binary;
- vendor QEMU/loader/DTB;
- firmware parameter files and flash image;
- serial/command reader and device files;
- bridge/tap/port/log names.

Never copy another build's rootfs, QEMU, binary, firmware parameters, daemons, DTB, or tap names
to make a lab "just work". That hides version problems and turns a target issue into a fake web
configuration issue.

## SHA gate

An address table is reusable only when **all** of the following match:

- native binary SHA-256;
- emulation mode (vendor QEMU / direct kernel);
- loader path and memory layout;
- shellcode/path behavior.

If the hash differs, re-derive sink/return/padding. If the hash matches but the mode differs,
addresses are not reusable.

## Version matrix

Keep a small table:

| Build | Binary SHA-256 | Mode | Sink | Return | Padding | Shellcode | Status | Evidence |
|---|---|---|---|---|---|---|---|---|
| `<build>` | `<hash>` | vendor-QEMU | `0x…` | `0x…` | `<unit>/<count>` | pc-relative | validated | marker+rebound |
| `<build>` | `<hash>` | direct | `0x…` | `0x…` | `<unit>/<count>` | pc-relative | marker | marker |

Status values: `static`, `marker`, `validated`, `blocked`, `fixed`.

## Minimal patch set

When a new build needs startup/data-plane patches:

- Diff the new binary against a known-working lab image **only as a reference for the method**.
- Take only the patches required for the new build to boot and serve traffic.
- Exclude experiment-only code caves, branches, or SYN-ACK stubs that belong to another
  emulation mode.
- Apply them to the new build's own extracted binary; keep `.orig`.
- Sanity-check expected original bytes; abort on mismatch.
- Confirm the vulnerability path is untouched.

## What to reuse across builds

| Reuse | Do not reuse |
|---|---|
| Methodology and checklists | Rootfs/QEMU/native binary |
| Profile shape and scripts | Firmware parameter files/DTB |
| Field names and evidence format | Tap/bridge/port/shm names |
| Troubleshooting flow | Patch offsets or code caves |
| Test harness code (generic) | Target-specific addresses/padding |

## Porting checklist

- [ ] New firmware extracted from its own artifact.
- [ ] Native binary hash recorded; compared to the matrix.
- [ ] Mode/loader confirmed; no cross-mode address reuse.
- [ ] Sink/return dynamically confirmed.
- [ ] Padding and payload limit re-calibrated.
- [ ] Shellcode mode re-tested.
- [ ] Minimal patch set derived; vulnerability path untouched; `.orig` kept.
- [ ] Lab rebuilt from the new target's own assets.
- [ ] Marker passes; rebound passes; evidence captured.
- [ ] Old guest/unit/bridge/taps stopped and deleted.

## Port map

Allocate per target and write it down:

| Item | Value |
|---|---|
| Bridge | `br-<target>` |
| Guest IP | `<guest-ip>` |
| LAN tap | `qemu-<target>-lan` |
| GDB | `<gdb-port>` |
| Serial console | `<serial-port>` |
| Monitor | `<monitor-port>` |
| Analyst local forward | `127.0.0.1:<local-port>` |
| Rebound listener | `<listener-ip>:<listener-port>` |

Stable ports prevent confusion when multiple builds or old tunnels exist. Kill stale listeners
by PID; use a PID file for local forwards.

## When to declare a port blocked

A build is blocked, not "almost working", when:

- it cannot boot to a console with its own assets;
- the service cannot be reached after warm-up;
- the vulnerability path cannot be identified/confirmed;
- the only workaround would patch the vulnerability path;
- required firmware/config is missing and cannot be obtained within authorization.

Record the blocker and move on; do not fabricate a success by mixing environments.
