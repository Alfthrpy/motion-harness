"""Ruang penulis: model murah menulis dialog, pembaca yang tidak tahu rencananya mencari lubang, lalu penulis merevisi (SPEC-009).

  python alat/naskah.py <id> "<kebutuhan>" [--model ember] [--versi 3] [--putaran 3] [--batas 20000]
Hasil: video/<id>/naskah.txt, dipakai kata demi kata oleh alat/agen.py --naskah. Jejaknya di docs/riset/uji-model/naskah-<id>.jsonl.
Pembaca hanya menemukan hal yang bisa ditunjuk (bertentangan, membingungkan). Lucu atau tidak tetap dinilai pemilik.
"""
import argparse
import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from alat.uji_model import D, ambil_json, bahan, tanya  # noqa: E402
from panggung import alat  # noqa: E402
from panggung.arahan import _dialog  # noqa: E402
from panggung.video import folder  # noqa: E402

PENULIS = """Kamu penulis sitkom Indonesia. Tulis naskah untuk video kartun 3D pendek. Tokoh dan tempat hanya dari daftar. Bahasa lisan sehari-hari; tiap tokoh punya cara bicara sendiri, tetapi kata khasnya paling banyak muncul dua kali.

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

PEMBACA = """Kamu penonton yang teliti. Di bawah ini dialog sebuah sitkom pendek; kamu tidak tahu rencana penulisnya. Ikuti siapa tahu apa sejak kapan. Jawab hanya JSON:
{"cerita": "dua kalimat menurut pemahamanmu", "ingin": {"TOKOH": "keinginannya"}, "lubang": [{"kutipan": "kalimat persis", "masalah": "mengapa bertentangan, tidak masuk akal, atau tidak bisa dipahami", "berat": 1}], "datar": ["kutipan kalimat yang bisa dihapus tanpa kehilangan apa pun"], "terbaik": ["kutipan yang wajib dipertahankan"]}
berat: 3 = merusak cerita (tokoh lupa hal yang sudah ia dengar, tujuan berubah tanpa sebab, penyelesaian tidak menyelesaikan); 2 = penonton bingung sesaat; 1 = kecil. Hanya tulis lubang yang bisa kamu buktikan dengan kutipan. Daftar boleh kosong."""


LUCU = """Ceritanya sudah utuh. Sekarang perkuat komedinya tanpa mengubah alur, urutan adegan, atau siapa tahu apa.
- Lucu lahir dari watak: orang yang salah tetapi yakin, orang yang menolak mengaku, orang yang menjawab pertanyaan lain. Bukan dari pelesetan atau kata aneh.
- Tiap adegan punya satu kalimat yang paling lucu, diletakkan di akhir adegan atau tepat sebelum (diam).
- Satu lelucon muncul tiga kali dengan arti yang berubah; yang ketiga menutup video dan membalik kalimat pembuka.
- Ganti kalimat yang hanya memberi informasi dengan kalimat yang memberi informasi sambil membuka watak.
- Pastikan batas panggung dipatuhi: semua yang bicara hadir, tanpa telepon.
Tulis ulang RENCANA dan NASKAH lengkap dengan bentuk yang sama."""


def pisah(s: str) -> tuple[str, str]:
    m = re.split(r"^\W*NASKAH\W*$", s, maxsplit=1, flags=re.M)
    if len(m) != 2 or len(_dialog(m[1])) < 10:
        raise ValueError(f"bagian NASKAH tidak terbaca ({len(s)} huruf)")
    return m[0].strip(), re.sub(r"^[*_`#\s]+(?=[A-Z(])|[*`]+", "", m[1].strip(), flags=re.M)


def nilai(K: dict) -> float:
    return sum({3: 10, 2: 3, 1: 1}.get(x.get("berat"), 1) for x in K.get("lubang", [])) + 0.5 * len(K.get("datar", []))


def main():
    a = argparse.ArgumentParser()
    a.add_argument("id"), a.add_argument("kebutuhan"), a.add_argument("--model", default="ember"), a.add_argument("--versi", type=int, default=3), a.add_argument("--putaran", type=int, default=3), a.add_argument("--batas", type=float, default=20000), a.add_argument("--tanpa-lucu", action="store_true"), a.add_argument("--lanjut", action="store_true", help="mulai dari naskah terbaik di jejak sebelumnya")
    a = a.parse_args()
    awal = [{"role": "system", "content": PENULIS.format(panduan=alat.panduan("cerita") + "\n\n" + alat.panduan("cerita_panjang"), bahan=bahan("tokoh", "set"), benda=", ".join(alat.cari("benda")["benda"]))}, {"role": "user", "content": f"Kebutuhan: {a.kebutuhan}"}]
    lama = [json.loads(x) for x in (D / f"naskah-{a.id}.jsonl").read_text("utf8").splitlines()] if a.lanjut else []
    jejak = (D / f"naskah-{a.id}.jsonl").open("a" if a.lanjut else "w", encoding="utf8")

    def coba(pesan, urai):
        for ke in range(3):
            s, u = tanya(a.model, pesan, a.batas, 24000, "medium")  # tanpa batas, Ember menghabiskan jatah token untuk berpikir (K-017)
            try:
                return s, urai(s), u["rupiah"]
            except ValueError as e:
                galat = e
        raise RuntimeError(f"model tiga kali gagal: {galat}")

    def versi(n):
        s, (rencana, naskah), r1 = coba(awal, pisah)
        _, K, r2 = coba([{"role": "system", "content": PEMBACA}, {"role": "user", "content": naskah}], ambil_json)
        return {"versi": n, "putaran": 0, "jawaban": s, "rencana": rencana, "naskah": naskah, "pembaca": K, "nilai": nilai(K), "rupiah": r1 + r2}

    def catat(H):
        jejak.write(json.dumps({k: v for k, v in H.items() if k != "jawaban"}, ensure_ascii=False) + "\n"), jejak.flush()
        print(f"versi {H['versi']} putaran {H['putaran']}: {len(_dialog(H['naskah']))} baris, {sum(len(t.split()) for _, t in _dialog(H['naskah']))} kata, {len(H['pembaca'].get('lubang', []))} lubang, nilai {H['nilai']} (kecil lebih baik), Rp{H['rupiah']:.0f}", flush=True)

    V = [{**H, "jawaban": f"RENCANA\n{H['rencana']}\nNASKAH\n{H['naskah']}"} for H in lama]
    if not V:
        with ThreadPoolExecutor(3) as p:
            V = list(p.map(versi, range(1, a.versi + 1)))
        for H in V:
            catat(H)
    baik = min(V, key=lambda H: H["nilai"])
    for k in range(1, a.putaran + 1):
        if not any(x.get("berat", 1) > 1 for x in baik["pembaca"].get("lubang", [])):
            break
        minta = "Penonton yang tidak tahu rencanamu melaporkan ini:\n" + json.dumps(baik["pembaca"], ensure_ascii=False, indent=1) + "\n\nPerbaiki sebabnya, bukan hanya kalimatnya. Jangan menambal dengan kalimat penjelasan. Ganti kalimat datar dengan yang mengubah keadaan, pertahankan yang terbaik. Tulis ulang RENCANA dan NASKAH lengkap dengan bentuk yang sama."
        s, (rencana, naskah), r1 = coba([*awal, {"role": "assistant", "content": baik["jawaban"]}, {"role": "user", "content": minta}], pisah)
        _, K, r2 = coba([{"role": "system", "content": PEMBACA}, {"role": "user", "content": naskah}], ambil_json)
        H = {"versi": baik["versi"], "putaran": k, "jawaban": s, "rencana": rencana, "naskah": naskah, "pembaca": K, "nilai": nilai(K), "rupiah": r1 + r2}
        catat(H)
        if H["nilai"] < baik["nilai"]:
            baik = H
    if not a.tanpa_lucu:
        calon = []
        def perkuat(n):
            s, (rencana, naskah), r1 = coba([*awal, {"role": "assistant", "content": baik["jawaban"]}, {"role": "user", "content": LUCU}], pisah)
            _, K, r2 = coba([{"role": "system", "content": PEMBACA}, {"role": "user", "content": naskah}], ambil_json)
            return {"versi": f"lucu-{n}", "putaran": 0, "jawaban": s, "rencana": rencana, "naskah": naskah, "pembaca": K, "nilai": nilai(K), "rupiah": r1 + r2}
        with ThreadPoolExecutor(3) as p:
            calon = list(p.map(perkuat, range(1, 4)))
        for H in calon:
            catat(H)
        utuh = [H for H in calon if not any(x.get("berat", 1) > 2 for x in H["pembaca"].get("lubang", []))]
        baik = min(utuh, key=lambda H: H["nilai"]) if utuh else baik  # lelucon yang merusak cerita ditolak
    f = folder(a.id) / "naskah.txt"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(baik["naskah"] + "\n", "utf8")
    print(f"dipakai: versi {baik['versi']} putaran {baik['putaran']} -> {f}")


if __name__ == "__main__":
    main()
