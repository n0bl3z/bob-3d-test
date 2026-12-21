#!/usr/bin/env python3
"""Ищет висящие детали: всё, что по касанию поверхностей не связано с верстаком, стеной или полом.
Usage: ./floating.py scene.glb"""
import json, struct, sys
import numpy as np

TOL, STEP = 0.0005, 0.00035  # м: кубик касания (реальный зазор до ~1 мм не ловится) и шаг выборки точек
b = open(sys.argv[1], "rb").read()
n = struct.unpack_from("<I", b, 12)[0]
g = json.loads(b[20:20 + n])
data = b[28 + n:]

def acc(i):
    a = g["accessors"][i]
    v = g["bufferViews"][a["bufferView"]]
    dt = {5126: "<f4", 5125: "<u4", 5123: "<u2"}[a["componentType"]]
    k = {"SCALAR": 1, "VEC3": 3}[a["type"]]
    return np.frombuffer(data, dt, a["count"] * k, v.get("byteOffset", 0) + a.get("byteOffset", 0)).reshape(-1, k)

rng = np.random.default_rng(0)
parts = {}
for node in g["nodes"]:
    if "mesh" not in node:
        continue
    pts = []
    for p in g["meshes"][node["mesh"]]["primitives"]:
        v = acc(p["attributes"]["POSITION"]).astype(float)
        t = v[acc(p["indices"]).reshape(-1, 3)]
        area = np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1) / 2
        cnt = np.minimum((area / STEP**2).astype(int) + 3, 60000)
        idx = np.repeat(np.arange(len(t)), cnt)
        r = rng.random((len(idx), 2))
        r[r.sum(1) > 1] = 1 - r[r.sum(1) > 1]
        e = t[idx]
        pts += [v, e[:, 0] + r[:, :1] * (e[:, 1] - e[:, 0]) + r[:, 1:] * (e[:, 2] - e[:, 0])]
    parts[node["name"]] = np.vstack(pts)

names = list(parts)
lo = {k: v.min(0) - TOL for k, v in parts.items()}
hi = {k: v.max(0) + TOL for k, v in parts.items()}
# без scipy: точки раскладываются по кубикам со стороной TOL, касание = общий или соседний кубик
def key(c):
    c = c + 20000
    return (c[..., 0] * 40000 + c[..., 1]) * 40000 + c[..., 2]
cells = {k: np.unique(np.floor(v / TOL).astype(np.int64), axis=0) for k, v in parts.items()}
keys = {k: key(v) for k, v in cells.items()}
near = np.array([(x, y, z) for x in (-1, 0, 1) for y in (-1, 0, 1) for z in (-1, 0, 1)])
root = {k: k for k in names}
def find(k):
    while root[k] != k:
        root[k] = root[root[k]]
        k = root[k]
    return k
for i, a in enumerate(names):
    for c in names[i + 1:]:
        if find(a) == find(c) or (lo[a] > hi[c]).any() or (lo[c] > hi[a]).any():
            continue
        small, big = sorted((a, c), key=lambda k: len(cells[k]))
        if np.isin(key(cells[small][:, None] + near), keys[big]).any():
            root[find(a)] = find(c)

anchors = {find(k) for k in ("table", "wall") if k in root}
loose = {}
for k in names:
    if find(k) not in anchors:
        loose.setdefault(find(k), []).append(k)
print(f"деталей {len(names)}, висящих групп: {len(loose)}")
for group in loose.values():
    print("  ", group)
