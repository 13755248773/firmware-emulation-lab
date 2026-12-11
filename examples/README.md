# Examples

The example under `example-target/` is **synthetic**. Every hash is zero, every address is
`0x00000000`, and every command token is a placeholder. It exists to show the profile shape and
the validation flow; it is not a real target and it will not run anything.

To build a real profile:

1. Copy `../templates/target.json` to `profiles/<target>.local.json`.
2. Fill in the target's own firmware, rootfs, native binary, hashes, runtime parameters, and
   PoC values.
3. Validate with `python3 scripts/validate_profile.py profiles/<target>.json`.
4. Keep the target's artifacts out of this repository.

If you publish a profile, follow [`docs/publishing-and-redaction.md`](../docs/publishing-and-redaction.md).
