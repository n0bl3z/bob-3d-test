#!/usr/bin/env python3
"""Сводка bob eval --scene --json: негерметичные детали, компоненты, предупреждения."""
import json, subprocess, sys
r = json.loads(subprocess.run(["/home/n0blz/.local/bin/bob", "eval", "--scene", "--json", *sys.argv[1:]],
                              capture_output=True, text=True).stdout)
if not r["ok"]:
    sys.exit(r["error"])
p = r["parts"]
bad = [n for n, v in p.items() if not v.get("watertight")]
multi = {n: v["components"] for n, v in p.items() if v.get("components", 1) != 1}
print(f"деталей {len(p)}, watertight {len(p) - len(bad)}, негерметичные: {bad}")
print("components != 1:", multi)
print("warnings:", json.dumps(r.get("warnings", []), ensure_ascii=False, indent=1))
