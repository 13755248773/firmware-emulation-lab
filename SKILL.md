---
name: embedded-firmware-lab
description: Vendor-neutral workflow and toolkit for extracting embedded firmware, building a two-layer QEMU/user-mode lab, locating a native sink and return site, calibrating a stack-overflow PoC, and validating marker/rebound evidence. Use for firmware containers, vendor QEMU or direct-kernel boots, native daemons, serial/console harnesses, checksum/warm-up issues, or porting a validated PoC to another build.
---

# Embedded Firmware Lab — agent skill

Use this skill when the task is about **embedded firmware emulation and authorized PoC
validation**, not when the user only wants a generic web or binary question answered.

## When to use

Trigger on any of:

- An opaque firmware image/container that must be identified or extracted.
- A vendor QEMU, direct-kernel boot, or user-mode emulation of a native daemon.
- A guest console/serial channel, a host-side command reader, or a two-layer lab.
- Locating a native sink function and return site, calibrating stack padding, or choosing
  PC-relative vs register-relative shellcode.
- Porting a validated PoC to another build or checking whether addresses are reusable.
- Diagnosing "HTTP 000", watchdog reboots, checksum drops, warm-up flakiness, port/tap
  conflicts, or a marker that never lands.

Do **not** use it to target devices without authorization.

## Hard rules (stop if violated)

1. **Authorization.** Confirm the user owns the device or has explicit written permission.
   Otherwise stop and say what is needed.
2. **No cross-target runtime reuse.** Never copy another build's rootfs, QEMU, native binary,
   firmware parameters, daemons, DTB, or tap names. Reuse methodology only.
3. **SHA-256 gate.** Addresses/padding are reusable only when the target binary hash matches an
   already validated entry. Different hash → re-derive.
4. **Do not patch the vulnerability path.** Lab stability patches must not alter the parser,
   dispatch, sink/output function, serial command reader, or the bytes the shellcode depends on.
   Disclose all patches and keep an untouched `.orig` image.
5. **Guest evidence first.** The guest console/serial/breakpoint is the proof; a host-side
   chroot/shell is a harness. Do not present harness output as proof the bug fired.
6. **Marker before shell.** Validate the sink and return site with a non-destructive marker
   before sending a rebound command.
7. **Respect payload limits.** Test the exact command length; serial readers often truncate.
8. **One guest at a time.** Namespace bridge, taps, ports, shared memory, logs, and units.
9. **No vendor binaries or secrets in deliverables.** Redact addresses/keys/serial numbers
   unless the user explicitly needs them for an authorized report.

## Workflow

### 0. Scope and version

- Confirm vendor/model/firmware version, authorization, and whether the target is in scope.
- Record the exact artifact name and SHA-256 before touching anything.
- If the user gives a CVE, confirm the fixed/affected range from a primary source; do not infer.

### 1. Acquire and extract

- `python3 scripts/fw_scan.py <image>` to identify container signatures and entropy regions.
- Prefer the vendor's own unpacker if it exists; otherwise use `unblob`/`binwalk`/`unsquashfs`/
  `cpio`/`7z` as appropriate. `scripts/fw_extract.sh` is a safe wrapper.
- Run vendor tools with `qemu-user` and the vendor rootfs libraries if they are foreign-arch
  (`scripts/qemu_user.sh`).
- Verify the native binary's architecture, ELF class, load address, and SHA-256.

### 2. Choose the emulation mode

- **Vendor QEMU** (most faithful when the vendor ships one): run the vendor QEMU under the
  target's own rootfs loader; pass the vendor's expected firmware parameter files and devices.
- **Direct kernel boot**: boot the native image with the vendor DTB/QEMU version when the
  loader path is impractical; expect different memory layout and patch addresses.
- **User-mode**: only for host-side tools or simple daemons; not for a full RTOS/web stack.
- **Never mix modes** in one address table, and never reuse a lab built in another mode.

### 3. Build a target profile

Copy `templates/target.json` and fill every field. The profile is the single source of truth:

- artifact hashes and paths;
- extraction tool/container;
- emulation mode, QEMU path, machine/CPU/memory, DTB, loaders, devices;
- serial/console/gdb/monitor ports;
- network bridge/taps and guest IP;
- sink function, return site, padding unit/count, shellcode mode, payload limit;
- data-plane patches (mark only what is truly needed);
- evidence expectations and fidelity notes.

Validate it with `python3 scripts/validate_profile.py profiles/<target>.local.json`.

### 4. Assemble the two-layer lab

- Layer 1: disposable Linux VM; install only the vendor runtime and harness.
- Layer 2: the guest firmware.
- Create bridge/taps/veth with target-specific names; one guest at a time.
- Wire the serial/console channel. If the vendor has a command reader, start it explicitly and
  make sure its log/redirect directory exists inside the chroot.
- Use `templates/lab/` as the starting point; keep a per-target `run_inner`, `start`, `patch`,
  and unit file.
- Apply only the minimum stability/data-plane patches. Keep the original binary and a patch
  manifest with offsets, before/after bytes, and rationale.

### 5. Boot and warm up

- Poll the serial log for the expected banner/CLI; do not rely on fixed sleeps.
- Wait for the service and network/data plane to stabilize. Many guests return an early HTTP
  200 before the vulnerable task is actually ready; recheck after a warm-up window.
- Verify the guest IP and port from inside layer 1, then from the analyst host through the
  intended forward.

### 6. Locate the sink and return site

- Find the sink/output function (logging, console, serial writer, error path) via strings,
  cross-references, and call-site patterns.
- Find the return site: the instruction immediately after the call that the overwritten return
  address must resume at (often a `mov` of the return value).
- Confirm both dynamically: breakpoint at the sink, inspect the argument register; breakpoint at
  the return site, confirm the stack/register state.
- Prefer PC-relative shellcode (`adr`) unless you have dynamically proven that the register-based
  form is valid on that exact path. A command pointer landing on a firmware string is a classic
  false positive.
- Calibrate padding empirically. Record the unit, count, and payload length; re-test after any
  binary change.

### 7. Validate

- Send a **non-destructive marker** first. The marker must appear in guest evidence (console,
  serial, or a file the guest/harness can prove was created by the command).
- Only then send a rebound command to a listener you control. Keep the listener IP reachable
  from the guest/harness; verify the route before blaming the PoC.
- Treat an empty HTTP response/connection reset as normal for a stack overflow; do not use it as
  the success signal.
- Record: request bytes/padding, shellcode mode, sink/return addresses, guest evidence, harness
  evidence, and the exact artifact hash.

### 8. Port to another build

- New firmware → extract its own assets → hash the native binary.
- Hash matches a validated entry? Reuse addresses/padding only after confirming the runtime mode
  and loader are the same.
- Hash differs? Re-derive sink/return/padding; do not copy offsets.
- Diff the old/new binary to derive the minimal startup patch set, but exclude experiment-only
  code caves or branches that belong to a different emulation mode.
- Rebuild the lab from the new target's own assets. Reuse the profile shape, scripts, and
  checklists — not the environment.

## Evidence contract

For every validation, produce:

1. Artifact identity: firmware/binary name, size, SHA-256.
2. Environment: mode, QEMU version, machine/CPU/memory, loader params, guest IP/ports.
3. Patch manifest: every lab patch, offset, before/after bytes, rationale; confirm the
   vulnerability path is untouched.
4. PoC input: exact request/payload length, padding, shellcode mode, sink/return addresses.
5. Guest evidence: console/serial line, breakpoint hit, marker file, crash signature.
6. Harness evidence: listener output, uid/pwd, command output.
7. Fidelity statement: what is native, what is harness, what the lab cannot prove.

## Porting checklist

- [ ] Target's own rootfs/QEMU/native binary/firmware params extracted.
- [ ] Native binary SHA-256 recorded and compared.
- [ ] Emulation mode and loader confirmed.
- [ ] Sink/return addresses dynamically confirmed.
- [ ] Padding and payload limit re-calibrated.
- [ ] Shellcode mode confirmed on the actual path.
- [ ] Minimal patch set derived; vulnerability path untouched; `.orig` kept.
- [ ] Guest boots to console/service; warm-up rechecked.
- [ ] Marker passes; rebound passes; evidence captured.
- [ ] Ports/bridges/taps namespace-isolated; no stale guest running.

## Troubleshooting quick table

| Symptom | First checks |
|---|---|
| No console/banner | Wrong DTB/loader, QEMU version, missing firmware params, serial path, watchdog reset |
| Console stalls after N KB | Vendor DTB too large/wrong, QEMU ROM overlap, scheduler starvation, try `-icount` |
| HTTP 000 / connection refused | Guest not warm, data-plane patch missing, checksum offload, fix_tx not running |
| HTTP 200 but PoC does nothing | Wrong build/addresses, padding, shellcode mode, Host/path, payload truncation |
| Serial marker never lands | Command reader not running, chroot log/redirect directory missing, wrong FIFO/inode |
| Rebound never connects | Listener IP not reachable from guest/harness, firewall/NAT, wrong port, command length |
| Addresses worked yesterday | Binary hash changed, loader mode changed, ASLR/relocation, stale lab asset reuse |
| Multiple guests conflict | Two QEMU/taps/shm; stop old unit, delete old bridge/taps, use per-target names |

## File map

- `docs/` — detailed methodology.
- `scripts/fw_scan.py`, `fw_extract.sh` — container identification/extraction.
- `scripts/qemu_user.sh` — foreign-arch vendor tools.
- `scripts/serial_bridge.py` — log/optional allowlisted command bridge.
- `scripts/checksum_fix.py` — L3/L4 checksum fix for lab networks.
- `scripts/marker_probe.py` — send a raw request and wait for a marker.
- `scripts/port_forward.sh` — stable SSH local forward with a PID file.
- `scripts/validate_profile.py` — profile/schema checks.
- `templates/` — target profile, lab launch/network/patch/unit templates.
- `examples/` — synthetic example only.

## Stop conditions

Stop and ask for authorization/clarification when:

- The user cannot confirm ownership or written permission.
- The request is to bypass a vendor's authorization or to attack a third-party device.
- The only way to make the lab work is to patch the vulnerability path or fabricate evidence.
- The user wants a turnkey exploit for an unauthorized target.
- Publishing would expose vendor binaries, keys, credentials, or live target data.
