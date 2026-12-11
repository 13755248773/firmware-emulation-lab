# Lab assembly

## 1. Start from the profile

`templates/target.json` is the single source of truth. Fill:

- artifact identity (name, size, SHA-256, rootfs path);
- native binary, architecture, ELF class, load address, hash;
- emulation mode and vendor runtime paths;
- QEMU machine/CPU/memory, DTB, loader files, devices;
- serial/console/gdb/monitor ports;
- bridge/taps and guest IP;
- sink/return, padding, shellcode mode, payload limit;
- data-plane patches and checksum fix;
- evidence expectations and fidelity notes.

Validate with `scripts/validate_profile.py profiles/<target>.local.json`. Reject a profile that
mixes artifact hashes or reuses another target's runtime paths.

## 2. Build layer 1

- Create a disposable Linux VM matching the vendor runtime's architecture requirements.
- Copy only the target's own rootfs/runtime into a run directory (for example `/opt/<target>`).
- Install the vendor runtime with its own loader and library path; test it with `--version`
  before booting a guest.
- Keep the run directory persistent; do not stage runtime assets in `/tmp` on systems where
  `/tmp` is cleared.

## 3. Network namespace

Use target-specific names:

```text
br-<target>            bridge, <VM_LAB_IP>/24
qemu-<target>-lan      tap enslaved to the bridge
qemu-<target>-wan*     optional taps
pko<target>peer/port   veth for checksum re-injection if needed
```

- One guest at a time; stop the old unit and delete old bridges/taps before starting.
- Disable reverse-path filtering if the lab topology requires it.
- Keep the analyst's local forward port fixed per target and PID-managed
  (`scripts/port_forward.sh`).

## 4. Inner runtime

Two common forms:

### Vendor QEMU / loader

- Use the target's own QEMU build and `-L` data directory.
- Pass the vendor's firmware parameter files at the loader addresses the vendor expects
  (platform, version, model, memory size, config, certificates, flash image).
- Keep the vendor's device set: NICs, virtio-serial, shared memory, USB, watchdog.
- Preserve the vendor's loader mode; do not substitute a generic QEMU unless you document the
  fidelity loss.

### Direct kernel / image boot

- Use the vendor DTB/QEMU version; a missing-DTB fallback may be needed if the vendor DTB is
  rejected by the emulator.
- Expect a different memory map from the loader path; re-derive all patch addresses.
- Do not mix direct-boot and loader addresses in one table.

### User-mode

- Only for host-side tools or simple daemons. Not a substitute for the guest web/RTOS stack.

## 5. Serial and console

- Decide the transport: unix socket, TCP socket, FIFO, or PTY.
- Document which side opens which path; a FIFO path inside a chroot must be the same inode as the
  QEMU side.
- If the vendor has a host-side command reader, start it explicitly and create the directory it
  redirects logs to inside its chroot.
- Keep the reader's allowlist unchanged unless the target firmware itself lacks the needed
  command; modifying it changes the target's behavior.

## 6. Start/patch/ready flow

Recommended sequence:

1. Stop old guest/unit; delete old bridge/taps/shm.
2. Prepare runtime mounts and FIFOs.
3. Start the host-side command reader (if any), then the inner runtime.
4. Poll serial for the expected banner/CLI; do not rely on a fixed sleep.
5. Wait for network/data-plane initialization.
6. Apply the minimal data-plane patches with sanity checks; abort on unexpected original values.
7. Start the checksum fixer if the guest's offload checksums are invalid under emulation.
8. Verify the service from layer 1, then from the analyst host.
9. Recheck after a warm-up window; write `READY` only after the second success.

`templates/lab/start.sh.tmpl` and `run_inner.sh.tmpl` encode this flow with placeholders.

## 7. Patch manifest

Every lab patch must be recorded:

| Field | Example |
|---|---|
| File offset | `0x00000000` |
| Virtual address | `0x00000000` |
| Before bytes | `<hex>` |
| After bytes | `<hex>` |
| Purpose | crypto/watchdog/gate/data-plane |
| In vulnerability path? | no |
| Evidence | boot/service works |

Keep an untouched `.orig` binary and a patched copy. If a patch touches the parser, dispatch,
sink, return site, or serial reader, stop: the PoC result is not trustworthy.

## 8. Data-plane patch stub

`templates/lab/patch_stub.py.tmpl` speaks the GDB remote serial protocol directly and:

- interrupts the guest;
- reads the original values;
- aborts if they are not the expected values;
- writes the minimal fields;
- reads back;
- detaches.

This prevents "patch the wrong base and pretend it worked". Prefer reading the binary's own
static pointer globals over guessing a base from an adjacent slot.

## 9. Service and recovery

- A `oneshot` unit can kill its child QEMU if the start script exits non-zero. Exit 0 only after
  `READY`, or use a supervised service.
- Keep an explicit stop/cleanup script: kill PIDs, unmount binds, delete bridge/taps, remove
  shared memory.
- Make the start script idempotent; stale taps/shm are a common cause of "it worked yesterday".

## 10. Lab assembly checklist

- [ ] Profile validated; all hashes recorded.
- [ ] Layer-1 VM and target runtime installed from the target's own assets.
- [ ] Bridge/taps/ports namespaced; one guest.
- [ ] Vendor loader parameters/devices preserved or deviations documented.
- [ ] Serial/console paths and command reader verified.
- [ ] Minimal patch manifest; vulnerability path untouched.
- [ ] Warm-up recheck before `READY`.
- [ ] Stop/cleanup path tested.
