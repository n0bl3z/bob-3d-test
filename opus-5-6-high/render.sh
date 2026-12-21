#!/usr/bin/env bash
# Проверка, экспорт GLB и финальные рендеры: ./render.sh [spp]
set -euo pipefail
cd "$(dirname "$0")"
[ -f textures/bench.hdr ] || python3 textures/gen_textures.py
bob eval --scene --json --out revolver.glb revolver.pipe > eval.json
spp="${1:-96}"
for v in "0 side" "1 34" "2 right" "3 34_left"; do
  set -- $v
  bob eval --json --spp "$spp" --size 1280x720 --set "view=$1" --render "render_$2.png" revolver.pipe | grep -oE '"render":"[^"]*"' | sed "s/^/$2 /"
done
