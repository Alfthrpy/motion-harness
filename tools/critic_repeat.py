"""Repeat the viewer rating on the prepared uji-kritik videos, to measure whether the model is consistent.  python tools/critic_repeat.py 2"""
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools.viewer import watch  # noqa: E402
from tools.model_trial import D  # noqa: E402


def one(x):
    i, u = x
    try:
        P = watch(f"uji-kritik-{i}")
        return {"number": i, "repeat": u, **{k: P[k] for k in ("emotion_fits", "odd", "story", "rupiah")}}
    except (ValueError, RuntimeError) as e:
        return {"number": i, "repeat": u, "error": str(e)[:200]}


with ThreadPoolExecutor(3) as k, (D / "critic-repeat.jsonl").open("a", encoding="utf8") as f:
    for h in k.map(one, [(i, u) for u in range(2, 2 + int(sys.argv[1])) for i in range(1, 11)]):
        f.write(json.dumps(h, ensure_ascii=False) + "\n")
        f.flush()
        print(h["number"], h.get("emotion_fits"), len(h.get("odd", [])), h.get("error", ""), flush=True)
