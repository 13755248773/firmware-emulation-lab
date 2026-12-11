#!/bin/sh
# Run a foreign-architecture vendor binary with qemu-user and its own sysroot.
#
# Usage:
#   scripts/qemu_user.sh SYSROOT BINARY [ARGS...]
#
# Example:
#   scripts/qemu_user.sh ./rootfs ./rootfs/sbin/vendor_unpacker -i fw.bin -o out/
set -eu

if [ "$#" -lt 2 ]; then
    echo "usage: $0 SYSROOT BINARY [ARGS...]" >&2
    exit 2
fi

SYSROOT="$1"
BINARY="$2"
shift 2

if [ ! -d "$SYSROOT" ]; then
    echo "sysroot is not a directory: $SYSROOT" >&2
    exit 2
fi
if [ ! -f "$BINARY" ]; then
    echo "binary not found: $BINARY" >&2
    exit 2
fi

INFO=$(file -b "$BINARY" 2>/dev/null || true)
case "$INFO" in
    *AArch64*)   QEMU=qemu-aarch64 ;;
    *ARM*)       QEMU=qemu-arm ;;
    *MIPS64*)    QEMU=qemu-mips64 ;;
    *MIPS*)      QEMU=qemu-mips ;;
    *RISC-V*)    QEMU=qemu-riscv64 ;;
    *PowerPC*64*) QEMU=qemu-ppc64 ;;
    *PowerPC*)   QEMU=qemu-ppc ;;
    *x86-64*)    QEMU=qemu-x86_64 ;;
    *80386*|*i386*) QEMU=qemu-i386 ;;
    *)           QEMU="" ;;
esac

if [ -z "$QEMU" ]; then
    echo "could not infer qemu-user target from: $INFO" >&2
    echo "set QEMU manually or inspect the binary with file/readelf" >&2
    exit 3
fi
if ! command -v "$QEMU" >/dev/null 2>&1; then
    echo "$QEMU not found; install qemu-user-static or the matching package" >&2
    exit 3
fi

export QEMU_LD_PREFIX="$SYSROOT"
export LD_LIBRARY_PATH="$SYSROOT/lib:$SYSROOT/usr/lib:$SYSROOT/lib64:$SYSROOT/usr/lib64${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"

echo "[qemu_user] $QEMU $BINARY $*" >&2
exec "$QEMU" "$BINARY" "$@"
