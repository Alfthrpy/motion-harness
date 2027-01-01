"""Ulangi penilaian penonton pada video uji-kritik yang sudah disiapkan, untuk mengukur apakah model konsisten.  python tools/critic_repeat.py 2"""
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools.viewer import tonton  # noqa: E402
from tools.model_trial import D  # noqa: E402


def satu(x):
    i, u = x
    try:
        P = tonton(f"uji-kritik-{i}")
        return {"nomor": i, "ulang": u, **{k: P[k] for k in ("emosi_cocok", "aneh", "cerita", "rupiah")}}
    except (ValueError, RuntimeError) as e:
        return {"nomor": i, "ulang": u, "galat": str(e)[:200]}


with ThreadPoolExecutor(3) as k, (D / "critic-repeat.jsonl").open("a", encoding="utf8") as f:
    for h in k.map(satu, [(i, u) for u in range(2, 2 + int(sys.argv[1])) for i in range(1, 11)]):
        f.write(json.dumps(h, ensure_ascii=False) + "\n")
        f.flush()
        print(h["nomor"], h.get("emosi_cocok"), len(h.get("aneh", [])), h.get("galat", ""), flush=True)
