"""Temporary: where do frames rendered alone differ on Windows?"""
import io, sys, shutil, copy, json
from pathlib import Path
import numpy as np
from PIL import Image
sys.path[:0] = ["tests/py", "."]
import test_render as T
out = Path("dist/proof"); out.mkdir(parents=True, exist_ok=True)
pic = lambda f: np.asarray(Image.open(f).convert("RGB"), np.int16)
runs = []
for k in range(4):
    d = Path(f"dist/f{k}"); d.mkdir(parents=True, exist_ok=True)
    (d / "plan.json").write_text(json.dumps(T.R0)); print(T.walk(d, "--mute")); runs.append([pic(f) for f in sorted((d / "frame-draft").glob("*.jpg"))])
for i in range(0, 60, 3):
    print(i, [(int(np.abs(r[i] - runs[0][i]).max()), round(float(np.abs(r[i] - runs[0][i]).mean()), 3)) for r in runs[1:]])
best = max(((float(np.abs(r[i] - runs[0][i]).mean()), i, k) for k, r in enumerate(runs) for i in range(60)))
_, i, k = best; a, b = runs[0][i], runs[k][i]; print("worst", best)
Image.fromarray(np.hstack([a, b, np.clip(np.abs(a - b) * 10, 0, 255)]).astype(np.uint8)).save(out / "diff.png")
