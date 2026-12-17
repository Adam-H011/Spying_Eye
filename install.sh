#!/usr/bin/env bash
(
set -euo pipefail
umask 077
fail(){ printf 'Spying Eye: %s\n' "$*" >&2; exit 1; }
[[ $(uname -s) == Linux ]] || fail "Use install.ps1 on Windows."
for tool in curl openssl sha256sum awk mktemp; do command -v "$tool" >/dev/null || fail "Missing $tool"; done
case ${1:-} in ""|--non-interactive) ;; *) fail "Usage: bash install.sh [--non-interactive]";; esac
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
cat > "$tmp/key.pem" <<'KEY'
-----BEGIN PUBLIC KEY-----
MIIBojANBgkqhkiG9w0BAQEFAAOCAY8AMIIBigKCAYEAxRh3taaaV2crKROuOA7G
WZxOsWMwUxToocCE918h2x+JRDk80TIt43dQ8uZ3mnlNcRqRCRAHE8EXcjL6Mkc3
KVQj8/16bwEGKTd7Ec20eOyrOEOHh2Jb1vzT+rUo7DdorWCOFUYJ1wWDDOTm8cex
Sg5vx2h1+ZaWpOW4EANiReydWY5aDRjM64qDlqDHbw83G0wxddU4KbyseUxqoR52
HOYRumAJqDRt/MLDiuo4NsVOWhTsJ+Xcy6NpkT2lHpkcBJn6xYb3Fu908XJI3Xkw
xvdcA/KiqXr3TXmloGPPGKG+QdUUUZL+44tXpVnacC2WBXwjgq5qZ+tHzRULxkfx
BT2sJ3oCWYayJboFdwJeDoG1c+PX235UAQhc22VxB40UfPioq5ulEBRpfeAomldq
hSHQWXBDt9ebjrC8U14fFwqjJx2WtlNaqyizoJlRub6VgD6oIntVVh4JFDAguksp
zza9vV0ppuKp+IHb0YU4SgZ7nNX+OyWLMSgzI5WzTC4VAgMBAAE=
-----END PUBLIC KEY-----
KEY
base=https://github.com/Adam-H011/Spying_Eye/releases
get(){ curl --proto '=https' --proto-redir '=https' -fsSL --max-time 120 --max-filesize 100663296 "$base/$1/$2" -o "$tmp/$2"; }
get latest/download SHA256SUMS
get latest/download SHA256SUMS.sig
openssl dgst -sha256 -verify "$tmp/key.pem" -signature "$tmp/SHA256SUMS.sig" "$tmp/SHA256SUMS" || fail 'Invalid release signature'
read -r marker repo tag extra < "$tmp/SHA256SUMS"
[[ $marker == '#' && $repo == Adam-H011/Spying_Eye && $tag =~ ^v[0-9]+\.[0-9]+\.[0-9]+$ && -z $extra ]] || fail 'Invalid stable release'
if [[ $(uname -m) == x86_64 ]] && (getconf GNU_LIBC_VERSION >/dev/null 2>&1); then
    asset=Spying-Eye-Linux-x64
    cmd=("$tmp/$asset")
else
    command -v python3 >/dev/null || fail 'Python 3.9+ is required on this platform'
    asset=spying-eye.pyz
    cmd=(python3 "$tmp/$asset")
fi
hash=$(awk -v name="$asset" '$2==name {print $1}' "$tmp/SHA256SUMS")
[[ $hash =~ ^[a-f0-9]{64}$ ]] || fail 'Missing checksum'
get "download/$tag" "$asset"
printf '%s  %s\n' "$hash" "$tmp/$asset" | sha256sum -c -
chmod 700 "$tmp/$asset"
if [[ ${1:-} == --non-interactive ]]; then
    "${cmd[@]}" install --non-interactive
else
    "${cmd[@]}" install </dev/tty
fi
)
