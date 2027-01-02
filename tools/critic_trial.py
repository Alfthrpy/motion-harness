"""The critic role (T-004) and the quality checker over many stories: directions from the model trial get voice and a plan, then are checked by code and watched by the model.

  python tools/critic_trial.py <number,...> [--repeat 3]
"""
import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools.viewer import watch  # noqa: E402
from tools.model_trial import D  # noqa: E402
from stage import quality, video  # noqa: E402

L = [json.loads(x) for x in (D / "direction-deepseek.jsonl").read_text("utf8").splitlines()]
repeat = int(sys.argv[3]) if len(sys.argv) > 3 else 1
for i in map(int, sys.argv[1].split(",")):
    d, id_ = L[i], f"uji-kritik-{i}"
    video.save_direction(id_, (d.get("revision") or {}).get("result") or d["result"])
    try:
        video.prepare(id_)
        R = video.load(id_, "plan.json")
        video.node(video.folder(id_), "--report")
        T = quality.check_layout(R, video.load(id_, "report.json")) + quality.check_rhythm(R)
        h = {"task": d["task"], "total_duration": R["total_duration"], "warnings": R["warnings"][:5], "findings": [f"{x['kind']} {x.get('t', '')} {x.get('at', '')}" for x in T]}
        for _ in range(repeat):
            try:
                P = watch(id_)
                h.setdefault("viewer", []).append({k: P[k] for k in ("emotion_fits", "odd", "story", "rupiah")})
            except (ValueError, RuntimeError) as e:
                h.setdefault("viewer", []).append({"error": str(e)[:200]})
    except (ValueError, RuntimeError) as e:
        h = {"task": d["task"], "error": str(e)[:400]}
    with (D / "critic.jsonl").open("a", encoding="utf8") as f:
        f.write(json.dumps(h, ensure_ascii=False) + "\n")
    print(json.dumps(h, ensure_ascii=False)[:600], flush=True)
