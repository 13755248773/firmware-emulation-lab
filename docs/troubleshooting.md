# Troubleshooting

Use the narrowest check first. A lab failure is usually environment/state, not a new
vulnerability.

## Boot and console

| Symptom | Likely cause | Check / action |
|---|---|---|
| No output at all | Wrong runtime, serial path, loader params | Verify QEMU/loader, `-L` dir, serial socket/FIFO, firmware parameter addresses |
| Console stalls early | DTB too large/wrong, ROM overlap, unsupported QEMU | Try the vendor QEMU version/DTB; check emulator errors; avoid a generic QEMU unless documented |
| Stalls after N KB | Scheduler starvation/watchdog | Try `-icount`; confirm the guest is progressing (PC changes), not deadlocked |
| Task dumps / resets | Slow crypto/watchdog in nested emulation | Separate guest evidence from noise; apply only documented stability patches outside the vulnerability path |
| Boots but no CLI | Wrong model/platform/config | Compare vendor loader parameters with the target's own scripts; do not borrow another build's config |
| "It booted yesterday" | Stale taps/shm/unit, wrong run dir | Stop old guest, delete bridges/taps/shm, restart from a clean state |

## Service and network

| Symptom | Likely cause | Check / action |
|---|---|---|
| HTTP 000/refused | Guest not ready, wrong IP/port, patch missing | Check guest IP/port from layer 1; check data-plane patch; wait for warm-up |
| HTTP 200 but page is wrong | Wrong Host/path/session | Use the target's real path/Host; do not assume a session requirement |
| Works from VM, not from host | Local forward stale/wrong port | Recreate the forward; verify with a simple GET; fix the local port |
| Packets arrive but no response | Guest offload checksum invalid under emulation | Start the checksum fixer; verify interfaces/direction |
| Intermittent 200/000 | Warm-up/TCG jitter | Retry with a bounded loop; recheck after warm-up; do not declare success on one 200 |
| Two guests conflict | Stale unit/tap/shm | One guest at a time; namespace names; stop/delete old resources |

## PoC and sink

| Symptom | Likely cause | Check / action |
|---|---|---|
| No sink line | Wrong build/address, padding, path, Host | Confirm binary hash, sink address, padding count, request path/method |
| Sink line points to firmware string | Register-relative shellcode on a path where the register is not the payload base | Use PC-relative shellcode; confirm the argument pointer dynamically |
| Marker file is stale | Not cleared before the run | Delete it first; verify timestamp/owner; re-run |
| Service crashes but no marker | Wrong return site/padding or shellcode fault | Reconfirm return site and padding; inspect crash PC/register state |
| Payload truncated | Serial/console copy limit | Measure the limit; shorten the command; test the exact rebound command |
| Works once, then not | Task state degraded after a crash | Restart the guest; test on a fresh/warm instance; report per-attempt state |

## Serial/command harness

| Symptom | Likely cause | Check / action |
|---|---|---|
| Serial FIFO blocks | No reader, wrong inode, chroot path mismatch | Start the reader first; confirm the same inode on both sides |
| Command reader logs "no such directory" | Redirect/log directory missing in chroot | Create the directory and log target inside the chroot |
| Marker command appears but does not execute | Reader allowlist/parse mismatch | Keep the vendor allowlist; confirm the first token and shell form |
| Rebound never connects | Listener IP not routable from guest/harness, firewall/NAT, wrong port | Test a benign TCP connection from the same namespace first |
| Command works from shell but not PoC | Length/truncation or quoting | Compare exact bytes; test the same length/quoting |

## Ports and forwards

| Symptom | Likely cause | Check / action |
|---|---|---|
| `Address already in use` | Old forward or service | List listeners with PIDs; kill the old forward by PID; use a PID file |
| Forward binds but returns 000 | SSH session stale; remote target down | Recreate the forward; verify the target directly from the VM |
| Multiple 1808x ports | Ad-hoc forwards accumulated | Keep one fixed local port per target; delete stale ones |
| Internal ports change between builds | Per-target isolation | Expected; read the profile/templates, do not assume a universal port |
| Guest IP collision | Two labs/real device share the management IP | Stop the lab; change one LAN; do not route through the wrong interface |

## Performance and timing

- Nested emulation is slow; avoid fixed sleeps as correctness signals.
- Poll for banner/CLI and service readiness; recheck after a warm-up window.
- A first success can precede full task initialization; write `READY` only after a second check.
- Repeated exploit attempts can degrade the service; restart per attempt and record it.

## Before changing the PoC

Ask:

1. Is the artifact hash the one the addresses were derived from?
2. Is the emulation mode/loader the same?
3. Is the sink argument actually pointing at the payload?
4. Is the command within the serial limit?
5. Is the listener reachable from the guest/harness?

If any answer is unknown, fix the evidence, not the exploit.
