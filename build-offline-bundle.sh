#!/usr/bin/env bash
set -Eeuo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
OUT="${1:-$ROOT/dist}"
mkdir -p "$OUT"
OUT="$(cd "$OUT" && pwd)"
STAGE="$OUT/killshot-offline-amd64"
rm -rf "$STAGE"
mkdir -p "$STAGE/repo" "$STAGE/wheels" "$STAGE/bin" "$STAGE/debs"
(
  cd "$ROOT"
  tar --exclude=.git --exclude=dist -cf - . | tar -xf - -C "$STAGE/repo"
)
python3.13 -m pip wheel --no-deps --wheel-dir "$STAGE/wheels" donut-shellcode
GOBIN="$STAGE/bin" go install mvdan.cc/garble@latest
(
  cd "$ROOT"
  go mod vendor
  cp -a vendor "$STAGE/repo/vendor"
)
mapfile -t pkgs < <(apt-cache depends --recurse --no-recommends --no-suggests --no-conflicts --no-breaks --no-replaces --no-enhances gcc-mingw-w64-x86-64 nasm 2>/dev/null | awk '/^[[:alnum:]][[:alnum:]+.-]*$/ {print}' | sort -u)
(
  cd "$STAGE/debs"
  apt-get download "${pkgs[@]}"
)
cp "$ROOT/offline-install.sh" "$STAGE/install.sh"
chmod +x "$STAGE/install.sh" "$STAGE/bin/garble"
(
  cd "$OUT"
  tar --sort=name --mtime='UTC 2020-01-01' --owner=0 --group=0 --numeric-owner -czf killshot-offline-amd64.tar.gz killshot-offline-amd64
  sha256sum killshot-offline-amd64.tar.gz > killshot-offline-amd64.tar.gz.sha256
)
printf 'Built %s/killshot-offline-amd64.tar.gz\n' "$OUT"
