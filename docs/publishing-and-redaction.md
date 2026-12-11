# Publishing and redaction

If you publish a profile, write-up, or tool, remove anything that is not necessary to reproduce
the method.

## Never publish

- Vendor firmware images, rootfs archives, decryption keys, or license files.
- Credentials, cookies, API tokens, serial numbers, or customer data.
- Live target IPs/hostnames or device identifiers.
- Unowned/unauthorized target data.
- A turnkey exploit for a third party's device.

## Prefer to publish

- The vulnerability class and the methodology.
- A profile with synthetic or public metadata.
- Redacted request shapes, not live credentials.
- Address/padding values only if they are public, authorized, and necessary; otherwise use
  placeholders and explain how to derive them.
- Evidence excerpts with hashes/serials/IPs redacted.

## Profile redaction

Replace:

| Field | Replace with |
|---|---|
| Vendor/model | `<vendor>` / `<model>` or a synthetic `example-router` |
| Firmware version | `<version>` |
| Binary SHA-256 | `<hash>` (or publish if the artifact is public and authorized) |
| Addresses | `0x00000000` in examples |
| Padding | `<unit>/<count>` |
| Command token | `<allowed-command>` |
| Guest IP/ports | `<guest-ip>:<port>` |
| Listener | `<listener-ip>:<port>` |
| Paths | `<rootfs>/usr/sbin/<binary>` |

## Repository hygiene

- `.gitignore` firmware/lab artifacts; verify before the first commit.
- Do not use Git LFS for vendor firmware; do not commit it at all.
- Check history for accidental large files/secrets before publishing.
- Use a license compatible with your goals (MIT in this repo).
- Keep a `SECURITY.md` and a disclosure contact placeholder.

## Responsible disclosure

- Follow the vendor's security process and applicable coordinated-disclosure norms.
- Do not publish exploit details for an unpatched third-party device without coordination.
- Publish the method and defensive guidance first; publish target-specific details only after
  coordination or authorization.
- If you are unsure, ask the vendor/PSIRT or your legal/compliance contact before publishing.

## Legal and ethical

- Testing without authorization may violate law, contracts, and the rights of others.
- A lab result does not authorize testing a production device.
- You are responsible for the content you upload and for complying with the platform's policies.
