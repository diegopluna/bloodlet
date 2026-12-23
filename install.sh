#!/bin/sh
# Installs the latest Bloodlet, or updates it:
#   curl -fsSL https://raw.githubusercontent.com/diegopluna/bloodlet/main/install.sh | sh
# macOS: Bloodlet.app in /Applications, or in ~/Applications if that one isn't yours to change.
# Linux: ~/.local/share/bloodlet, and an entry in the app menu.
# Both: a `bloodlet` command in ~/.local/bin. It never asks for a password.
set -eu

id=io.github.diegopluna.bloodlet
releases=https://github.com/diegopluna/bloodlet/releases

say() { printf '%s\n' "$*"; }
fail() { printf 'Bloodlet was not installed: %s\n' "$*" >&2; exit 1; }
fetch() { curl -fsSL --retry 3 -o "$2" "$1"; }

# Stops unless the program in $1 starts here.
try_out() {
  mkdir -p "$tmp/empty"
  "$1" list "$tmp/empty" > "$tmp/log" 2>&1 || { cat "$tmp/log" >&2; fail "it doesn't start on this computer. $2"; }
}

# Makes the `bloodlet` command point at $1, unless the name is taken by something else.
link() {
  bin=$HOME/.local/bin
  mkdir -p "$bin"
  if [ -L "$bin/bloodlet" ] || [ ! -e "$bin/bloodlet" ]; then
    ln -sf "$1" "$bin/bloodlet"
  else
    say "Left $bin/bloodlet alone, because it isn't a link."
    return
  fi
  case ":$PATH:" in
    *":$bin:"*) say "In a terminal: bloodlet" ;;
    *) say "In a terminal: ~/.local/bin/bloodlet (that folder isn't in your PATH)" ;;
  esac
}

install_mac() {
  mkdir "$tmp/disk"
  hdiutil attach -quiet -nobrowse -readonly -mountpoint "$tmp/disk" "$tmp/$file" || fail "the disk image didn't open"
  mounted=yes
  codesign --verify --deep --strict "$tmp/disk/Bloodlet.app" || fail "the app is damaged"
  try_out "$tmp/disk/Bloodlet.app/Contents/MacOS/bloodlet" ""
  apps=/Applications
  [ -w "$apps" ] || apps=$HOME/Applications
  # An older copy stays where it is, so there is never a second one.
  [ ! -d "$HOME/Applications/Bloodlet.app" ] || apps=$HOME/Applications
  app=$apps/Bloodlet.app
  if [ -e "$app" ]; then
    [ "$(plutil -extract CFBundleIdentifier raw "$app/Contents/Info.plist" 2> /dev/null)" = "$id" ] ||
      fail "$app is a different app"
    [ -w "$app" ] || fail "$app belongs to another user"
  fi
  mkdir -p "$apps"
  new=$apps/.Bloodlet-new-$$.app
  ditto "$tmp/disk/Bloodlet.app" "$new" || fail "it couldn't be copied to $apps"
  rm -rf "$app"
  mv "$new" "$app"
  new=''
  say "Installed Bloodlet $version in $apps."
  say "Open it from Spotlight or your Applications folder."
  link "$app/Contents/MacOS/bloodlet"
}

install_linux() {
  tar -xzf "$tmp/$file" -C "$tmp"
  got=$tmp/bloodlet-$version-$system
  try_out "$got/bloodlet" "It needs glibc 2.38 or newer and the libraries listed at https://github.com/diegopluna/bloodlet#linux"
  data=${XDG_DATA_HOME:-$HOME/.local/share}
  home=$data/bloodlet
  if [ -e "$home" ] && [ ! -f "$home/bloodlet.desktop" ]; then fail "$home holds something else"; fi
  mkdir -p "$data/applications"
  new=$data/.bloodlet-new-$$
  cp -R "$got" "$new" || fail "it couldn't be copied to $data"
  rm -rf "$home"
  mv "$new" "$home"
  new=''
  sed -e "s|^Exec=.*|Exec=\"$home/bloodlet\"|" -e "s|^Icon=.*|Icon=$home/bloodlet.png|" \
    "$home/bloodlet.desktop" > "$data/applications/bloodlet.desktop"
  say "Installed Bloodlet $version in $home."
  say "Open it from your app menu."
  link "$home/bloodlet"
}

main() {
  [ "$(id -u)" != 0 ] || [ -n "${CI:-}" ] || fail "run it as yourself, without sudo"
  case $(uname -s)-$(uname -m) in
    Darwin-arm64) system=macos-arm64 ;;
    Darwin-*)
      [ "$(sysctl -n hw.optional.arm64 2> /dev/null)" = 1 ] || fail "it needs a Mac with Apple silicon"
      system=macos-arm64 ;;
    Linux-x86_64) system=linux-x86_64 ;;
    Linux-aarch64 | Linux-arm64) system=linux-arm64 ;;
    *) fail "there is no build for $(uname -s) on $(uname -m)" ;;
  esac
  if [ "$system" = macos-arm64 ]; then
    [ "$(sw_vers -productVersion | cut -d. -f1)" -ge 15 ] || fail "it needs macOS 15 or newer"
  fi

  tmp=$(mktemp -d)
  mounted=''
  new=''
  trap '[ -z "$mounted" ] || hdiutil detach -quiet "$tmp/disk" || true; [ -z "$new" ] || rm -rf "$new"; rm -rf "$tmp"' EXIT
  trap 'exit 1' INT TERM HUP

  # BLOODLET_FROM is for trying builds that aren't released, such as file:///path/to/dist
  fetch "${BLOODLET_FROM:-$releases/latest/download}/SHA256SUMS.txt" "$tmp/sums" || fail "the latest release can't be reached"
  line=$(grep -- "-$system\." "$tmp/sums") || fail "the latest release has no build for $system"
  file=${line##* }
  version=${file#bloodlet-}
  version=${version%%-*}
  say "Downloading Bloodlet $version..."
  fetch "${BLOODLET_FROM:-$releases/download/v$version}/$file" "$tmp/$file" || fail "the download stopped"
  if command -v sha256sum > /dev/null; then sum=$(sha256sum "$tmp/$file"); else sum=$(shasum -a 256 "$tmp/$file"); fi
  [ "${sum%% *}" = "${line%% *}" ] || fail "the download doesn't match its checksum"

  if [ "$system" = macos-arm64 ]; then install_mac; else install_linux; fi
}

# Last, so a download that stops halfway runs nothing.
main
