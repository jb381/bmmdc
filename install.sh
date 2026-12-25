#!/bin/sh
# bmmdc universal installer (macOS arm64, Linux x86_64, Linux arm64)
# Usage:
#   curl -fsSL https://raw.githubusercontent.com/jb381/bmmdc/main/install.sh | sh
#   BMMDC_VERSION=v0.4.0 BMMDC_INSTALL_DIR=/usr/local/bin sh install.sh
set -eu

REPO="jb381/bmmdc"
INSTALL_DIR="${BMMDC_INSTALL_DIR:-$HOME/.local/bin}"

need_cmd() {
    if ! command -v "$1" >/dev/null 2>&1; then
        echo "error: required command '$1' not found" >&2
        exit 1
    fi
}

need_cmd curl
need_cmd tar

OS="$(uname -s)"
ARCH="$(uname -m)"

case "${OS}:${ARCH}" in
    Darwin:arm64|Darwin:aarch64)
        TARGET="macos-arm64"
        ;;
    Linux:x86_64|Linux:amd64)
        TARGET="linux-x86_64"
        ;;
    Linux:aarch64|Linux:arm64)
        TARGET="linux-arm64"
        ;;
    *)
        echo "error: unsupported platform '${OS}/${ARCH}'." >&2
        echo "Prebuilt binaries are published for macos-arm64, linux-x86_64, and linux-arm64." >&2
        echo "Build from source with Blood: https://github.com/${REPO}#build-from-source" >&2
        exit 1
        ;;
esac

if [ -n "${BMMDC_VERSION:-}" ]; then
    TAG="$BMMDC_VERSION"
else
    LATEST_URL="$(curl -fsSLI -o /dev/null -w '%{url_effective}' "https://github.com/${REPO}/releases/latest")"
    TAG="${LATEST_URL##*/}"
    if [ -z "$TAG" ] || [ "$TAG" = "latest" ]; then
        echo "error: could not resolve latest bmmdc release tag" >&2
        exit 1
    fi
fi

ARCHIVE="bmmdc-${TAG}-${TARGET}.tar.gz"
BASE_URL="https://github.com/${REPO}/releases/download/${TAG}"

TMPDIR="$(mktemp -d)"
trap 'rm -rf "$TMPDIR"' EXIT INT TERM

echo "Downloading bmmdc ${TAG} (${TARGET})..."
curl -fsSL --retry 3 "${BASE_URL}/${ARCHIVE}" -o "${TMPDIR}/${ARCHIVE}"
curl -fsSL --retry 3 "${BASE_URL}/SHA256SUMS.txt" -o "${TMPDIR}/SHA256SUMS.txt"

EXPECTED="$(awk -v file="$ARCHIVE" '$2 == file { print $1 }' "${TMPDIR}/SHA256SUMS.txt")"
if [ -n "$EXPECTED" ]; then
    if command -v sha256sum >/dev/null 2>&1; then
        ACTUAL="$(sha256sum "${TMPDIR}/${ARCHIVE}" | awk '{ print $1 }')"
    elif command -v shasum >/dev/null 2>&1; then
        ACTUAL="$(shasum -a 256 "${TMPDIR}/${ARCHIVE}" | awk '{ print $1 }')"
    else
        ACTUAL=""
    fi
    if [ -n "$ACTUAL" ] && [ "$ACTUAL" != "$EXPECTED" ]; then
        echo "error: SHA-256 mismatch for ${ARCHIVE}" >&2
        echo "  expected: ${EXPECTED}" >&2
        echo "  actual:   ${ACTUAL}" >&2
        exit 1
    fi
fi

tar -xzf "${TMPDIR}/${ARCHIVE}" -C "${TMPDIR}"
mkdir -p "${INSTALL_DIR}"
install -m 0755 "${TMPDIR}/bmmdc" "${INSTALL_DIR}/bmmdc"

echo "Installed bmmdc $("${INSTALL_DIR}/bmmdc" --version) to ${INSTALL_DIR}/bmmdc"

case ":${PATH}:" in
    *":${INSTALL_DIR}:"*) ;;
    *)
        echo ""
        echo "Add ${INSTALL_DIR} to your PATH:"
        echo "  export PATH=\"${INSTALL_DIR}:\$PATH\""
        ;;
esac
