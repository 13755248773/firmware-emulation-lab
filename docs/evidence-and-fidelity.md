# Evidence and fidelity

A lab result is only as good as its evidence boundaries. State what is native, what is harness,
and what the lab cannot prove.

## Definitions

- **Guest** — the target firmware running in the inner runtime.
- **Guest evidence** — console/serial output, breakpoints, markers, memory/register state inside
  the guest.
- **Harness** — the host-side shell container, command reader, checksum fixer, or listener.
- **Harness evidence** — the shell prompt, uid, command output, or listener log.
- **Adapter** — any lab-only patch, device, forward, or helper that is not part of the target
  firmware.

## What each layer proves

| Claim | Guest evidence | Harness evidence |
|---|---|---|
| The parser reached the sink | Required | Not sufficient |
| The command pointer is correct | Required | Not sufficient |
| The overflow returned cleanly | Required | Not sufficient |
| The guest executed the command | Required | Supporting |
| A shell is available | — | Required for the shell claim |
| The device is exploitable in production | Not proven by a lab alone | Not proven by a lab alone |

A host-side chroot/shell is a **post-exploitation container**. It can be a faithful model, but it
is not the guest's own userland unless the vendor runs the reader there.

## Adapters must be disclosed

List every lab adapter:

- boot/stability patches (crypto, watchdog, gates);
- data-plane patches (flags, delivery slots, port tables, handlers);
- checksum fixer;
- missing-DTB fallback;
- serial/command bridge and chroot;
- fixed ports, taps, and forwards;
- any change to the vendor's parameter files.

For each: offset/setting, before/after, purpose, and whether it is in the vulnerability path.
If it is in the vulnerability path, the PoC result is not trustworthy.

## What a lab can prove

- The exact binary's parser accepts the request and reaches the sink.
- The exact binary's return/padding/shellcode combination executes the command in that runtime.
- The vendor's command reader executes the command in its userland (if modeled faithfully).
- The addresses/padding are reusable on the same binary hash and mode.

## What a lab cannot prove

- Production hardware behavior (flash, bootloader, secure boot, watchdogs, peripherals).
- That the vendor's production configuration exposes the same service/port.
- That the vendor's production userland permissions/allowlist match the lab.
- That a different firmware build is affected.
- That the target is safe to test or disclose; authorization is separate.

## Reproducible evidence package

Include:

1. Artifact identity and SHA-256.
2. Runtime identity (QEMU/loader hashes, mode, parameters).
3. Patch manifest and "not in vulnerability path" statement.
4. Exact request/payload bytes or generator command.
5. Addresses/padding/shellcode mode.
6. Guest and harness evidence, separated.
7. Warm-up/retry state.
8. Fidelity statement.

## Sample fidelity statement

> The guest ran the target's native binary under its own vendor runtime in the documented mode.
> The request reached the native sink and the marker appeared on the guest console. The rebound
> shell was obtained through a host-side command-reader chroot; it is harness evidence, not proof
> of the production userland. Lab adapters X/Y/Z were applied outside the vulnerability path.
> Production equivalence was not tested.

Adapt the wording to what you actually observed; do not overclaim.
