#!/usr/bin/env bash
set -Eeuo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
[[ $(uname -m) == x86_64 ]] || { echo 'This bundle is for Linux amd64.' >&2; exit 1; }
[[ $(id -u) -eq 0 ]] || exec sudo bash "$0" "$@"
command -v python3.13 >/dev/null || { echo 'python3.13 is required by this bundle.' >&2; exit 1; }
command -v go >/dev/null || { echo 'Go is required (1.24+; your 1.26.8 is supported).' >&2; exit 1; }
apt-get install -y --no-download "$ROOT"/debs/*.deb
python3.13 -m pip install --no-index --find-links "$ROOT/wheels" --break-system-packages donut-shellcode
install -m 0755 "$ROOT/bin/garble" /usr/local/bin/garble
rm -rf /opt/killshot
mkdir -p /opt/killshot
cp -a "$ROOT/repo"/. /opt/killshot/
cat >/usr/local/bin/killshot <<'EOF'
#!/usr/bin/env bash
exec /opt/killshot/killshot.sh "$@"
EOF
chmod 0755 /usr/local/bin/killshot /opt/killshot/killshot.sh
printf '\nKillshot offline install complete.\n'
python3.13 -c 'import donut; print("[+] donut: ready")'
go version
garble -version
x86_64-w64-mingw32-gcc --version | sed -n '1p'
killshot doctor
