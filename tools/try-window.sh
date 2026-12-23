#!/bin/sh
# Opens the packed program on a virtual display and fails unless it draws something and keeps running. For Linux builds.
# usage: tools/try-window.sh PROGRAM PICTURE.png
set -eu
sudo apt-get install -y -qq --no-install-recommends xvfb x11-apps imagemagick mesa-vulkan-drivers fonts-dejavu-core >/dev/null
Xvfb :9 -screen 0 1200x840x24 >/dev/null 2>&1 &
export DISPLAY=:9
unset WAYLAND_DISPLAY
sleep 2
"$1" "$PWD" > window.log 2>&1 &
pid=$!
sleep 10
cat window.log
kill -0 $pid
xwd -root -silent | convert xwd:- "$2"
kill $pid
mean=$(identify -format '%[fx:int(mean*10000)]' "$2")
echo "brightness $mean of 10000"
[ "$mean" -gt 200 ]
