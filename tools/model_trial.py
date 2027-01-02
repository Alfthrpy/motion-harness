"""Measures cheap models with the same guides and checkers as the agent tools.

  python tools/model_trial.py <role> [--model deepseek|ember] [--repeat 1] [--limit 10000] [--only 0,3]
role: direction, set, gesture, module. The total cost across runs is recorded in docs/research/model-trials/cost.json and stops at the limit.
Goes through Kenari; address and key come from LLM_BASE_URL and LLM_API_KEY in .env, or are injected by a proxy.
"""
import argparse
import json
import re
import sys
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from stage import tools, direction, modules  # noqa: E402
from stage.environment import ROOT, env_key  # noqa: E402

MODEL = {"deepseek": ("deepseek-v4-1-flash-1214", 1625, 3000), "ember": ("muse-ember-1-1", 1500, 5500)}  # rupiah per million tokens in, out
D = ROOT / "docs/research/model-trials"
IDEAS = """Satpam takut pada kucing yang ternyata pemilik gedung|Nenek lebih jago main gim daripada cucunya|Manajer rapat daring lupa mematikan mikrofon|Anak SD bertanya sampai kapten kapal menyerah|Pembeli menawar jeruk sampai penjual bingung sendiri|Siswi membuktikan jam dinding sekolah bohong|Utang kopi dibayar dengan janji ketiga puluh|Satpam menangkap pencuri yang ternyata bosnya|Kapten kapal tersesat karena peta terbalik|Dua tetangga rebutan kursi taman
Anak magang salah kirim pesan ke bos|Nenek menitip pesan lewat cucu dan pesannya berubah|Ujian tanpa soal, hanya ada kertas kosong|Kopi pahit yang ternyata bukan kopi|Lampu kapal mati tepat saat kapten pidato|Penjaga warung punya kembaran|Kunci motor hilang padahal dipegang|Manajer belajar antre|Anak menjual pertanyaan seharga seribu|Hantu kantor yang ternyata petugas kebersihan
Bu Sari cuti dan warung dijaga Raka|Nina menolak contekan dengan cara licik|Surat cinta salah alamat|Bola masuk ke rumah yang penghuninya pemarah|Satpam berlatih wawancara untuk jadi artis|Kapten mewawancarai awak yang takut ruang angkasa|Hadiah ulang tahun yang sudah dibuka|Tamu yang tidak mau pulang|Telepon penting saat tawar-menawar|Dua orang pura-pura saling kenal""".replace("\n", "|").split("|")
ROOMS = ["kamar kos sempit mahasiswa", "pos ronda malam", "toko kelontong", "ruang tunggu puskesmas", "dapur nenek", "studio siaran radio", "perpustakaan kecil", "gudang penuh kardus", "halaman belakang dengan gerobak bakso", "ruang kendali kapal selam"]
GESTURES = ["kepleset kulit pisang lalu menyeimbangkan badan", "membungkuk hormat dalam lalu tegak lagi", "joget kemenangan kecil dua ketukan", "mengendap-endap sambil menengok kanan kiri", "bersin keras sampai badan tersentak", "menggigil kedinginan sambil memeluk diri", "melempar sesuatu ke samping lalu menepuk tangan bersih", "mengangkat kotak berat dari lantai dengan susah payah", "pura-pura tidak melihat lalu bersiul", "menguap panjang sambil meregangkan badan"]
MODULES = ["hujan deras dengan cipratan di lantai", "balon warna-warni naik pelan", "grafik batang yang tumbuh dari nol", "asap tipis dari gelas kopi", "kunang-kunang berkelip", "jam pasir besar yang mengalir", "roda sepeda berputar dengan jari-jari", "kertas beterbangan tertiup kipas", "kembang api kecil berulang", "kereta mainan berjalan memutar"]
cost_key, trial_key = threading.Lock(), threading.Semaphore(2)


class Exhausted(RuntimeError):
    pass


def ask_model(model: str, messages: list, limit: float, max: int = 12000, effort: str = "") -> tuple[str, dict]:
    m, u = call(model, messages, limit, max, effort=effort)
    return m.get("content") or "", u


def call(model: str, messages: list, limit: float, max: int = 12000, tools: list | None = None, effort: str = "") -> tuple[dict, dict]:
    name, tokens_in, tokens_out = MODEL[model]
    f = D / "cost.json"
    with cost_key:
        b = json.loads(f.read_text()) if f.is_file() else {"rupiah": 0.0, "calls": 0}
        if b["rupiah"] > limit - 60:
            raise Exhausted(f"biaya Rp{b['rupiah']:.0f} mendekati batas Rp{limit:.0f}")
    content = {"model": name, "messages": messages, "max_tokens": max, "temperature": 0.7, **({"tools": tools} if tools else {}), **({"reasoning_effort": effort} if effort else {})}
    for ke in range(4):
        start = time.time()
        try:
            r = urllib.request.Request((env_key("LLM_BASE_URL") or "https://kenari.id/v1").rstrip("/") + "/chat/completions", data=json.dumps(content).encode(), headers={"Authorization": f"Bearer {env_key('LLM_API_KEY') or 'proxy'}", "Content-Type": "application/json", "User-Agent": "motion-harness"})
            with urllib.request.urlopen(r, timeout=900) as h:
                d = json.load(h)
            if not d.get("choices"):  # sometimes HTTP 200 carries a provider error
                raise ConnectionError(str(d.get("error") or d)[:200])
            break
        except (urllib.error.URLError, TimeoutError, ConnectionError, ValueError) as e:
            if ke == 3:
                raise RuntimeError(f"Kenari gagal: {getattr(e, 'code', None) or e or type(e).__name__}") from None
            time.sleep(3 * (ke + 1))
    u = d.get("usage") or {}
    a, c = u.get("prompt_tokens", 0), u.get("completion_tokens", 0)
    rp = (a * tokens_in + c * tokens_out) / 1e6
    with cost_key:
        b = json.loads(f.read_text()) if f.is_file() else {"rupiah": 0.0, "calls": 0}
        b = {"rupiah": round(b["rupiah"] + rp, 2), "calls": b["calls"] + 1}
        f.write_text(json.dumps(b))
    return d["choices"][0]["message"], {"tokens_in": a, "exit": c, "rupiah": round(rp, 2), "seconds": round(time.time() - start, 1), "stop_reason": d["choices"][0].get("finish_reason")}


def extract_json(s: str):
    m = re.findall(r"```(?:json)?\s*\n(.*?)```", s, re.S)
    t = m[-1] if m else s[s.find("{"): s.rfind("}") + 1]
    try:
        return json.loads(t)
    except json.JSONDecodeError as e:
        raise ValueError(f"JSON rusak di baris {e.lineno}: {e.msg}. Di sekitar: {t[max(0, e.pos - 40):e.pos + 20]!r}") from None


def materials(*kind) -> str:
    return "\n\n".join(f"## search({j})\n{json.dumps(tools.search(j)[j], ensure_ascii=False)}" for j in kind)


def check_direction(s):
    a = extract_json(s)
    g = direction.check({"id": "uji", **a})
    if g:
        raise direction.DirectionError(g)
    from stage.story import notes
    B = [b for q in a["scenes"] for b in q["lines"]]
    return {"result": a, "words": sum(len(b.get("text", "").split()) for b in B), "lines": len(B), "notes": notes(a)}


def check_set(s):
    from stage.factory.set import assemble
    a = extract_json(s)
    b = assemble(a)
    return {"result": a, "props": len(a["props"]), "points": len(b[2])}


def check_gesture(s):
    a = extract_json(s)
    g = direction._check_sequence("motion", a)
    if g:
        raise ValueError("\n".join(g[:10]))
    return {"result": a}


def check_module(s):
    m = re.findall(r"```(?:js|javascript)\s*\n(.*?)```", s, re.S)
    if not m:
        raise ValueError("tulis kode di dalam blok ```js")
    g = modules.check_code(m[-1])
    if g:
        raise ValueError("\n".join(g))
    f = ROOT / "modules" / f"_coba_uji{threading.get_ident()}.js"
    f.parent.mkdir(exist_ok=True)
    f.write_text(m[-1], "utf8")
    try:
        with trial_key:
            h = modules.trial(f, {}, "uji@1")
    finally:
        f.unlink()
    if not h["passed"]:
        raise ValueError("\n".join(h["error"]))
    return {"result": m[-1], "pause": h["pause"], "ms": h["ms"], "image": h["image"]}


def questions(role):
    if role == "direction":
        guide_text = "\n\n".join(tools.guide(t) for t in ("direction", "story", "camera")) + "\n\n" + materials("characters", "set", "actions", "emotion", "props", "sounds", "camera", "music")
        return IDEAS, check_direction, guide_text, "Tulis arahan video sekitar 30 detik untuk ide: {}. Jawab hanya satu blok JSON."
    if role == "set":
        return ROOMS, check_set, tools.guide("create").split("## Set")[1].split("## Tokoh")[0] + "\n\n" + materials("furniture") + "\n\nContoh lengkap:\n" + (ROOT / "library/layouts/warkop.json").read_text("utf8"), "Rancang set: {}. Isi 10 sampai 20 benda supaya terasa dihuni, minimal 3 titik berdiri, 1 duduk bila masuk akal, 2 taruh. Jawab hanya satu blok JSON."
    if role == "gesture":
        return GESTURES, check_gesture, tools.guide("create").split("## Modul")[0], "Rangkai gerak: {}. Jawab hanya satu blok JSON."
    return MODULES, check_module, tools.guide("create").split("## Modul")[1].split("## Set")[0], "Tulis modul: {}. Jawab hanya satu blok ```js."


def run_one(role, model, i, repeat, limit, rounds):
    tasks, checker, guide_text, template = questions(role)
    messages = [{"role": "system", "content": "Kamu membuat video dengan harness panggung. Ikuti panduan.\n\n" + guide_text}, {"role": "user", "content": template.format(tasks[i])}]
    record = {"role": role, "model": model, "task": tasks[i], "repeat": repeat, "round_no": 0, "valid": False, "error": [], "usage": []}
    for p in range(1, rounds + 1):
        record["round_no"] = p
        try:
            s, u = ask_model(model, messages, limit)
        except (Exhausted, RuntimeError) as e:
            record["stop_reason"] = str(e)
            break
        record["usage"].append(u)
        try:
            record.update(checker(s), valid=True)
            if role == "direction" and record["notes"]:  # one revision round uses the story notes, as the agent sees them
                messages += [{"role": "assistant", "content": s}, {"role": "user", "content": "Arahan sah. Catatan cerita:\n- " + "\n- ".join(record["notes"]) + "\n\nRevisi seperlunya tanpa merusak ceritanya, lalu kirim ulang seluruhnya."}]
                try:
                    s, u = ask_model(model, messages, limit)
                    record["usage"].append(u)
                    r = checker(s)
                    record["revision"] = {"result": r["result"], "notes": r["notes"]}
                except (Exhausted, RuntimeError, ValueError) as e:
                    record["revision"] = {"error": str(e)[:600]}
            break
        except ValueError as e:
            record["error"].append(str(e)[:1500])
            messages += [{"role": "assistant", "content": s}, {"role": "user", "content": f"{e}\n\nPerbaiki dan kirim ulang seluruhnya."}]
    return record


def main():
    a = argparse.ArgumentParser()
    a.add_argument("role", choices=["direction", "set", "gesture", "module"])
    a.add_argument("--model", default="ember", choices=MODEL)
    a.add_argument("--repeat", type=int, default=1)
    a.add_argument("--limit", type=float, default=10000)
    a.add_argument("--rounds", type=int, default=3)
    a.add_argument("--only", default="")
    a = a.parse_args()
    choose = [int(x) for x in a.only.split(",")] if a.only else range(len(questions(a.role)[0]))
    D.mkdir(parents=True, exist_ok=True)
    tokens_out, n, is_valid = D / f"{a.role}-{a.model}.jsonl", 0, []
    with ThreadPoolExecutor(6) as k, tokens_out.open("a", encoding="utf8") as f:
        for h in (x.result() for x in as_completed([k.submit(run_one, a.role, a.model, i, u, a.limit, a.rounds) for u in range(a.repeat) for i in choose])):
            g = h.pop("image", None)
            if g:
                import base64
                (ROOT / "out/model-trials").mkdir(parents=True, exist_ok=True)
                (ROOT / "out/model-trials" / f"{a.model}-{h['task'][:30].replace(' ', '_')}-{h['repeat']}.png").write_bytes(base64.b64decode(g))
            f.write(json.dumps(h, ensure_ascii=False) + "\n")
            f.flush()
            n += 1
            is_valid.append(h["round_no"] if h["valid"] else 0)
            if not h["valid"]:
                print("GAGAL", h["task"], (h["error"] or [h.get("stop_reason")])[-1][:300].replace("\n", " | "))
    print(json.dumps({"role": a.role, "model": a.model, "task": n, "valid": sum(x > 0 for x in is_valid), "round_1": is_valid.count(1), "round_2": is_valid.count(2), "round_3": is_valid.count(3), **json.loads((D / "cost.json").read_text())}))


if __name__ == "__main__":
    main()
