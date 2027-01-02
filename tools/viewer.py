"""The model as a viewer (SPEC-012 layer 2): answers things that can be checked, which are then compared with the direction.

  python tools/viewer.py <id> [--model ember]
The model only sees frames, without dialogue or direction. Its answers are notes, not decisions, until its agreement with the owner is measured.
"""
import base64
import io
import json
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools.model_trial import D, extract_json, ask_model  # noqa: E402
from stage import video  # noqa: E402

QUESTION = """Ini {n} frame berurutan dari satu video kartun, bernomor 1 sampai {n}. Jawab hanya JSON:
{{"frame": [{{"no": 1, "orang_terlihat": 2, "siapa_bicara_atau_bereaksi": "ciri singkat", "emotion": "satu dari: {emosi}", "odd": "" }}], "place": "...", "story": "satu kalimat", "confusing": ["..."]}}
Isi "aneh" hanya bila ada yang jelas rusak: wajah terpotong atau tertutup, anggota badan salah, benda menembus, gambar kosong. Bila tidak ada, biarkan kosong."""


def watch(id_, model="ember", limit=10000):
    R, E = video.load(id_, "plan.json"), json.loads((Path(__file__).resolve().parents[1] / "library/emotions.json").read_text("utf8"))
    B = [b for b in R["lines"] if b.get("text")]
    B = B[:: max(1, -(-len(B) // 10))]
    h = video.node(video.folder(id_), "--stills", ",".join(f"{b['start'] * 0.35 + b['end'] * 0.65:.2f}" for b in B))
    content = [{"type": "text", "text": QUESTION.format(n=len(B), emosi=", ".join(E))}]
    for f in h["frame"]:
        im, k = Image.open(f).convert("RGB"), io.BytesIO()
        im.thumbnail((432, 768))
        im.save(k, "JPEG", quality=85)
        content.append({"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + base64.b64encode(k.getvalue()).decode()}})
    s, u = ask_model(model, [{"role": "user", "content": content}], limit)
    J = extract_json(s)
    intended, current = {}, {}
    for i, a in enumerate(video.load(id_)["scenes"]):  # an emotion holds until replaced
        current.update(a.get("emotion") or {})
        for j, b in enumerate(a["lines"]):
            if b.get("emotion") and b.get("character"):
                current[b["character"]] = b["emotion"]
            intended[f"scenes[{i}].lines[{j}]"] = current.get(b.get("character"), "neutral")
    T = []
    for f in J.get("frame", []):
        i = int(f.get("no", 0)) - 1
        if 0 <= i < len(B):
            T.append({"at": B[i]["at"], "t": round(B[i]["start"], 2), "intent": intended[B[i]["at"]], "visible": f.get("emotion"), "odd": f.get("odd") or ""})
    H = {"id": id_, "model": model, "emotion_fits": f"{sum(x['intent'] == x['visible'] for x in T)}/{len(T)}", "odd": [x for x in T if x["odd"]], "story": J.get("story"), "place": J.get("place"), "confusing": J.get("confusing"), "details": T, "rupiah": u["rupiah"]}
    with (D / "viewer.jsonl").open("a", encoding="utf8") as c:
        c.write(json.dumps(H, ensure_ascii=False) + "\n")
    return H


if __name__ == "__main__":
    print(json.dumps(watch(sys.argv[1], *(sys.argv[3:4] if "--model" in sys.argv else [])), ensure_ascii=False, indent=1))
