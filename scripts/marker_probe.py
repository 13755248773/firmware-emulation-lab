#!/usr/bin/env python3
"""Send a raw request and wait for a marker in guest/serial evidence.

This is a harness, not an exploit generator. You provide the request bytes; the tool sends
them to the target and polls one or more marker sources.

Usage:
    python3 scripts/marker_probe.py --target 192.0.2.10:80 --request req.bin \
        --marker-file /opt/lab/rootfs/tmp/m --serial-log /var/log/lab/serial.log \
        --marker-regex MARK

    python3 scripts/marker_probe.py --target 192.0.2.10:80 --request req.bin --send-only

Exit codes: 0 marker found (or send-only completed), 1 marker not found, 2 usage/error.
"""
import argparse
import os
import re
import socket
import sys
import time


def log(msg):
    print(msg, flush=True)


def send_request(target, request, timeout):
    host, _, port = target.rpartition(":")
    s = socket.create_connection((host, int(port)), timeout=timeout)
    s.settimeout(timeout)
    s.sendall(request)
    data = b""
    try:
        data = s.recv(4096)
    except Exception:
        pass
    s.close()
    return data


def read_tail(path, limit=1_000_000):
    try:
        size = os.path.getsize(path)
        with open(path, "rb") as f:
            if size > limit:
                f.seek(size - limit)
            return f.read().decode("utf-8", "replace")
    except OSError:
        return ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", required=True, help="host:port")
    ap.add_argument("--request", required=True, help="raw request bytes file")
    ap.add_argument("--marker-file", action="append", default=[],
                    help="file that should contain the marker (repeatable)")
    ap.add_argument("--serial-log", action="append", default=[],
                    help="serial/console log to search (repeatable)")
    ap.add_argument("--marker-regex", default="MARK")
    ap.add_argument("--timeout", type=float, default=20.0)
    ap.add_argument("--interval", type=float, default=1.0)
    ap.add_argument("--send-only", action="store_true")
    args = ap.parse_args()

    if not os.path.isfile(args.request):
        log("request file not found: %s" % args.request)
        return 2
    if not args.send_only and not (args.marker_file or args.serial_log):
        log("provide --marker-file and/or --serial-log, or use --send-only")
        return 2

    request = open(args.request, "rb").read()
    log("target=%s request=%d bytes" % (args.target, len(request)))
    resp = send_request(args.target, request, min(args.timeout, 10.0))
    log("response=%d bytes %r" % (len(resp), resp[:80]))
    if args.send_only:
        return 0

    pattern = re.compile(args.marker_regex)
    deadline = time.time() + args.timeout
    while time.time() < deadline:
        for path in args.marker_file:
            try:
                content = open(path, "r", encoding="utf-8", errors="replace").read()
            except OSError:
                content = ""
            if content and pattern.search(content):
                log("MARKER in file %s: %r" % (path, content.strip()[:200]))
                return 0
        for path in args.serial_log:
            content = read_tail(path)
            if content and pattern.search(content):
                for line in content.splitlines():
                    if pattern.search(line):
                        log("MARKER in serial %s: %r" % (path, line[-300:]))
                        return 0
        time.sleep(args.interval)
    log("marker not found within %.1fs" % args.timeout)
    return 1


if __name__ == "__main__":
    sys.exit(main())
