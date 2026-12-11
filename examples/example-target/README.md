# Synthetic example target

This profile demonstrates the schema. It is not a real device, does not correspond to a vendor,
and contains only zero/placeholder values.

| Field | Value |
|---|---|
| Vendor/model | Example Vendor / EX-1000 |
| Firmware | 1.2.3 |
| Native binary | `rootfs/usr/sbin/vendor-daemon` |
| SHA-256 | 64 zeroes |
| Sink / return | `0x00000000` / `0x00000000` |
| Padding | `<separator>` / `0` |
| Shellcode | `pc-relative` |
| Marker | `<allowed-command> ;echo MARK >/tmp/m;#` |

Validate it:

```bash
python3 scripts/validate_profile.py examples/example-target/target.json
```

The validator prints warnings for the zero placeholders and exits 0. Do not use this profile to
run a lab; replace every value with the target's own artifacts.
