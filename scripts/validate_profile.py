#!/usr/bin/env python3
"""Validate a target profile against the repository's expected fields.

Standard library only. This is a pragmatic check, not a full JSON Schema validator; the
documented schema is in templates/profile.schema.json.

Usage:
    python3 scripts/validate_profile.py profiles/my-target.json
"""
import json
import re
import sys

SHA_RE = re.compile(r"^[0-9a-fA-F]{64}$")
HEX_RE = re.compile(r"^0x[0-9a-fA-F]+$")
MODES = {"vendor-qemu", "direct-kernel", "user-mode"}
SHELLCODE_MODES = {"pc-relative", "register-relative"}


def is_zero_sha(value):
    return isinstance(value, str) and value.lower() == "0" * 64


def check(errors, warnings, obj, path, typ, required=True):
    cur = obj
    for part in path.split("."):
        if not isinstance(cur, dict) or part not in cur:
            if required:
                errors.append("missing: %s" % path)
            return None
        cur = cur[part]
    if typ is not None and not isinstance(cur, typ):
        errors.append("%s: expected %s, got %s" % (path, typ.__name__, type(cur).__name__))
        return None
    if isinstance(cur, str) and cur.strip() == "":
        errors.append("%s: empty string" % path)
    return cur


def check_hex(errors, obj, path):
    value = check(errors, [], obj, path, str)
    if value is not None and not HEX_RE.match(value):
        errors.append("%s: expected 0x-prefixed hex, got %r" % (path, value))


def check_sha(errors, warnings, obj, path):
    value = check(errors, warnings, obj, path, str)
    if value is None:
        return
    if not SHA_RE.match(value):
        errors.append("%s: expected 64 hex chars, got %r" % (path, value))
    elif is_zero_sha(value):
        warnings.append("%s: zero placeholder (synthetic/example only)" % path)


def main():
    if len(sys.argv) != 2:
        print("usage: %s PROFILE.json" % sys.argv[0], file=sys.stderr)
        return 2
    try:
        profile = json.load(open(sys.argv[1], "r", encoding="utf-8"))
    except Exception as e:
        print("cannot read profile: %s" % e, file=sys.stderr)
        return 2

    errors = []
    warnings = []

    check(errors, warnings, profile, "schema_version", str)
    for p in ("target.name", "target.vendor", "target.model", "target.firmware_version",
              "target.authorization_ref"):
        check(errors, warnings, profile, p, str)

    check_sha(errors, warnings, profile, "artifacts.firmware_sha256")
    for p in ("artifacts.firmware_file", "artifacts.rootfs_dir", "artifacts.native_binary",
              "artifacts.arch", "artifacts.elf_class"):
        check(errors, warnings, profile, p, str)
    check_sha(errors, warnings, profile, "artifacts.native_binary_sha256")
    check_hex(errors, profile, "artifacts.load_addr")

    check(errors, warnings, profile, "extraction.container", str)
    check(errors, warnings, profile, "extraction.tool", str)
    check(errors, warnings, profile, "extraction.command", str)

    mode = check(errors, warnings, profile, "emulation.mode", str)
    if mode and mode not in MODES:
        errors.append("emulation.mode: %r not in %s" % (mode, sorted(MODES)))
    check(errors, warnings, profile, "emulation.qemu_path", str)
    check(errors, warnings, profile, "emulation.machine", str)
    check(errors, warnings, profile, "emulation.cpu", str)
    mem = check(errors, warnings, profile, "emulation.memory_mb", int)
    if mem is not None and mem <= 0:
        errors.append("emulation.memory_mb: must be > 0")
    for p in ("emulation.serial", "emulation.gdb", "emulation.monitor",
              "emulation.guest_ip", "emulation.bridge"):
        check(errors, warnings, profile, p, str)

    check_hex(errors, profile, "poc.sink_function")
    check_hex(errors, profile, "poc.return_site")
    check(errors, warnings, profile, "poc.padding_unit", str)
    pad = check(errors, warnings, profile, "poc.padding_count", int)
    if pad is not None and pad < 0:
        errors.append("poc.padding_count: must be >= 0")
    sc = check(errors, warnings, profile, "poc.shellcode_mode", str)
    if sc and sc not in SHELLCODE_MODES:
        errors.append("poc.shellcode_mode: %r not in %s" % (sc, sorted(SHELLCODE_MODES)))
    limit = check(errors, warnings, profile, "poc.payload_limit", int)
    if limit is not None and limit <= 0:
        errors.append("poc.payload_limit: must be > 0")
    for p in ("poc.marker", "poc.rebound", "poc.listener"):
        check(errors, warnings, profile, p, str)

    patches = check(errors, warnings, profile, "data_plane.patches", list)
    if patches is not None:
        for i, item in enumerate(patches):
            if not isinstance(item, dict):
                errors.append("data_plane.patches[%d]: expected object" % i)
                continue
            for key in ("offset", "purpose"):
                if key not in item:
                    errors.append("data_plane.patches[%d]: missing %s" % (i, key))
    check(errors, warnings, profile, "data_plane.checksum_fix", bool)

    for p in ("evidence.guest", "evidence.harness", "evidence.fidelity_notes"):
        check(errors, warnings, profile, p, str)

    for p in ("poc.sink_function", "poc.return_site", "artifacts.load_addr"):
        val = profile.get("poc", {}).get(p.split(".", 1)[1]) if p.startswith("poc.") else \
              profile.get("artifacts", {}).get(p.split(".", 1)[1])
        if isinstance(val, str) and re.match(r"^0x0+$", val):
            warnings.append("%s: zero placeholder (synthetic/example only)" % p)

    for w in warnings:
        print("[warn] " + w)
    if errors:
        for e in errors:
            print("[error] " + e)
        print("FAILED: %d error(s)" % len(errors))
        return 1

    print("OK: %s" % sys.argv[1])
    print("target: %s / %s / %s" % (
        profile["target"]["vendor"], profile["target"]["model"],
        profile["target"]["firmware_version"]))
    print("mode: %s; native_sha256: %s" % (
        profile["emulation"]["mode"], profile["artifacts"]["native_binary_sha256"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
