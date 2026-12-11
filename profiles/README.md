# Local profiles

This directory is for **local** target profiles. It is intentionally not populated with a real
target.

- Use `../templates/target.json` as the starting point.
- Do not commit vendor firmware, keys, credentials, or live target data.
- `*.local.json` is ignored by Git by default.
- If you publish a profile, redact it per `../docs/publishing-and-redaction.md`.

Validate a local profile:

```bash
python3 ../scripts/validate_profile.py <target>.json
```
