# Address discovery and PoC calibration

The goal is not "find an address"; it is to prove which native function receives your data,
where execution resumes after the corrupted return, and which shellcode form actually points at
your command on that path.

## 1. Find the sink

The sink is the function that turns your input into observable output: a log writer, console/
serial writer, error formatter, or a vendor "print" routine.

Static approach:

- Search strings near the vulnerable parser/handler (error messages, prefixes, format strings).
- Cross-reference those strings to find the output function.
- Look for a small wrapper that takes a buffer/format and writes to the console/serial/log.
- Confirm the call site receives a pointer to attacker-controlled data.

Dynamic approach:

- Breakpoint the candidate sink; send a benign request; inspect the argument register.
- The argument should point into your payload/decoded buffer, not a firmware string.
- If the pointer lands on a firmware string (for example, a reboot banner), your shellcode's
  command pointer is wrong, not the sink address.

## 2. Find the return site

The return site is the instruction immediately after the call that the overwritten return
address must resume at. It is often a `mov` of the call's return value into a preserved register.

- In the dispatcher/handler, find the call to the vulnerable parser.
- The next instruction is a strong `normal_return` candidate.
- Confirm dynamically: breakpoint the return site; after the corrupted return, execution should
  resume there if the shellcode returns cleanly.
- A wrong return site often produces a crash, a reboot request, or a hung task rather than a
  clean marker.

## 3. Choose the shellcode addressing mode

| Form | Meaning | When it works |
|---|---|---|
| PC-relative (`adr`) | Command pointer is computed from the current instruction | Usually safe on both return-hijack and callback paths |
| Register-relative (`add` from a saved register) | Command pointer is computed from a register assumed to hold the payload base | Only when that register actually holds the payload base on this exact path |

Rules:

- Do not generalize "it worked on build A" to "the register form is correct".
- A callback/`blr` path often has the saved register pointing at firmware code, so the command
  pointer lands on a firmware string. The marker file never appears; the serial may show a
  vendor string or a reboot request.
- Prefer PC-relative and verify the command pointer dynamically (breakpoint at the sink, inspect
  the first bytes at the argument).
- Re-check after any change to the loader, memory layout, or padding.

## 4. Calibrate padding

The overflow amount is target/build/path-specific.

- Start from a known-validated count only if the binary hash matches.
- Use a non-destructive marker command; vary the padding unit count and observe whether the sink
  receives the command pointer.
- Record the unit (separator character / parameter shape), count, and resulting payload length.
- Re-test after any binary change; a one-instruction difference can move the stack layout.
- If a count crashes the service but never reaches the sink, the count or shellcode mode is
  wrong; do not patch the parser to force it.

## 5. Respect the payload limit

Serial/console readers often copy a fixed number of bytes and append a newline.

- Measure the limit empirically; keep the command below it.
- URL-encode binary shellcode; avoid embedded NULs where the parser uses C strings.
- Test the exact command you will use for the rebound, not just a short marker.
- A truncated command can still produce a marker prefix while failing to open a socket.

## 6. Dynamic confirmation checklist

- [ ] Breakpoint at sink: argument points into the payload, not a firmware string.
- [ ] Breakpoint at return site: execution resumes there after the shellcode returns.
- [ ] Marker command appears in guest evidence.
- [ ] Padding count and payload length recorded.
- [ ] Shellcode mode confirmed on the current path.
- [ ] Rebound command length within the observed limit.
- [ ] Original binary hash recorded; addresses tied to that hash.

## 7. Address table

Keep a per-build table with at least:

| Field | Example |
|---|---|
| Artifact | `<binary-name>` |
| Size | `<bytes>` |
| SHA-256 | `<hash>` |
| Sink function | `0x00000000` |
| Return site | `0x00000000` |
| Padding unit/count | `<unit>` / `<count>` |
| Shellcode mode | `pc-relative` |
| Payload limit | `<bytes>` |
| Validation mode | vendor-QEMU / direct-kernel |
| Evidence | marker + rebound / marker only |

An entry is reusable only when the binary hash and emulation mode match. Otherwise, re-derive.
