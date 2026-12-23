#!/bin/sh
# Installs what building on Ubuntu 24.04 or newer needs, apart from Blood itself.
set -eu
sudo apt-get update -qq
sudo apt-get install -y -qq --no-install-recommends clang-20 lld-20 patchelf unzip curl \
  libwayland-dev libxkbcommon-dev libxcb1-dev libxcb-randr0-dev libfreetype-dev libharfbuzz-dev libfontconfig-dev
v=v29.0.1.1
case $(uname -m) in
  x86_64) sum=95a4d90c071005a98d03eab348beaa6b07e16eb00d1dcdb9f8348f75eb97ec5a ;;
  aarch64) sum=015fcdf1dbae82e614a783cc38017e5399ae0927a889fe9b69c9b664bc61b47a ;;
esac
tmp=$(mktemp -d)
get() { curl -fsSL --retry 3 -o "$tmp/$1" "$2"; }
get wgpu.zip "https://github.com/gfx-rs/wgpu-native/releases/download/$v/wgpu-linux-$(uname -m)-release.zip"
echo "$sum  $tmp/wgpu.zip" | sha256sum -c -
get wgpu-native-mit.txt "https://raw.githubusercontent.com/gfx-rs/wgpu-native/$v/LICENSE.MIT"
get wgpu-native-apache.txt "https://raw.githubusercontent.com/gfx-rs/wgpu-native/$v/LICENSE.APACHE"
unzip -q "$tmp/wgpu.zip" -d "$tmp/wgpu"
sudo mkdir -p /usr/local/include/webgpu /usr/local/share/licenses/wgpu-native
sudo cp "$tmp"/wgpu/include/webgpu/*.h /usr/local/include/webgpu/
sudo cp "$tmp/wgpu/lib/libwgpu_native.so" /usr/local/lib/
sudo cp "$tmp"/wgpu-native-*.txt /usr/local/share/licenses/wgpu-native/
sudo ldconfig
rm -rf "$tmp"
