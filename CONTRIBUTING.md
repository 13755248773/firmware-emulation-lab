# Contributing

Thanks for helping improve **Embedded Firmware Lab**. This project is deliberately
vendor-neutral: it documents reusable methodology, not one product's exploit.

## What is welcome

- Corrections and clarifications to the methodology docs.
- New generic templates or helpers that work across targets.
- Synthetic example profiles that demonstrate a concept.
- Troubleshooting entries with reproducible, redacted evidence.
- Improvements to portability, profile validation, or evidence handling.

## What is not accepted

- Vendor firmware blobs, rootfs images, keys, credentials, serial numbers, or customer data.
- Target-specific exploit addresses presented as universal.
- Turnkey exploits for third-party or unauthorized systems.
- Content that bypasses authorization, licensing, or coordinated disclosure.
- Marketing claims that the toolkit validates a target it has never seen.

If you need to illustrate a target, use placeholders (`0x00000000`, zero hashes, generic
`<allowed-command>`) or clearly marked synthetic data.

## Adding a target profile

1. Copy `templates/target.json` to `profiles/<name>.json`.
2. Replace every placeholder with the target's own metadata.
3. If you share the profile publicly, redact firmware paths, hashes of non-public images,
   credentials, and live hostnames. Prefer a synthetic example if you cannot publish safely.
4. Run `python3 scripts/validate_profile.py profiles/<name>.json`.
5. Explain the emulation mode, patch manifest, and evidence expectations in a short README
   next to the profile.

The repository's example profile is intentionally synthetic and is not a real target.

## Adding a script or template

- Python: standard library only unless a dependency is clearly justified; run
  `python3 -m compileall -q scripts`.
- Shell: POSIX `sh` where practical; run `bash -n` / `sh -n`.
- Templates: use `<UPPER_SNAKE_CASE>` placeholders and document each one in a comment or README.
- Do not hardcode a target's addresses, paths, or credentials.
- Add a short header explaining what the file does and its safety assumptions.

## Checks

```bash
make lint
make validate-example
```

## Commit style

- Keep changes focused; one concept per PR.
- Describe the problem, the change, and how it was tested.
- Reference a doc/example if you add a new abstraction.

## Security

Do not open a public issue for a toolkit security problem. Follow [`SECURITY.md`](SECURITY.md).

## License

By contributing, you agree that your contribution is licensed under the MIT License in
[`LICENSE`](LICENSE).
