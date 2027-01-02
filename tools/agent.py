"""A cheap-model agent holding the stage tools, from one sentence to MP4.

  python tools/agent.py <id> "<request>" [--model deepseek|ember] [--steps 40] [--forget 8] [--limit 10000]
--forget N erases the whole conversation after step N, to prove the work can continue from files (SPEC-010).
"""
import argparse
import asyncio
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools.model_trial import D, call  # noqa: E402
from stage import tools  # noqa: E402
from stage.environment import ROOT  # noqa: E402
from stage.server import server  # noqa: E402

SYSTEM = """Kamu membuat video motion dengan alat panggung sampai MP4 draf selesai dan bersih, tanpa bertanya. Selalu mulai dengan start(id). Ikuti langkah_berikutnya di setiap jawaban alat.
Sebelum menulis arahan, baca guide direction, story, dan camera, dan lihat bahan lewat search. Kamu tidak bisa melihat gambar; andalkan check. Setelah render draf selesai dan check tidak punya temuan, jawab singkat tanpa memanggil alat."""


def main():
    a = argparse.ArgumentParser()
    a.add_argument("id"), a.add_argument("request")
    a.add_argument("--model", default="ember"), a.add_argument("--script", default="", help="file naskah pemilik; harus dipakai kata demi kata"), a.add_argument("--steps", type=int, default=40), a.add_argument("--forget", type=int, default=0), a.add_argument("--limit", type=float, default=10000)
    a = a.parse_args()
    tool_list = [{"type": "function", "function": {"name": t.name, "description": t.description, "parameters": getattr(t, "input_schema", None) or t.inputSchema}} for t in asyncio.run(server.list_tools())]
    opening = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": f"id: {a.id}\nKebutuhan: {a.request}"}]
    if a.script:
        tools.start(a.id, a.request, Path(a.script).read_text("utf8"))
        opening[1]["content"] += "\nNaskah pemilik sudah tersimpan; start(id) menampilkannya."
    messages, cost, started, n = list(opening), 0.0, time.time(), 0
    log_file = (D / f"agent-{a.id}.jsonl").open("w", encoding="utf8")
    def write(**k):
        log_file.write(json.dumps(k, ensure_ascii=False) + "\n")
        log_file.flush()
    for n in range(1, a.steps + 1):
        m, u = call(a.model, messages, a.limit, 30000, tool_list, "medium")
        cost += u["rupiah"]
        calls = m.get("tool_calls") or []
        messages.append({"role": "assistant", "content": m.get("content") or "", **({"tool_calls": calls} if calls else {})})
        write(steps=n, text=m.get("content"), instrument=[(c["function"]["name"], c["function"]["arguments"]) for c in calls], **u)
        if not calls:
            if (ROOT / "video" / a.id / "draft.mp4").is_file():
                break
            messages.append({"role": "user", "content": "Jawaban terpotong. Pikirkan lebih singkat dan langsung panggil alat." if u["stop_reason"] == "length" else "draft.mp4 belum ada. Lanjutkan dengan start(id) untuk melihat langkah berikutnya."})
        for c in calls:
            name = c["function"]["name"]
            try:
                content = json.loads(c["function"]["arguments"] or "{}")
                function = getattr(tools, name) if name in {t["function"]["name"] for t in tool_list} else None
                if function is None:
                    raise ValueError(f'alat "{name}" tidak ada. Pilih: {", ".join(t["function"]["name"] for t in tool_list)}')
                if name == "voice" and "character" in content:
                    content["character"] = content.pop("character")
                if name == "render":
                    content["wait"] = 7200  # waiting here is free; asking repeatedly through the LLM is not
                h = function(**content)
            except (ValueError, TypeError, RuntimeError, FileNotFoundError, KeyError, AttributeError, IndexError) as e:
                h = {"error": str(e)}
            s = h if isinstance(h, str) else json.dumps(h, ensure_ascii=False)
            print(n, name, c["function"]["arguments"][:80].replace("\n", " "), "->", s[:160].replace("\n", " "), flush=True)
            write(steps=n, result=name, content=s[:3000])
            messages.append({"role": "tool", "tool_call_id": c["id"], "content": s})
        if n == a.forget:
            messages = list(opening)
            print("--- ingatan dihapus ---", flush=True)
    forced = False
    if not (ROOT / "video" / a.id / "draft.mp4").is_file() and (ROOT / "video" / a.id / "plan.json").is_file():
        print("--- langkah habis; arahan terakhir dirender apa adanya ---", flush=True)
        tools.render(a.id, wait=7200)
        forced = True
    h = {"id": a.id, "forced": forced, "model": a.model, "steps": n, "rupiah": round(cost, 2), "minutes": round((time.time() - started) / 60, 1), "end": (forced or not calls) and (ROOT / "video" / a.id / "draft.mp4").is_file()}
    write(**h)
    print(json.dumps(h))


if __name__ == "__main__":
    main()
