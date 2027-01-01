"""Writers' room: a cheap model writes dialogue, a reader who does not know the plan looks for holes, then the writer revises (SPEC-009).

  python tools/script.py <id> "<request>" [--model ember] [--versions 3] [--rounds 3] [--limit 20000]
Result: video/<id>/naskah.txt, used word for word by tools/agent.py --script. Its trace is in docs/research/model-trials/script-<id>.jsonl.
The reader only finds things that can be pointed at (contradictory, confusing). Whether it is funny is still judged by the owner.
"""
import argparse
import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools.model_trial import D, extract_json, materials, ask_model  # noqa: E402
from stage import tools  # noqa: E402
from stage.direction import _dialogue  # noqa: E402
from stage.video import folder  # noqa: E402

WRITER = """Kamu penulis sitkom Indonesia. Tulis naskah untuk video kartun 3D pendek. Tokoh dan tempat hanya dari daftar. Bahasa lisan sehari-hari; tiap tokoh punya cara bicara sendiri, tetapi kata khasnya paling banyak muncul dua kali.

{panduan}

{bahan}

Batas panggung:
- Semua yang bicara harus hadir di tempat adegan itu. Tidak ada suara telepon atau suara dari luar.
- Benda yang bisa dipegang hanya: {benda}. Jangan bergantung pada benda lain yang harus terlihat.
- Kejadian penting harus terdengar dari dialog atau terlihat dari gerak tokoh, bukan dari tulisan di layar.

Jawab dengan dua bagian:
RENCANA
(jawaban enam butir rencana dari panduan, satu kalimat per butir, dan untuk tiap tokoh: apa yang ia tahu di awal)
NASKAH
ADEGAN 1 - <id set>, <pagi|sore|malam|tegang> - <satu kalimat kejadian>
NAMA: kalimat
(diam, atau tindakan singkat yang bisa dimainkan)
Nama ditulis persis seperti id tokoh tanpa @1 dan huruf besar, misalnya BU_SARI. Tanpa markdown."""

READER = """Kamu penonton biasa yang MENDENGAR dialog ini sekali, sambil lalu, tanpa tahu rencana penulisnya. Jangan menebak dengan murah hati: kalau sesuatu tidak dikatakan, anggap kamu tidak tahu. Jawab hanya JSON:
{"cerita": "ceritakan ulang dalam tiga kalimat: siapa mau apa, kenapa mendesak, apa halangannya, bagaimana selesai", "ingin": {"TOKOH": "keinginannya"}, "tidak_jelas": ["kutipan kalimat yang artinya tidak langsung tertangkap sekali dengar, atau tidak nyambung dengan kalimat sebelumnya"], "lubang": [{"kutipan": "kalimat persis", "masalah": "mengapa bertentangan, tidak masuk akal, atau tidak bisa dipahami", "berat": 1}], "datar": ["kutipan kalimat yang bisa dihapus, atau yang terdengar kaku dan diganjal kata kosong sehingga bukan seperti orang ngobrol"], "terbaik": ["kutipan yang wajib dipertahankan"]}
berat: 3 = merusak cerita; 2 = penonton bingung sesaat; 1 = kecil. Daftar boleh kosong."""

MATCHER = """Bandingkan rencana penulis dengan cerita yang ditangkap penonton. Jawab hanya JSON: {"meleset": ["hal penting di rencana yang tidak ditangkap atau ditangkap keliru"], "skor": 0}
skor 0 sampai 10: 10 = penonton menangkap tujuan, alasan mendesak, halangan, akibat pilihan tokoh, dan penyelesaiannya dengan tepat."""


def spoken_stats(script: str) -> dict:
    """Measures telegram-style sentences: the voice engine reads them choppily and viewers lose the context."""
    K = [(len(k.split()), k.strip()) for _, t in _dialogue(script) for k in re.split(r"(?<=[.!?])\s+", t) if k.strip()]
    short = [k for n, k in K if n <= 3]
    return {"rata_kata": round(sum(n for n, _ in K) / max(1, len(K)), 1), "bagian_pendek": round(len(short) / max(1, len(K)), 2), "pendek": short[:12]}


FUNNIER = """Ceritanya sudah utuh. Sekarang perkuat komedinya tanpa mengubah alur, urutan adegan, atau siapa tahu apa.
- Lucu lahir dari watak: orang yang salah tetapi yakin, orang yang menolak mengaku, orang yang menjawab pertanyaan lain. Bukan dari pelesetan atau kata aneh.
- Tiap adegan punya satu kalimat yang paling lucu, diletakkan di akhir adegan atau tepat sebelum (diam).
- Satu lelucon muncul tiga kali dengan arti yang berubah; yang ketiga menutup video dan membalik kalimat pembuka.
- Jangan memendekkan kalimat menjadi gaya telegram dan jangan membuang kata yang membuat cerita bisa diikuti.
- Ganti kalimat yang hanya memberi informasi dengan kalimat yang memberi informasi sambil membuka watak.
- Pastikan batas panggung dipatuhi: semua yang bicara hadir, tanpa telepon.
Tulis ulang RENCANA dan NASKAH lengkap dengan bentuk yang sama."""


def split_answer(s: str) -> tuple[str, str]:
    m = re.split(r"^\W*NASKAH\W*$", s, maxsplit=1, flags=re.M)
    if len(m) != 2 or len(_dialogue(m[1])) < 10:
        raise ValueError(f"bagian NASKAH tidak terbaca ({len(s)} huruf)")
    return m[0].strip(), re.sub(r"^[*_`#\s]+(?=[A-Z(])|[*`]+", "", m[1].strip(), flags=re.M)


def score(K: dict) -> float:
    """Lower is better. Short sentences are normal in comedy; only real telegram style (episode-dua: 3.5 words, 55% short) is penalised."""
    L = K.get("lisan", {})
    return 4 * (10 - K.get("cocok", {}).get("skor", 10)) + 2 * len(K.get("tidak_jelas", [])) + 8 * max(0, 3.5 - L.get("rata_kata", 7)) + 60 * max(0, L.get("bagian_pendek", 0) - 0.55) + sum({3: 10, 2: 3, 1: 1}.get(x.get("berat"), 1) for x in K.get("lubang", [])) + 0.5 * len(K.get("datar", []))


def writer_guide(seconds: int) -> str:
    """Short stories are not given the long-story rules (many scenes and places), only the part about spoken sentences."""
    length = tools.guide("long_story")
    if seconds >= 90:
        return tools.guide("story") + "\n\n" + length
    B = re.split(r"(?m)^(?=## )", length)
    sections = [b for b in B if b.startswith(("## Rencanakan", "## Kalimat", "## Contoh"))]
    return tools.guide("story") + f"\n\n# Batas video ini\nSatu adegan, satu tempat, sekitar {seconds} detik: {round(seconds * 1.9)} sampai {round(seconds * 2.4)} kata dialog ditambah 4 sampai 6 (diam).\n\n" + "".join(sections)


def main():
    a = argparse.ArgumentParser()
    a.add_argument("id"), a.add_argument("request"), a.add_argument("--model", default="ember"), a.add_argument("--versions", type=int, default=3), a.add_argument("--rounds", type=int, default=3), a.add_argument("--limit", type=float, default=20000), a.add_argument("--seconds", type=int, default=110), a.add_argument("--no-funny", action="store_true"), a.add_argument("--resume", action="store_true", help="mulai dari naskah terbaik di jejak sebelumnya")
    a = a.parse_args()
    first = [{"role": "system", "content": WRITER.format(panduan=writer_guide(a.seconds), bahan=materials("tokoh", "set"), benda=", ".join(tools.search("benda")["benda"]))}, {"role": "user", "content": f"Kebutuhan: {a.request}"}]
    old = [json.loads(x) for x in (D / f"script-{a.id}.jsonl").read_text("utf8").splitlines()] if a.resume else []
    trace = (D / f"script-{a.id}.jsonl").open("a" if a.resume else "w", encoding="utf8")

    def attempt(messages, parser):
        for attempt_no in range(3):
            s, u = ask_model(a.model, messages, a.limit, 24000, "medium")  # without a limit, Ember spends its token budget on thinking (K-017)
            try:
                return s, parser(s), u["rupiah"]
            except ValueError as e:
                errors = e
        raise RuntimeError(f"model tiga kali gagal: {errors}")

    def read_draft(plan, script):
        _, K, r = attempt([{"role": "system", "content": READER}, {"role": "user", "content": script}], extract_json)
        _, C, q = attempt([{"role": "system", "content": MATCHER}, {"role": "user", "content": f"RENCANA\n{plan}\n\nYANG DITANGKAP PENONTON\n{json.dumps({k: K.get(k) for k in ('cerita', 'ingin')}, ensure_ascii=False)}"}], extract_json)
        return None, {**K, "cocok": C, "lisan": spoken_stats(script)}, r + q

    def make_version(n):
        s, (plan, script), r1 = attempt(first, split_answer)
        _, K, r2 = read_draft(plan, script)
        return {"versi": n, "putaran": 0, "jawaban": s, "rencana": plan, "naskah": script, "pembaca": K, "nilai": score(K), "rupiah": r1 + r2}

    def log_version(H):
        trace.write(json.dumps({k: v for k, v in H.items() if k != "jawaban"}, ensure_ascii=False) + "\n"), trace.flush()
        print(f"versi {H['versi']} putaran {H['putaran']}: {len(_dialogue(H['naskah']))} baris, {sum(len(t.split()) for _, t in _dialogue(H['naskah']))} kata, {len(H['pembaca'].get('lubang', []))} lubang, {len(H['pembaca'].get('tidak_jelas', []))} tidak jelas, tertangkap {H['pembaca']['cocok'].get('skor')}/10, {H['pembaca']['lisan']['rata_kata']} kata/kalimat, nilai {H['nilai']:.1f} (kecil lebih baik), Rp{H['rupiah']:.0f}", flush=True)

    V = [{**H, "jawaban": f"RENCANA\n{H['rencana']}\nNASKAH\n{H['naskah']}"} for H in old]
    if not V:
        with ThreadPoolExecutor(3) as p:
            V = list(p.map(make_version, range(1, a.versions + 1)))
        for H in V:
            log_version(H)
    best = min(V, key=lambda H: H["nilai"])
    for k in range(1, a.rounds + 1):
        if best["nilai"] < 6:
            break
        request_text = "Penonton yang tidak tahu rencanamu melaporkan ini:\n" + json.dumps(best["pembaca"], ensure_ascii=False, indent=1) + "\n\nPerbaiki sebabnya, bukan hanya kalimatnya. Jangan menambal dengan kalimat penjelasan. Ganti kalimat datar dengan yang mengubah keadaan, pertahankan yang terbaik. Tulis ulang RENCANA dan NASKAH lengkap dengan bentuk yang sama."
        s, (plan, script), r1 = attempt([*first, {"role": "assistant", "content": best["jawaban"]}, {"role": "user", "content": request_text}], split_answer)
        _, K, r2 = read_draft(plan, script)
        H = {"versi": best["versi"], "putaran": k, "jawaban": s, "rencana": plan, "naskah": script, "pembaca": K, "nilai": score(K), "rupiah": r1 + r2}
        log_version(H)
        if H["nilai"] < best["nilai"]:
            best = H
    if not a.no_funny:
        candidate = []
        def amplify(n):
            s, (plan, script), r1 = attempt([*first, {"role": "assistant", "content": best["jawaban"]}, {"role": "user", "content": FUNNIER}], split_answer)
            _, K, r2 = read_draft(plan, script)
            return {"versi": f"lucu-{n}", "putaran": 0, "jawaban": s, "rencana": plan, "naskah": script, "pembaca": K, "nilai": score(K), "rupiah": r1 + r2}
        with ThreadPoolExecutor(3) as p:
            candidate = list(p.map(amplify, range(1, 4)))
        for H in candidate:
            log_version(H)
        whole = [H for H in candidate if H["nilai"] <= best["nilai"] + 4]
        best = min(whole, key=lambda H: H["nilai"]) if whole else best  # a joke that ruins the story is rejected
    f = folder(a.id) / "naskah.txt"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(best["naskah"] + "\n", "utf8")
    print(f"dipakai: versi {best['versi']} putaran {best['putaran']} -> {f}")


if __name__ == "__main__":
    main()
