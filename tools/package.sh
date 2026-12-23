#!/bin/sh
# Packs the built program and its pictures into dist/bloodlet-VERSION-OS-ARCH.tar.gz, unsigned.
# usage: tools/package.sh [VERSION]    (after building ./bloodlet)
set -eu
cd "$(dirname "$0")/.."
version=${1:-$(sed -n 's/^ *version: "\(.*\)"/\1/p' package.blood)}
case $(uname -s) in Darwin) os=macos ;; *) os=linux ;; esac
case $(uname -m) in aarch64 | arm64) arch=arm64 ;; *) arch=$(uname -m) ;; esac
name=bloodlet-$version-$os-$arch
out=dist/$name
rm -rf "$out"
mkdir -p "$out/licenses"
cp bloodlet README.md "$out/"
cp -R art "$out/art"
chmod 755 "$out/bloodlet"
blood_home=${BLOOD_HOME:-$HOME/.blood}/default
cp "$blood_home/LICENSE" "$out/licenses/blood.txt"
cp "$blood_home/THIRD-PARTY-NOTICES.md" "$out/licenses/blood-third-party.md"
if [ $os = linux ]; then
  # The graphics library isn't in any distribution, so it travels along.
  mkdir "$out/lib"
  cp /usr/local/lib/libwgpu_native.so "$out/lib/"
  cp /usr/local/share/licenses/wgpu-native/* "$out/licenses/"
  patchelf --set-rpath '$ORIGIN/lib' "$out/bloodlet"
fi
COPYFILE_DISABLE=1 tar -C dist -czf "$out.tar.gz" "$name"
echo "$out.tar.gz"
