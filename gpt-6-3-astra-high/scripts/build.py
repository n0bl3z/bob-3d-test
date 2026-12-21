"""Проверка сцены и воспроизведение рендеров. Требуется Bob 1.0.3."""
from pathlib import Path
import argparse
import json
import subprocess
import time

ROOT = Path(__file__).resolve().parents[1]
VIEWS = {
    "side": "angle=0",
    "34": "angle=34",
    "detail": "angle=-31;height=0.49;distance=0.87;targetz=0.396;focusx=0.538",
}


def evaluate(*args):
    start = time.monotonic()
    command = ["bob", "eval", "--scene", "--json", "revolver.pipe", *args]
    process = subprocess.run(command, cwd=ROOT, capture_output=True, text=True)
    if process.returncode:
        raise SystemExit(process.stderr or process.stdout or process.returncode)
    result = json.loads(process.stdout)
    parts = result["parts"]
    bad = [k for k, v in parts.items() if not v["watertight"] or v["volume"] <= 0]
    warnings = result.get("warnings", [])
    print(f"Герметичные детали {len(parts) - len(bad)}/{len(parts)}, предупреждений {len(warnings)}")
    if bad or warnings:
        raise SystemExit((bad, warnings))
    print(result.get("render", ""), result.get("written", ""), round(time.monotonic()-start, 2), "с")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", nargs="?", default="check", choices=["check", "all", *VIEWS])
    parser.add_argument("--preview", action="store_true")
    options = parser.parse_args()
    evaluate()
    for view, settings in VIEWS.items():
        if options.mode not in ("all", view):
            continue
        extra = ["--preview"] if options.preview else ["--spp", "72" if view == "detail" else "96"]
        if view == "side" and not options.preview:
            extra.extend(["--out", "revolver.glb"])
        prefix = "preview" if options.preview else "render"
        evaluate("--set", settings, "--render", f"{prefix}_{view}.png", *extra)
