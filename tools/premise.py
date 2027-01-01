"""Adu premis: model murah membuat banyak ide dari pukulan akhirnya dulu, lalu penonton uji menebak akhirnya tanpa diberi tahu (SPEC-009).

  python tools/premise.py <id> [--arah "..."] [--detik 60] [--model ember] [--batas 20000]
Hasil terurut di docs/research/model-trials/premise-<id>.json. Pilih satu, lalu kirim ke tools/script.py. Lucu atau tidak tetap dinilai manusia.
"""
import argparse
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools.model_trial import D, ambil_json, bahan, tanya  # noqa: E402
from stage import tools  # noqa: E402

MESIN = {
    "salah paham": "dua orang membicarakan dua hal berbeda dan masing-masing yakin sedang membicarakan hal yang sama; penonton tahu lebih dulu dari satu pihak",
    "bohong membesar": "satu kebohongan kecil untuk menutup malu harus dijaga dengan kebohongan berikutnya, sampai si pembohong terjebak omongannya sendiri",
    "gengsi": "orang yang sok tahu atau sok berani diberi persis apa yang ia pamerkan, lalu harus menjalaninya",
    "senjata makan tuan": "orang pelit, licik, atau usil menyusun akal, dan akal itu sendiri yang menghukumnya",
}
PENGGAGAS = """Kamu penulis komedi situasi Indonesia untuk video kartun vertikal {detik} detik. Buat 5 premis yang benar-benar berbeda dengan mesin komedi ini: {mesin}.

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
PENEBAK = """Kamu penonton yang sudah bosan dengan video pendek. Untuk tiap premis (tanpa akhirnya) tebak akhirnya yang paling mungkin. Jawab hanya JSON: {"tebakan": [{"no": 0, "akhir": "..."}]}"""
JURI = """Kamu produser komedi yang galak; kebanyakan premis nilainya 3 sampai 5. Untuk tiap premis, nilai 0 sampai 10:
- "kejutan": seberapa jauh akhir sebenarnya dari tebakan penonton
- "logis": akhirnya masuk akal, petunjuknya adil, dan perilaku tiap tokoh wajar sebagai manusia
- "jelas": bisa dipahami sekali dengar tanpa penjelasan
- "pukulan": kalimat terakhirnya sendiri lucu, bukan sekadar menjelaskan
Jawab hanya JSON: {"nilai": [{"no": 0, "kejutan": 0, "logis": 0, "jelas": 0, "pukulan": 0, "cacat": "kelemahan terbesar dalam satu kalimat"}]}"""


def urutkan(P: list, nilai: list) -> list:
    """Nilai terendah ikut menentukan: satu kaki yang patah merusak seluruh cerita."""
    for x in nilai:
        if isinstance(x.get("no"), int) and 0 <= x["no"] < len(P):
            a = [float(x.get(k, 0)) for k in ("kejutan", "logis", "jelas", "pukulan")]
            P[x["no"]].update(nilai=dict(zip(("kejutan", "logis", "jelas", "pukulan"), a)), cacat=x.get("cacat", ""), skor=round(sum(a) / 4 + min(a), 2))
    return sorted(P, key=lambda p: -p.get("skor", 0))


def main():
    a = argparse.ArgumentParser()
    a.add_argument("id"), a.add_argument("--arah", default=""), a.add_argument("--detik", type=int, default=60), a.add_argument("--model", default="ember"), a.add_argument("--batas", type=float, default=20000)
    a = a.parse_args()

    def minta(sistem, isi):
        for _ in range(3):
            s, _u = tanya(a.model, [{"role": "system", "content": sistem}, {"role": "user", "content": isi}], a.batas, 24000, "medium")
            try:
                return ambil_json(s)
            except ValueError as e:
                galat = e
        raise RuntimeError(f"model tiga kali gagal: {galat}")

    def gagas(m):
        return [{"mesin": m, **p} for p in minta(PENGGAGAS.format(detik=a.detik, mesin=f"{m}: {MESIN[m]}", benda=", ".join(tools.cari("benda")["benda"]), arah=f"- {a.arah}" if a.arah else "", bahan=bahan("tokoh", "set")), "Buat lima premis.")["premis"]]

    with ThreadPoolExecutor(4) as p:
        P = [x for d in p.map(gagas, MESIN) for x in d]
    buta = [{"no": i, **{k: x.get(k) for k in ("judul", "tokoh", "awal", "tanjakan")}} for i, x in enumerate(P)]
    for t in minta(PENEBAK, json.dumps(buta, ensure_ascii=False))["tebakan"]:
        if isinstance(t.get("no"), int) and 0 <= t["no"] < len(P):
            P[t["no"]]["tebakan"] = t.get("akhir")
    P = urutkan(P, minta(JURI, json.dumps([{"no": i, **x} for i, x in enumerate(P)], ensure_ascii=False))["nilai"])
    f = D / f"premise-{a.id}.json"
    f.write_text(json.dumps(P, ensure_ascii=False, indent=1) + "\n", "utf8")
    for i, x in enumerate(P):
        print(f"\n[{i}] {x.get('skor')} {x['judul']} ({x['mesin']}, {x.get('set')}) {x.get('nilai')}\n  awal: {x.get('awal')}\n  tanjakan: {x.get('tanjakan')}\n  petunjuk: {x.get('petunjuk')}\n  akhir: {x.get('akhir')}\n  >> {x.get('kalimat_akhir')}\n  tebakan: {x.get('tebakan')}\n  cacat: {x.get('cacat')}")
    print(f"\n-> {f}")


if __name__ == "__main__":
    main()
