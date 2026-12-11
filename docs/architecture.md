# Architecture

## Goals

- Run a vendor's native firmware binary and web/service stack with as little invention as
  possible.
- Keep the target (guest) separate from the harness (host-side shell, checksum fixer, serial
  reader).
- Make every dependency, patch, port, and evidence source explicit.
- Allow a validated target to be ported to another build without smuggling in an environment.

## Non-goals

- A universal emulator that runs any firmware without target-specific parameters.
- A turnkey exploit.
- A claim that a lab is hardware-equivalent. It is a model with disclosed adapters.

## Layers

```
analyst host
  │  SSH / local forward
  ▼
layer-1 Linux VM
  ├─ vendor QEMU / direct kernel / user-mode
  ├─ bridge + tap devices
  ├─ serial command bridge
  ├─ checksum fixer
  └─ marker probe
  │
  ▼
layer-2 guest firmware
  └─ native binary, web/CGI stack, RTOS/loader, vendor devices
```

### Layer 1

A disposable Linux VM. It hosts the vendor runtime and the host-side harness. It is not the
target; it can be rebuilt from the target's own rootfs and a base OS image.

### Layer 2

The guest firmware. Its console/serial output, memory, and breakpoints are the primary evidence.
A shell obtained through a host-side command bridge is **post-exploitation**, not proof that the
bug fired.

## Emulation modes

| Mode | When to use | Fidelity | Watch out |
|---|---|---|---|
| Vendor QEMU | Vendor ships a QEMU/loader and firmware parameter files | Highest when the loader path is preserved | Loader addresses and parameter files are target-specific |
| Direct kernel | Vendor loader is impractical; the native image can boot with the vendor DTB | Medium | Memory layout and patch addresses differ from the loader path |
| User-mode | Host-side tools, simple daemons, extraction helpers | Low for full services | Not a substitute for a guest runtime |

Do not mix modes in one address table or reuse a lab built in another mode.

## Network model

- A target-specific bridge and tap set; one guest at a time.
- The guest usually hardcodes its management IP; expect multiple targets to collide.
- Namespace bridges, taps, veth pairs, shared memory, logs, and service names per target.
- From the analyst host, use a local forward to the layer-1 VM; the VM resolves the guest IP.
- Keep the local forward port fixed per target and manage it with a PID file; avoid ad-hoc
  ports that drift.

Example lab map (replace every value):

| Item | Example | Purpose |
|---|---|---|
| Analyst host service IP | `<HOST_IP>` | Listener/reverse connection |
| Layer-1 VM SSH | `<VM_IP>:22` | Lab management |
| Layer-1 bridge | `<VM_LAB_IP>/24` | Guest-facing network |
| Guest management | `<GUEST_IP>:80` | Target service |
| Analyst local forward | `127.0.0.1:<LOCAL_PORT>` | Access guest through the VM |
| Debug ports | `<GDB_PORT>`, `<SERIAL_PORT>`, `<MONITOR_PORT>` | Lab internals; not target services |

## Serial and console

- Use a socket, FIFO, or PTY consistently; document which inode/path each side opens.
- If the vendor has a host-side command reader, start it explicitly and make sure the directory
  it redirects logs to exists inside its chroot.
- Keep the reader's command allowlist unchanged unless the target's own firmware lacks the
  needed entry; modifying it changes the target's behavior.
- Log both the guest console and the harness output; do not merge them into one "proof".

## Data plane and checksums

Some vendor guests need the host to re-inject corrected frames because the guest's offload
checksums are invalid under emulation. This is a **lab adapter**, not a target feature:

- Keep it outside the vulnerability path.
- Document the interfaces, direction, and filters.
- Verify that the target service works without changing its parser or dispatch.

## Warm-up and watchdog behavior

- Nested emulation is slow; crypto/key-generation and watchdog tasks may starve.
- A first successful HTTP request does not mean the vulnerable task is ready. Recheck after a
  warm-up window.
- If the guest emits watchdog resets or task dumps, treat them as environment noise until proven
  otherwise; do not patch the vulnerability path to suppress them.
- Stability patches must be minimal, documented, and kept in a patch manifest with `.orig`
  binaries.

## Isolation checklist

- [ ] One guest per bridge/tap/shm/log/unit namespace.
- [ ] No old unit or stale QEMU listening on the same ports.
- [ ] Guest IP collision with another lab understood and resolved.
- [ ] Local forward port fixed and PID-managed.
- [ ] Serial FIFO/socket inode shared by the intended sides only.
- [ ] Logs and evidence separated by run/target.
