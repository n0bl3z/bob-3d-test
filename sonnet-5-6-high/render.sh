#!/usr/bin/env bash
# Проверка геометрии, экспорт GLB и финальные рендеры. bg=-1 переносит стену за -Y для камер со стороны +Y.
set -euo pipefail
cd "$(dirname "$0")"
BOB=${BOB:-/home/n0blz/.local/bin/bob}
r() { # <файл> [--set ...]
  local out=$1; shift
  local start=$SECONDS
  "$BOB" eval --scene --size 1280x720 --spp 160 "$@" --render "$out" revolver.pipe >/dev/null
  echo "$out: $((SECONDS - start)) s"
}
./check.py revolver.pipe
"$BOB" eval --scene --out revolver.glb revolver.pipe >/dev/null
./floating.py revolver.glb
r render_side.png
r render_34.png --set 'cam=(-0.60,0.49,0.35)' --set 'tgt=(0.0,0,0.119)' --set fov=21.5 --set bg=-1
r render_34_left.png --set 'cam=(-0.62,-0.48,0.29)' --set 'tgt=(-0.005,0,0.116)' --set fov=22
r render_right.png --set 'cam=(0.0,0.95,0.30)' --set bg=-1
