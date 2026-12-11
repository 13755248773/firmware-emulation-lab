#!/usr/bin/env python3
"""Log a guest serial/console source and optionally execute allowlisted commands.

Default behavior is LOG-ONLY. Command execution is an explicit lab harness for authorized
research; it is not a general-purpose remote shell.

Usage:
    python3 scripts/serial_bridge.py --source fifo:/run/guest.serial --log serial.log
    python3 scripts/serial_bridge.py --source tcp:127.0.0.1:5555 \
        --exec --allowlist allowlist.txt --log serial.log

Sources:
    /dev/pts/N, /path/to/fifo          plain file/FIFO/PTY (read)
    fifo:/path/to/fifo                 explicit FIFO
    tcp:127.0.0.1:5555                 connect to a TCP stream

The allowlist file contains one command token per line; the first whitespace-delimited
token of each incoming line must match. Lines that do not match are logged and blocked.
"""
import argparse
import os
import re
import socket
import subprocess
import sys
import time


class Source:
    def __init__(self, spec):
        self.spec = spec
        self.sock = None
        self.fh = None
        if spec.startswith("tcp:"):
            hostport = spec[4:]
            host, _, port = hostport.rpartition(":")
            self.sock = socket.create_connection((host, int(port)), timeout=10)
            self.sock.settimeout(None)
            self.fh = self.sock.makefile("rb")
        elif spec.startswith("fifo:"):
            self.fh = open(spec[5:], "rb", buffering=0)
        else:
            self.fh = open(spec, "rb", buffering=0)

    def readline(self):
        return self.fh.readline()

    def close(self):
        try:
            if self.fh:
                self.fh.close()
        finally:
            if self.sock:
                self.sock.close()


class Logger:
    def __init__(self, path):
        self.path = path
        self.fh = None
        if path and path != "-":
            self.fh = open(path, "a", encoding="utf-8", buffering=1)

    def log(self, msg):
        line = "[%s] %s" % (time.strftime("%Y-%m-%d %H:%M:%S"), msg)
        print(line, flush=True)
        if self.fh:
            self.fh.write(line + "\n")

    def close(self):
        if self.fh:
            self.fh.close()


def load_allowlist(path):
    tokens = set()
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#"):
                tokens.add(line.split()[0])
    return tokens


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", required=True)
    ap.add_argument("--log", default="-", help="log file; '-' prints to stdout")
    ap.add_argument("--exec", action="store_true",
                    help="execute allowlisted commands (lab only; default log-only)")
    ap.add_argument("--allowlist", help="file with one allowed first token per line")
    ap.add_argument("--exec-timeout", type=int, default=30)
    ap.add_argument("--max-lines", type=int, default=0)
    args = ap.parse_args()

    if args.exec and not args.allowlist:
        print("--exec requires --allowlist", file=sys.stderr)
        return 2
    allow = load_allowlist(args.allowlist) if args.allowlist else set()
    log = Logger(args.log)
    log.log("serial_bridge starting source=%s exec=%s" % (args.source, args.exec))
    if args.exec:
        log.log("WARNING: command execution enabled for allowlisted tokens only")
        log.log("allowlist: %s" % ", ".join(sorted(allow)))

    src = Source(args.source)
    count = 0
    try:
        while True:
            raw = src.readline()
            if not raw:
                time.sleep(0.2)
                continue
            line = raw.decode("utf-8", "replace").rstrip("\r\n")
            if not line:
                continue
            count += 1
            log.log("RX %r" % line)
            if not args.exec:
                continue
            token = line.split()[0] if line.split() else ""
            if token not in allow:
                log.log("BLOCKED first-token=%r (not in allowlist)" % token)
                continue
            try:
                proc = subprocess.run(
                    line, shell=True, capture_output=True, text=True,
                    timeout=args.exec_timeout
                )
                if proc.stdout:
                    log.log("OUT %s" % proc.stdout.rstrip())
                if proc.stderr:
                    log.log("ERR %s" % proc.stderr.rstrip())
                log.log("RC %d" % proc.returncode)
            except Exception as e:
                log.log("EXEC_ERROR %s" % e)
            if args.max_lines and count >= args.max_lines:
                break
    except KeyboardInterrupt:
        log.log("interrupted")
    finally:
        src.close()
        log.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
