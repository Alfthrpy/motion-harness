"""Does the writing guide change what a cheap model writes? Same ideas with and without it, then readers who do not know which is which (SPEC-009).

  python tools/writing_trial.py <name> [--set 1|2] [--versions 2] [--limit 20000] [--judge deepseek]
Scripts and answers go to docs/research/model-trials/writing-<name>.jsonl. A reader must quote the line it means; a quote that is not in the script does not count.
These are counts of choices, not a verdict on quality: which script is better is judged by the owner.
"""
import argparse
import json
import re
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from stage import tools  # noqa: E402
from stage.direction import _dialogue  # noqa: E402
from tools.model_trial import D, ask_model, extract_json, materials  # noqa: E402
from tools.script import WRITER, split_answer, writer_guide  # noqa: E402

SETS = {1: ["Dua tetangga kos berebut satu colokan listrik di ruang tamu.",
         "Karyawan baru diminta menjaga rahasia kecil bosnya.",
         "Penjual di pasar menolak pembeli yang menawar terlalu murah, padahal dagangannya belum laku.",
         "Seorang anak mengembalikan barang pinjaman dalam keadaan rusak.",
         "Dua teman menunggu teman ketiga yang janji datang satu jam lalu.",
         "Nenek minta tolong cucunya menulis surat keberatan untuk Pak RT.",
         "Dua orang ronda malam, salah satunya ketiduran saat giliran jaga.",
         "Pelanggan warung mengaku kenal dekat dengan pemiliknya supaya dapat potongan harga."],
        # written after the guide was adjusted on set 1, so that set 2 says something about new stories
        2: ["Dua rekan kerja sama-sama ingin pulang duluan, tetapi salah satu harus menunggu tamu.",
            "Seorang ibu menitipkan anaknya kepada tetangga yang sebenarnya tidak suka anak-anak.",
            "Cucu mengajari neneknya memakai ponsel baru.",
            "Pembeli mengembalikan dagangan yang sudah dimakan separuh.",
            "Dua teman patungan hadiah, tetapi salah satunya belum menyetor.",
            "Tamu datang terlalu cepat saat tuan rumah belum siap.",
            "Karyawan minta izin sakit, lalu bertemu bosnya di warung.",
            "Dua orang sama-sama merasa menemukan dompet lebih dulu."]}
TAG = """Kamu pembaca naskah yang teliti. Jawab berdasarkan teksnya saja. Setiap "quote" harus disalin PERSIS dari satu baris dialog atau keterangan; bila tidak ada, isi "". Jawab hanya JSON:
{"lesson": {"quote": "kalimat yang menyatakan nilai hidup atau makna cerita secara umum, misalnya yang penting jujur, atau kita sama-sama salah. Lelucon, sindiran, dan kalimat tentang barang, uang, atau orang tertentu BUKAN pelajaran"},
 "ending": {"kind": "event | understanding | open", "quote": "baris yang mengakhiri masalah"},
 "right": "one | both_wrong | unclear",
 "second_thread": {"quote": "baris dari urusan kedua yang benar-benar ikut menentukan akhir"},
 "double_meaning": {"quote": "baris di paruh awal yang artinya berubah setelah akhir diketahui"},
 "details": ["potongan kalimat berisi angka, nama, atau kebiasaan yang sangat khas"],
 "retell": "ceritakan ulang dalam dua kalimat", "clear": 0}
ending.kind: event = selesai karena perbuatan atau akibat nyata; understanding = selesai karena tokohnya mengaku, memaafkan, atau saling mengerti; open = masalah utamanya tidak selesai.
right: one = naskah memihak satu tokoh; both_wrong = dua-duanya punya alasan dan dua-duanya salah. clear: 0 sampai 10, seberapa mudah diikuti bila hanya didengar sekali."""
PAIR = """Dua naskah komedi pendek, A dan B, dari ide yang sama. Kamu penonton yang mudah bosan. Jawab hanya JSON dengan isi "A", "B", atau "same" untuk tiap kunci:
{"watch": "mana yang lebih ingin kamu tonton sampai habis", "funny": "mana yang lebih lucu", "clear": "mana yang lebih mudah diikuti sekali dengar", "natural": "mana yang lebih terdengar seperti orang sungguhan, bukan buatan mesin", "why": "satu kalimat"}"""


def found(quote, script: str) -> bool:
    plain = lambda s: re.sub(r"\W+", " ", str(s).lower()).strip()
    return len(plain(quote)) > 3 and plain(quote) in plain(script)


def tally(rows: list[dict]) -> dict:
    """Share of scripts per choice; a claim without a real quote is counted as absent."""
    n = max(1, len(rows))
    yes = lambda k: round(sum(found((r["tag"].get(k) or {}).get("quote"), r["script"]) for r in rows) / n, 2)
    return {"scripts": len(rows), "lesson_spoken": yes("lesson"), "ending": dict(Counter((r["tag"].get("ending") or {}).get("kind") for r in rows)), "right": dict(Counter(r["tag"].get("right") for r in rows)),
            "second_thread": yes("second_thread"), "double_meaning": yes("double_meaning"), "details": round(sum(sum(found(x, r["script"]) for x in r["tag"].get("details") or []) for r in rows) / n, 1),
            "clear": round(sum(float(r["tag"].get("clear") or 0) for r in rows) / n, 1), "words": round(sum(sum(len(t.split()) for _, t in _dialogue(r["script"])) for r in rows) / n)}


def main():
    a = argparse.ArgumentParser()
    a.add_argument("name"), a.add_argument("--set", type=int, default=1, choices=SETS), a.add_argument("--versions", type=int, default=2), a.add_argument("--limit", type=float, default=20000), a.add_argument("--model", default="ember"), a.add_argument("--judge", default="deepseek"), a.add_argument("--seconds", type=int, default=60), a.add_argument("--workers", type=int, default=12)
    a = a.parse_args()
    ideas, f = SETS[a.set], D / f"writing-{a.name}.jsonl"
    rows = [json.loads(x) for x in f.read_text("utf8").splitlines()] if f.is_file() else []  # continues where it stopped
    spent = []

    def ask(model, system, content, parser):
        for _ in range(3):
            s, u = ask_model(model, [{"role": "system", "content": system}, {"role": "user", "content": content}], a.limit, 24000, "medium" if model == "ember" else "")
            spent.append(u["rupiah"])
            try:
                return parser(s)
            except ValueError as e:
                errors = e
        raise RuntimeError(f"model tiga kali gagal: {errors}")

    stock, props = materials("characters", "set"), ", ".join(tools.search("props")["props"])
    system = {arm: WRITER.format(panduan=writer_guide(a.seconds, arm == "skill"), bahan=stock, benda=props) for arm in ("plain", "skill")}

    def write(job):
        i, arm, v = job
        plan, script = ask(a.model, system[arm], f"Kebutuhan: {ideas[i]}", split_answer)
        return {"kind": "script", "idea": i, "arm": arm, "version": v, "plan": plan, "script": script, "tag": ask(a.judge, TAG, script, extract_json)}

    def compare(job):
        i, v, flip = job
        pair = [next(r for r in rows if r["kind"] == "script" and (r["idea"], r["version"], r["arm"]) == (i, v, arm)) for arm in (("skill", "plain") if flip else ("plain", "skill"))]
        h = ask(a.judge, PAIR, f"NASKAH A\n{pair[0]['script']}\n\nNASKAH B\n{pair[1]['script']}", extract_json)
        return {"kind": "pair", "idea": i, "version": v, "flip": flip, "why": h.get("why"), **{k: {"A": pair[0]["arm"], "B": pair[1]["arm"]}.get(h.get(k), "same") for k in ("watch", "funny", "clear", "natural")}}

    def run(work, jobs):
        with ThreadPoolExecutor(a.workers) as p, f.open("a", encoding="utf8") as out:
            for r in p.map(work, jobs):
                rows.append(r)
                out.write(json.dumps(r, ensure_ascii=False) + "\n")
                out.flush()

    done = {(r["idea"], r["arm"], r["version"]) for r in rows if r["kind"] == "script"}
    run(write, [j for j in ((i, arm, v) for v in range(a.versions) for i in range(len(ideas)) for arm in ("plain", "skill")) if j not in done])
    done = {(r["idea"], r["version"], r["flip"]) for r in rows if r["kind"] == "pair"}
    run(compare, [j for j in ((i, v, flip) for v in range(a.versions) for i in range(len(ideas)) for flip in (False, True)) if j not in done])
    for arm in ("plain", "skill"):
        print(arm, json.dumps(tally([r for r in rows if r["kind"] == "script" and r["arm"] == arm]), ensure_ascii=False))
    for k in ("watch", "funny", "clear", "natural"):
        print(k, dict(Counter(r[k] for r in rows if r["kind"] == "pair")))
    print(f"Rp{sum(spent):.0f} -> {f}")


if __name__ == "__main__":
    main()
