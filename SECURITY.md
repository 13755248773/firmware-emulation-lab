# Security policy

## Scope

This repository is a **methodology and toolkit for authorized security research**. It is not a
service, and it does not include vendor firmware, keys, credentials, or target-specific exploit
addresses.

## Authorized use

Use this project only on devices you own or have explicit written permission to test. Do not use
it to access, disrupt, or exfiltrate data from third-party systems. You are responsible for
complying with applicable law, contracts, and disclosure rules.

## Reporting a problem in this repository

If you find a bug that could cause unsafe behavior in the toolkit itself (for example, a helper
that writes outside its output directory, or a template that silently weakens evidence), please
open a private security advisory or contact the maintainers at:

```
<maintainer-email@example.com>
```

Please include:

- the affected file/version;
- a minimal reproduction;
- the expected vs actual behavior;
- whether the issue could affect a user's lab or evidence.

Do not include vendor firmware, credentials, or live target data in a report.

## Out of scope

- Vulnerabilities in third-party firmware or devices.
- Requests for turnkey exploits or unauthorized access.
- Issues that only reproduce with vendor binaries you cannot share.

## Disclosure

If your research identifies a vulnerability in a vendor product, follow the vendor's security
disclosure process and applicable coordinated-disclosure norms. This repository does not
authorize testing or disclosure on anyone's behalf.
