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

Jawab hanya JSON: {{"premis": [{{"judul": "...", "set": "id@versi", "tokoh": ["id@versi"], "awal": "8 detik pertama: siapa mau apa dan kenapa mendesak", "tanjakan": ["tiga langkah yang makin parah, masing-masing akibat langkah sebelumnya"], "petunjuk": "hal yang terdengar biasa di awal tetapi berarti lain di akhir", "akhir": "apa yang terungkap", "kalimat_akhir": "TOKOH: kalimat terakhir persis"}}]}}"""
GUESSER = """Kamu penonton yang sudah bosan dengan video pendek. Untuk tiap premis (tanpa akhirnya) tebak akhirnya yang paling mungkin. Jawab hanya JSON: {"tebakan": [{"no": 0, "akhir": "..."}]}"""
JUDGE = """Kamu produser komedi yang galak; kebanyakan premis nilainya 3 sampai 5. Untuk tiap premis, nilai 0 sampai 10:
- "kejutan": seberapa jauh akhir sebenarnya dari tebakan penonton
- "logis": akhirnya masuk akal, petunjuknya adil, dan perilaku tiap tokoh wajar sebagai manusia
- "jelas": bisa dipahami sekali dengar tanpa penjelasan
- "pukulan": kalimat terakhirnya sendiri lucu, bukan sekadar menjelaskan
Jawab hanya JSON: {"nilai": [{"no": 0, "kejutan": 0, "logis": 0, "jelas": 0, "pukulan": 0, "cacat": "kelemahan terbesar dalam satu kalimat"}]}"""


def rank(P: list, scores: list) -> list:
    """The lowest score counts too: one broken leg ruins the whole story."""
    for x in scores:
        if isinstance(x.get("no"), int) and 0 <= x["no"] < len(P):
            a = [float(x.get(k, 0)) for k in ("kejutan", "logis", "jelas", "pukulan")]
            P[x["no"]].update(nilai=dict(zip(("kejutan", "logis", "jelas", "pukulan"), a)), cacat=x.get("cacat", ""), skor=round(sum(a) / 4 + min(a), 2))
    return sorted(P, key=lambda p: -p.get("skor", 0))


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
        return [{"mesin": m, **p} for p in ask(PROPOSER.format(detik=a.seconds, mesin=f"{m}: {ENGINES[m]}", benda=", ".join(tools.search("benda")["benda"]), arah=f"- {a.theme}" if a.theme else "", bahan=materials("tokoh", "set")), "Buat lima premis.")["premis"]]

    with ThreadPoolExecutor(4) as p:
        P = [x for d in p.map(brainstorm, ENGINES) for x in d]
    blind = [{"no": i, **{k: x.get(k) for k in ("judul", "tokoh", "awal", "tanjakan")}} for i, x in enumerate(P)]
    for t in ask(GUESSER, json.dumps(blind, ensure_ascii=False))["tebakan"]:
        if isinstance(t.get("no"), int) and 0 <= t["no"] < len(P):
            P[t["no"]]["tebakan"] = t.get("akhir")
    P = rank(P, ask(JUDGE, json.dumps([{"no": i, **x} for i, x in enumerate(P)], ensure_ascii=False))["nilai"])
    f = D / f"premise-{a.id}.json"
    f.write_text(json.dumps(P, ensure_ascii=False, indent=1) + "\n", "utf8")
    for i, x in enumerate(P):
        print(f"\n[{i}] {x.get('skor')} {x['judul']} ({x['mesin']}, {x.get('set')}) {x.get('nilai')}\n  awal: {x.get('awal')}\n  tanjakan: {x.get('tanjakan')}\n  petunjuk: {x.get('petunjuk')}\n  akhir: {x.get('akhir')}\n  >> {x.get('kalimat_akhir')}\n  tebakan: {x.get('tebakan')}\n  cacat: {x.get('cacat')}")
    print(f"\n-> {f}")


if __name__ == "__main__":
    main()
