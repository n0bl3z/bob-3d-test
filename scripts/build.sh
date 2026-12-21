#!/usr/bin/env bash
set -euo pipefail

scene="${1:-scenes/workbench_lamp.pipe}"
mode="${2:-final}"
name="$(basename "${scene%.pipe}")"
mkdir -p out

if [[ "$mode" == "--preview" ]]; then
  bob eval --scene --json --preview --render "out/${name}_preview.png" "$scene"
else
  bob eval --scene --json --out "out/${name}.glb" --render "out/${name}.png" "$scene"
fi
