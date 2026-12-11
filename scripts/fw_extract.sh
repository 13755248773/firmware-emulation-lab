#!/bin/sh
# Safe firmware extraction wrapper.
#
# Usage:
#   scripts/fw_extract.sh IMAGE OUTDIR [--force]
#
# The wrapper refuses to write into an existing non-empty directory unless --force is
# given. It prefers unblob, then binwalk, then 7z, and prints every command it runs.
set -eu

IMAGE=""
OUTDIR=""
FORCE=0

for arg in "$@"; do
    case "$arg" in
        --force) FORCE=1 ;;
        -*)
            echo "unknown option: $arg" >&2
            exit 2
            ;;
        *)
            if [ -z "$IMAGE" ]; then
                IMAGE="$arg"
            elif [ -z "$OUTDIR" ]; then
                OUTDIR="$arg"
            else
                echo "unexpected extra argument: $arg" >&2
                exit 2
            fi
            ;;
    esac
done

if [ -z "$IMAGE" ] || [ -z "$OUTDIR" ]; then
    echo "usage: $0 IMAGE OUTDIR [--force]" >&2
    exit 2
fi

if [ ! -f "$IMAGE" ]; then
    echo "not a file: $IMAGE" >&2
    exit 2
fi

if [ -e "$OUTDIR" ]; then
    if [ "$FORCE" -ne 1 ] && [ -n "$(find "$OUTDIR" -mindepth 1 -maxdepth 1 2>/dev/null | head -n 1)" ]; then
        echo "output directory is not empty: $OUTDIR (use --force to reuse)" >&2
        exit 2
    fi
else
    mkdir -p "$OUTDIR"
fi

echo "[fw_extract] image : $IMAGE"
echo "[fw_extract] outdir: $OUTDIR"

if command -v unblob >/dev/null 2>&1; then
    echo "[fw_extract] using unblob"
    unblob -d "$OUTDIR" "$IMAGE"
elif command -v binwalk >/dev/null 2>&1; then
    echo "[fw_extract] using binwalk -e"
    ( cd "$OUTDIR" && binwalk -e -C "$OUTDIR" "$IMAGE" )
elif command -v 7z >/dev/null 2>&1; then
    echo "[fw_extract] using 7z"
    7z x -y -o"$OUTDIR" "$IMAGE"
else
    echo "[fw_extract] no extractor found (unblob, binwalk, 7z)" >&2
    exit 3
fi

echo "[fw_extract] done. Next steps:"
echo "  - find rootfs/native binary:"
echo "      find '$OUTDIR' -maxdepth 5 -type f \\( -name busybox -o -name '*.so' -o -perm -111 \\) | head"
echo "  - identify squashfs/cpio candidates, then use unsquashfs/cpio explicitly"
echo "  - record tool provenance and hashes before analysis"
