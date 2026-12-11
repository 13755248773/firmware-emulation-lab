# PoC validation

The objective is a defensible claim: on this exact firmware binary, with this exact input, the
native sink receives our command and the guest executes it.

## 1. Preconditions

- Authorization confirmed.
- Artifact hash and address table tied together.
- Guest booted to the expected banner/service.
- Service reachable from layer 1, then from the analyst host.
- Warm-up window elapsed; a second service check passes.
- Patch manifest confirms the vulnerability path is untouched.

## 2. Build the request

- Use the target's real entry point/path and method.
- Preserve required headers (host, referer, content type, cookies) only if the target needs
  them; do not invent a session requirement.
- URL-encode binary shellcode; avoid NULs unless the parser supports them.
- Keep the command within the observed serial/console limit.
- Record the exact request bytes or a reproducible generator command.

## 3. Marker first

Use a non-destructive marker command that proves execution without changing the target:

```
<allowed-command> ;echo <MARKER> >/tmp/m;#
```

Validate all three:

1. **Guest evidence**: the sink/console/serial line shows the command or marker.
2. **Execution evidence**: the marker file exists in the expected namespace (guest or harness).
3. **Service state**: the service is still reachable or predictably restarted.

If the sink line is missing, the overflow/shellcode did not reach the sink; do not move to a
rebound and do not blame the listener.

## 4. Common false signals

| Observation | Meaning |
|---|---|
| Empty HTTP response / connection reset | Normal for a stack overflow; not proof by itself |
| Serial shows a firmware string or reboot request | Command pointer is wrong (often register-relative shellcode) |
| Marker file exists but no sink line | Could be a stale file; clear it before the run and verify timestamp |
| Service still 200 but no marker | Request may not have reached the vulnerable handler; check path/method/Host |
| Guest resets after request | Could be a crash or watchdog; distinguish and retry after restart |

## 5. Rebound

Only after a clean marker:

- Start a listener on an IP the guest/harness can route to.
- Put that IP and port in the command; keep the command within the limit.
- Use a shell form that the target's vendor userland supports (test with a benign command first).
- Treat the listener's `uid`/`pwd` as **harness evidence**, not as proof the bug fired.
- If the shell never connects, check the route from the guest/harness to the listener before
  changing the PoC.

## 6. Evidence package

Collect:

1. Firmware/binary name, size, SHA-256.
2. Emulation mode and runtime hashes.
3. Patch manifest with offsets/bytes and "not in vulnerability path" confirmation.
4. Exact request/payload length, padding, shellcode mode.
5. Sink/return addresses and how they were confirmed.
6. Guest evidence (serial/console/breakpoint/marker).
7. Harness evidence (listener, uid, command output).
8. Warm-up/retry notes.
9. Fidelity statement (native vs harness, what the lab cannot prove).

## 7. Repeatability

- Re-run the marker at least twice on a fresh/warm guest.
- Re-run after a restart; if the first run now fails, check warm-up/state rather than silently
  changing the PoC.
- Record whether repeated attempts degrade the service; if so, restart per attempt and state it.
- Keep a known-good request file or generator so the result is reproducible.

## 8. Failure reading

| Stage | Check |
|---|---|
| Boot | banner, loader params, DTB, QEMU version, watchdog |
| Service | guest IP/port, data-plane patch, checksum fix, warm-up |
| Sink | address, shellcode mode, command pointer, padding |
| Return | return site, stack alignment, crash/reboot signature |
| Execution | command length/truncation, command reader, chroot log directory |
| Rebound | listener IP/route, firewall/NAT, shell `/dev/tcp` support, port |

Stop and re-evaluate if the only way to make a stage pass is to patch the vulnerability path.

## 9. Validation checklist

- [ ] Marker passes twice on a warm guest.
- [ ] Marker file was cleared before the run and timestamp verified.
- [ ] Rebound command length within limit.
- [ ] Listener reachable from the guest/harness (tested separately).
- [ ] Guest evidence and harness evidence captured separately.
- [ ] Patch manifest and hashes attached.
- [ ] Fidelity statement written.
