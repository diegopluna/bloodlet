#!/bin/zsh
# Renders every picture and packs them into ../art. Takes about 20 minutes on an M4 Pro.
# usage: PYTHON=path/to/python3.11 ./all.sh
set -e
cd "$(dirname "$0")"; P=${PYTHON:-python3.11}; mkdir -p out
for k in muscle fat gut rot scab; do
  $P plates.py $k 1.0 1 shape; $P plates.py $k 1.0 220
  [ $k = scab ] || $P plates.py $k 1.0 220 flood
done
$P eye.py lids 128; $P eye.py balls 72; $P drip.py drips title smear splats gobs
$P export.py ../art
$P icon.py && cp out/icon.png ../icon/bloodlet.png; $P dmg.py ../icon
