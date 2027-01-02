"""Temporary: what differs when a render starts in the middle on Windows?"""
import json, os, sys
from pathlib import Path
import numpy as np
from PIL import Image
sys.path[:0] = ["tests/py", "."]
import test_render as T
out = Path("dist/proof"); out.mkdir(parents=True, exist_ok=True)
pic = lambda f: np.asarray(Image.open(f).convert("RGB"), np.int16)
n = 0
def go(*a, plan=T.R0, **env):
    global n
    n += 1; d = Path(f"dist/f{n}"); d.mkdir(parents=True, exist_ok=True); (d / "plan.json").write_text(json.dumps(plan))
    os.environ.update(env); T.walk(d, "--mute", *a)
    for k in env: del os.environ[k]
    return [pic(f) for f in T.ordered(d)]
far = lambda a, b: [(int(np.abs(x - y).max()), round(float(np.abs(x - y).mean()), 3)) for x, y in zip(a, b)]
part = ("--from", 1, "--to", 1.2)
for name, env in (("gpu", {}), ("software", {"STAGE_GPU": "0"})):
    full, one = go(**env), go("--workers", 1, **env)
    print(name, "workers 1 vs many", [(i, *x) for i, x in enumerate(far(one, full)) if x[0]])
    a, b = go(*part, **env), go(*part, **env)
    print(name, "part vs part", far(a, b)); print(name, "part vs full", far(a, full[15:18]), "vs one", far(a, one[15:18]))
    if far(a, full[15:18])[0][0]:
        x, y = full[15], a[0]; Image.fromarray(np.hstack([x, y, np.clip(np.abs(x - y) * 10, 0, 255)]).astype(np.uint8)).resize((1350, 800), 0).save(out / f"{name}.png")
