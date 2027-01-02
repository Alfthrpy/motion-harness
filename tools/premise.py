"""Premise contest: a cheap model writes many ideas starting from the punchline, then a test viewer guesses the ending without being told (SPEC-009).

  python tools/premise.py <id> [--theme "..."] [--seconds 60] [--model ember] [--limit 20000]
Ranked result in docs/research/model-trials/premise-<id>.json. Pick one, then send it to tools/script.py. Whether it is funny is still judged by people.
"""
import argparse
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools.model_trial import D, extract_json, materials, ask_model  # noqa: E402
from stage import tools  # noqa: E402

ENGINES = {
    "salah paham": "dua orang membicarakan dua hal berbeda dan masing-masing yakin sedang membicarakan hal yang sama; penonton tahu lebih dulu dari satu pihak",
    "bohong membesar": "satu kebohongan kecil untuk menutup malu harus dijaga dengan kebohongan berikutnya, sampai si pembohong terjebak omongannya sendiri",
    "gengsi": "orang yang sok tahu atau sok berani diberi persis apa yang ia pamerkan, lalu harus menjalaninya",
    "senjata makan tuan": "orang pelit, licik, atau usil menyusun akal, dan akal itu sendiri yang menghukumnya",
}
PROPOSER = """Kamu penulis komedi situasi Indonesia untuk video kartun vertikal {detik} detik. Buat 5 premis yang benar-benar berbeda dengan mesin komedi ini: {mesin}.

Cara kerja: temukan dulu AKHIRNYA, yaitu satu kalimat yang membuat penonton menafsirkan ulang semua yang sudah didengar. Baru susun mundur jalan ke sana.
Syarat:
- Kejadian sehari-hari yang dialami banyak orang Indonesia. Dipahami anak SMP dalam sekali dengar. Satu tempat, 2 atau 3 tokoh, satu masalah.
- Masalah dan taruhannya jelas dalam 8 detik pertama.
- Akhir harus tidak tertebak TETAPI adil: petunjuknya sudah terdengar sebelumnya dengan arti lain.
- Akhir lahir dari pilihan atau sifat tokoh, bukan kebetulan, mimpi, atau "ternyata orang yang sama".
- Semuanya terdengar dari dialog atau terlihat dari gerak. Tanpa telepon dan tulisan di layar. Benda yang bisa dipegang hanya: {benda}.
- Jangan tentang: makanan dicuri, kucing, WiFi, utang kopi, makalah.
{arah}
{bahan}

Jawab hanya JSON: {{"premise": [{{"title": "...", "set": "id@versi", "characters": ["id@versi"], "opening": "8 detik pertama: siapa mau apa dan kenapa mendesak", "escalation": ["tiga langkah yang makin parah, masing-masing akibat langkah sebelumnya"], "hint": "hal yang terdengar biasa di awal tetapi berarti lain di akhir", "finish": "apa yang terungkap", "last_line": "TOKOH: kalimat terakhir persis"}}]}}"""
GUESSER = """Kamu penonton yang sudah bosan dengan video pendek. Untuk tiap premis (tanpa akhirnya) tebak akhirnya yang paling mungkin. Jawab hanya JSON: {"guesses": [{"no": 0, "finish": "..."}]}"""
JUDGE = """Kamu produser komedi yang galak; kebanyakan premis nilainya 3 sampai 5. Untuk tiap premis, nilai 0 sampai 10:
- "surprise": seberapa jauh akhir sebenarnya dari tebakan penonton
- "logical": akhirnya masuk akal, petunjuknya adil, dan perilaku tiap tokoh wajar sebagai manusia
- "clear": bisa dipahami sekali dengar tanpa penjelasan
- "punch": kalimat terakhirnya sendiri lucu, bukan sekadar menjelaskan
Jawab hanya JSON: {"value": [{"no": 0, "surprise": 0, "logical": 0, "clear": 0, "punch": 0, "defects": "kelemahan terbesar dalam satu kalimat"}]}"""


def rank(P: list, scores: list) -> list:
    """The lowest score counts too: one broken leg ruins the whole story."""
    for x in scores:
        if isinstance(x.get("no"), int) and 0 <= x["no"] < len(P):
            a = [float(x.get(k, 0)) for k in ("surprise", "logical", "clear", "punch")]
            P[x["no"]].update(value=dict(zip(("surprise", "logical", "clear", "punch"), a)), defects=x.get("defects", ""), score=round(sum(a) / 4 + min(a), 2))
    return sorted(P, key=lambda p: -p.get("score", 0))


def main():
    a = argparse.ArgumentParser()
    a.add_argument("id"), a.add_argument("--theme", default=""), a.add_argument("--seconds", type=int, default=60), a.add_argument("--model", default="ember"), a.add_argument("--limit", type=float, default=20000)
    a = a.parse_args()

    def ask(system, content):
        for _ in range(3):
            s, _u = ask_model(a.model, [{"role": "system", "content": system}, {"role": "user", "content": content}], a.limit, 24000, "medium")
            try:
                return extract_json(s)
            except ValueError as e:
                errors = e
        raise RuntimeError(f"model tiga kali gagal: {errors}")

    def brainstorm(m):
        return [{"machine": m, **p} for p in ask(PROPOSER.format(detik=a.seconds, mesin=f"{m}: {ENGINES[m]}", benda=", ".join(tools.search("props")["props"]), arah=f"- {a.theme}" if a.theme else "", bahan=materials("characters", "set")), "Buat lima premis.")["premise"]]

    with ThreadPoolExecutor(4) as p:
        P = [x for d in p.map(brainstorm, ENGINES) for x in d]
    blind = [{"no": i, **{k: x.get(k) for k in ("title", "characters", "opening", "escalation")}} for i, x in enumerate(P)]
    for t in ask(GUESSER, json.dumps(blind, ensure_ascii=False))["guesses"]:
        if isinstance(t.get("no"), int) and 0 <= t["no"] < len(P):
            P[t["no"]]["guesses"] = t.get("finish")
    P = rank(P, ask(JUDGE, json.dumps([{"no": i, **x} for i, x in enumerate(P)], ensure_ascii=False))["value"])
    f = D / f"premise-{a.id}.json"
    f.write_text(json.dumps(P, ensure_ascii=False, indent=1) + "\n", "utf8")
    for i, x in enumerate(P):
        print(f"\n[{i}] {x.get('score')} {x['title']} ({x['machine']}, {x.get('set')}) {x.get('value')}\n  awal: {x.get('opening')}\n  tanjakan: {x.get('escalation')}\n  petunjuk: {x.get('hint')}\n  akhir: {x.get('finish')}\n  >> {x.get('last_line')}\n  tebakan: {x.get('guesses')}\n  cacat: {x.get('defects')}")
    print(f"\n-> {f}")


if __name__ == "__main__":
    main()
