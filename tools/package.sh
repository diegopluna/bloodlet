#!/bin/sh
# Packs the built program into dist: a disk image with Bloodlet.app on macOS, a .tar.gz on Linux. No Developer ID.
# usage: tools/package.sh    (after building ./bloodlet; macOS also needs dmgbuild, or uvx to fetch it)
set -eu
cd "$(dirname "$0")/.."
version=$(sed -n 's/^ *version: "\(.*\)"/\1/p' package.blood)
case $(uname -m) in aarch64 | arm64) arch=arm64 ;; *) arch=$(uname -m) ;; esac
blood_home=${BLOOD_HOME:-$HOME/.blood}/default

# Copies the pictures and licences that every build carries into the folder $1.
fill() {
  mkdir -p "$1/licenses"
  cp -R art "$1/art"
  cp LICENSE "$1/licenses/bloodlet.txt"
  cp "$blood_home/LICENSE" "$1/licenses/blood.txt"
  cp "$blood_home/THIRD-PARTY-NOTICES.md" "$1/licenses/blood-third-party.md"
}

if [ "$(uname -s)" = Darwin ]; then
  name=bloodlet-$version-macos-$arch
  app=dist/$name/Bloodlet.app
  rm -rf "dist/$name" "dist/$name.dmg"
  mkdir -p "$app/Contents/MacOS" "$app/Contents/Resources" "dist/$name/Bloodlet.iconset"
  sed "s/@VERSION@/$version/" tools/mac/Info.plist > "$app/Contents/Info.plist"
  cp bloodlet "$app/Contents/MacOS/bloodlet"
  chmod 755 "$app/Contents/MacOS/bloodlet"
  fill "$app/Contents/Resources"
  for s in 16 32 128 256 512; do
    sips -z $s $s icon/bloodlet.png --out "dist/$name/Bloodlet.iconset/icon_${s}x${s}.png" > /dev/null
    sips -z $((s * 2)) $((s * 2)) icon/bloodlet.png --out "dist/$name/Bloodlet.iconset/icon_${s}x${s}@2x.png" > /dev/null
  done
  iconutil -c icns "dist/$name/Bloodlet.iconset" -o "$app/Contents/Resources/Bloodlet.icns"
  xattr -cr "$app"
  # Not a signature by anyone. Without this seal, macOS calls a downloaded app damaged and offers no way to open it.
  codesign --force --sign - "$app"
  if command -v dmgbuild > /dev/null; then dmgbuild=dmgbuild; else dmgbuild="uvx dmgbuild@1.6.5"; fi
  $dmgbuild -s tools/mac/dmg.py -D app="$app" -D icon="$app/Contents/Resources/Bloodlet.icns" Bloodlet "dist/$name.dmg"
  echo "dist/$name.dmg"
else
  name=bloodlet-$version-linux-$arch
  out=dist/$name
  rm -rf "$out" "$out.tar.gz"
  mkdir -p "$out/lib"
  cp bloodlet README.md tools/linux/bloodlet.desktop "$out/"
  chmod 755 "$out/bloodlet"
  cp icon/bloodlet.png "$out/bloodlet.png"
  fill "$out"
  # The graphics library isn't in any distribution, so it travels along.
  cp /usr/local/lib/libwgpu_native.so "$out/lib/"
  cp /usr/local/share/licenses/wgpu-native/* "$out/licenses/"
  patchelf --set-rpath '$ORIGIN/lib' "$out/bloodlet"
  tar -C dist -czf "$out.tar.gz" "$name"
  echo "$out.tar.gz"
fi
