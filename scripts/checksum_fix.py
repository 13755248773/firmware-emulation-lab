#!/usr/bin/env python3
"""Fix L3/L4 checksums for frames that a lab guest emits with invalid offload checksums.

Many vendor guests assume hardware checksum offload; under emulation their TCP/UDP checksums
can be invalid, so the layer-1 kernel drops the frames. This tool sniffs frames on one
interface, recomputes the IP and TCP/UDP checksums when needed, and injects the corrected
frame through another interface (typically a veth peer enslaved to the same bridge).

Usage:
    sudo python3 scripts/checksum_fix.py --in-iface tap0 --out-iface veth-peer

Requires root and AF_PACKET support (Linux).
"""
import argparse
import hashlib
import socket
import struct
import sys
import time


def cksum(data):
    if len(data) % 2:
        data += b"\x00"
    s = 0
    for i in range(0, len(data), 2):
        s += (data[i] << 8) | data[i + 1]
        s = (s & 0xFFFF) + (s >> 16)
    s = (s & 0xFFFF) + (s >> 16)
    return (~s) & 0xFFFF


def fix(frame, proto_filter):
    f = bytearray(frame)
    if len(f) < 34 or f[12:14] != b"\x08\x00":
        return None
    ihl = (f[14] & 0x0F) * 4
    proto = f[23]
    if proto_filter and proto != proto_filter:
        return None
    if proto not in (6, 17):
        return None
    total = struct.unpack(">H", f[16:18])[0]
    if ihl < 20 or total < ihl or 14 + total > len(f):
        return None

    ip_ok = cksum(bytes(f[14:14 + ihl])) == 0
    need = not ip_ok
    f[24] = f[25] = 0
    ipc = cksum(bytes(f[14:14 + ihl]))
    f[24] = (ipc >> 8) & 0xFF
    f[25] = ipc & 0xFF

    off = 14 + ihl
    l4len = total - ihl
    if proto == 6:
        if l4len < 20 or off + l4len > len(f):
            return None
        stored = struct.unpack(">H", f[off + 16:off + 18])[0]
        if stored == 0:
            return None
        pseudo = bytes(f[26:30]) + bytes(f[30:34]) + b"\x00\x06" + struct.pack(">H", l4len)
        seg = bytearray(f[off:off + l4len])
        seg[16] = seg[17] = 0
        correct = cksum(pseudo + bytes(seg))
        if stored != correct:
            need = True
            f[off + 16] = (correct >> 8) & 0xFF
            f[off + 17] = correct & 0xFF
    else:
        if l4len < 8 or off + l4len > len(f):
            return None
        stored = struct.unpack(">H", f[off + 6:off + 8])[0]
        if stored == 0:
            return None
        pseudo = bytes(f[26:30]) + bytes(f[30:34]) + b"\x00\x11" + struct.pack(">H", l4len)
        seg = bytearray(f[off:off + l4len])
        seg[6] = seg[7] = 0
        correct = cksum(pseudo + bytes(seg))
        if stored != correct:
            need = True
            f[off + 6] = (correct >> 8) & 0xFF
            f[off + 7] = correct & 0xFF
    return bytes(f) if need else None


def log(msg):
    sys.stderr.write(msg + "\n")
    sys.stderr.flush()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--in-iface", required=True)
    ap.add_argument("--out-iface", required=True)
    ap.add_argument("--proto", choices=["tcp", "udp", "both"], default="both")
    ap.add_argument("--dedupe-window", type=float, default=1.0)
    args = ap.parse_args()

    proto_filter = {"both": 0, "tcp": 6, "udp": 17}[args.proto]
    sniff = socket.socket(socket.AF_PACKET, socket.SOCK_RAW, socket.htons(3))
    sniff.bind((args.in_iface, 0))
    tx = socket.socket(socket.AF_PACKET, socket.SOCK_RAW)
    tx.bind((args.out_iface, 0))
    log("checksum_fix: sniff=%s inject=%s proto=%s" %
        (args.in_iface, args.out_iface, args.proto))

    seen = {}
    while True:
        try:
            pkt, _ = sniff.recvfrom(65536)
        except OSError as e:
            log("recv error: %s" % e)
            time.sleep(1)
            continue
        fixed = fix(pkt, proto_filter)
        if not fixed:
            continue
        h = hashlib.md5(pkt).hexdigest()
        now = time.time()
        if h in seen and now - seen[h] < args.dedupe_window:
            continue
        seen[h] = now
        if len(seen) > 4096:
            seen = {k: v for k, v in seen.items() if now - v < 5}
        try:
            tx.send(fixed)
            proto = "TCP" if fixed[23] == 6 else "UDP"
            off = 14 + (fixed[14] & 0x0F) * 4
            sport = struct.unpack(">H", fixed[off:off + 2])[0]
            dport = struct.unpack(">H", fixed[off + 2:off + 4])[0]
            log("FIX %s %d->%d %d bytes" % (proto, sport, dport, len(fixed)))
        except OSError as e:
            log("send error: %s" % e)


if __name__ == "__main__":
    sys.exit(main())
