"""Ruang penulis: model murah menulis dialog, pembaca yang tidak tahu rencananya mencari lubang, lalu penulis merevisi (SPEC-009).

  python tools/script.py <id> "<kebutuhan>" [--model ember] [--versi 3] [--putaran 3] [--batas 20000]
Hasil: video/<id>/naskah.txt, dipakai kata demi kata oleh tools/agent.py --naskah. Jejaknya di docs/research/model-trials/script-<id>.jsonl.
Pembaca hanya menemukan hal yang bisa ditunjuk (bertentangan, membingungkan). Lucu atau tidak tetap dinilai pemilik.
"""
import argparse
import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools.model_trial import D, ambil_json, bahan, tanya  # noqa: E402
from stage import tools  # noqa: E402
from stage.direction import _dialog  # noqa: E402
from stage.video import folder  # noqa: E402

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

PEMBACA = """Kamu penonton biasa yang MENDENGAR dialog ini sekali, sambil lalu, tanpa tahu rencana penulisnya. Jangan menebak dengan murah hati: kalau sesuatu tidak dikatakan, anggap kamu tidak tahu. Jawab hanya JSON:
{"cerita": "ceritakan ulang dalam tiga kalimat: siapa mau apa, kenapa mendesak, apa halangannya, bagaimana selesai", "ingin": {"TOKOH": "keinginannya"}, "tidak_jelas": ["kutipan kalimat yang artinya tidak langsung tertangkap sekali dengar, atau tidak nyambung dengan kalimat sebelumnya"], "lubang": [{"kutipan": "kalimat persis", "masalah": "mengapa bertentangan, tidak masuk akal, atau tidak bisa dipahami", "berat": 1}], "datar": ["kutipan kalimat yang bisa dihapus, atau yang terdengar kaku dan diganjal kata kosong sehingga bukan seperti orang ngobrol"], "terbaik": ["kutipan yang wajib dipertahankan"]}
berat: 3 = merusak cerita; 2 = penonton bingung sesaat; 1 = kecil. Daftar boleh kosong."""

COCOK = """Bandingkan rencana penulis dengan cerita yang ditangkap penonton. Jawab hanya JSON: {"meleset": ["hal penting di rencana yang tidak ditangkap atau ditangkap keliru"], "skor": 0}
skor 0 sampai 10: 10 = penonton menangkap tujuan, alasan mendesak, halangan, akibat pilihan tokoh, dan penyelesaiannya dengan tepat."""


def lisan(naskah: str) -> dict:
    """Ukuran kalimat telegram: mesin suara membacanya patah-patah dan penonton kehilangan konteks."""
    K = [(len(k.split()), k.strip()) for _, t in _dialog(naskah) for k in re.split(r"(?<=[.!?])\s+", t) if k.strip()]
    pendek = [k for n, k in K if n <= 3]
    return {"rata_kata": round(sum(n for n, _ in K) / max(1, len(K)), 1), "bagian_pendek": round(len(pendek) / max(1, len(K)), 2), "pendek": pendek[:12]}


LUCU = """Ceritanya sudah utuh. Sekarang perkuat komedinya tanpa mengubah alur, urutan adegan, atau siapa tahu apa.
- Lucu lahir dari watak: orang yang salah tetapi yakin, orang yang menolak mengaku, orang yang menjawab pertanyaan lain. Bukan dari pelesetan atau kata aneh.
- Tiap adegan punya satu kalimat yang paling lucu, diletakkan di akhir adegan atau tepat sebelum (diam).
- Satu lelucon muncul tiga kali dengan arti yang berubah; yang ketiga menutup video dan membalik kalimat pembuka.
- Jangan memendekkan kalimat menjadi gaya telegram dan jangan membuang kata yang membuat cerita bisa diikuti.
- Ganti kalimat yang hanya memberi informasi dengan kalimat yang memberi informasi sambil membuka watak.
- Pastikan batas panggung dipatuhi: semua yang bicara hadir, tanpa telepon.
Tulis ulang RENCANA dan NASKAH lengkap dengan bentuk yang sama."""


def pisah(s: str) -> tuple[str, str]:
    m = re.split(r"^\W*NASKAH\W*$", s, maxsplit=1, flags=re.M)
    if len(m) != 2 or len(_dialog(m[1])) < 10:
        raise ValueError(f"bagian NASKAH tidak terbaca ({len(s)} huruf)")
    return m[0].strip(), re.sub(r"^[*_`#\s]+(?=[A-Z(])|[*`]+", "", m[1].strip(), flags=re.M)


def nilai(K: dict) -> float:
    L = K.get("lisan", {})
    return 4 * (10 - K.get("cocok", {}).get("skor", 10)) + 2 * len(K.get("tidak_jelas", [])) + 8 * max(0, 6.5 - L.get("rata_kata", 7)) + 60 * max(0, L.get("bagian_pendek", 0) - 0.25) + sum({3: 10, 2: 3, 1: 1}.get(x.get("berat"), 1) for x in K.get("lubang", [])) + 0.5 * len(K.get("datar", []))


def panduan_penulis(detik: int) -> str:
    """Cerita pendek tidak diberi aturan bentuk cerita panjang (banyak adegan dan tempat), hanya bagian kalimat lisannya."""
    panjang = tools.panduan("long_story")
    if detik >= 90:
        return tools.panduan("story") + "\n\n" + panjang
    B = re.split(r"(?m)^(?=## )", panjang)
    ambil = [b for b in B if b.startswith(("## Rencanakan", "## Kalimat", "## Contoh"))]
    return tools.panduan("story") + f"\n\n# Batas video ini\nSatu adegan, satu tempat, sekitar {detik} detik: {round(detik * 1.9)} sampai {round(detik * 2.4)} kata dialog ditambah 4 sampai 6 (diam).\n\n" + "".join(ambil)


def main():
    a = argparse.ArgumentParser()
    a.add_argument("id"), a.add_argument("kebutuhan"), a.add_argument("--model", default="ember"), a.add_argument("--versi", type=int, default=3), a.add_argument("--putaran", type=int, default=3), a.add_argument("--batas", type=float, default=20000), a.add_argument("--detik", type=int, default=110), a.add_argument("--tanpa-lucu", action="store_true"), a.add_argument("--lanjut", action="store_true", help="mulai dari naskah terbaik di jejak sebelumnya")
    a = a.parse_args()
    awal = [{"role": "system", "content": PENULIS.format(panduan=panduan_penulis(a.detik), bahan=bahan("tokoh", "set"), benda=", ".join(tools.cari("benda")["benda"]))}, {"role": "user", "content": f"Kebutuhan: {a.kebutuhan}"}]
    lama = [json.loads(x) for x in (D / f"script-{a.id}.jsonl").read_text("utf8").splitlines()] if a.lanjut else []
    jejak = (D / f"script-{a.id}.jsonl").open("a" if a.lanjut else "w", encoding="utf8")

    def coba(pesan, urai):
        for ke in range(3):
            s, u = tanya(a.model, pesan, a.batas, 24000, "medium")  # tanpa batas, Ember menghabiskan jatah token untuk berpikir (K-017)
            try:
                return s, urai(s), u["rupiah"]
            except ValueError as e:
                galat = e
        raise RuntimeError(f"model tiga kali gagal: {galat}")

    def baca(rencana, naskah):
        _, K, r = coba([{"role": "system", "content": PEMBACA}, {"role": "user", "content": naskah}], ambil_json)
        _, C, q = coba([{"role": "system", "content": COCOK}, {"role": "user", "content": f"RENCANA\n{rencana}\n\nYANG DITANGKAP PENONTON\n{json.dumps({k: K.get(k) for k in ('cerita', 'ingin')}, ensure_ascii=False)}"}], ambil_json)
        return None, {**K, "cocok": C, "lisan": lisan(naskah)}, r + q

    def versi(n):
        s, (rencana, naskah), r1 = coba(awal, pisah)
        _, K, r2 = baca(rencana, naskah)
        return {"versi": n, "putaran": 0, "jawaban": s, "rencana": rencana, "naskah": naskah, "pembaca": K, "nilai": nilai(K), "rupiah": r1 + r2}

    def catat(H):
        jejak.write(json.dumps({k: v for k, v in H.items() if k != "jawaban"}, ensure_ascii=False) + "\n"), jejak.flush()
        print(f"versi {H['versi']} putaran {H['putaran']}: {len(_dialog(H['naskah']))} baris, {sum(len(t.split()) for _, t in _dialog(H['naskah']))} kata, {len(H['pembaca'].get('lubang', []))} lubang, {len(H['pembaca'].get('tidak_jelas', []))} tidak jelas, tertangkap {H['pembaca']['cocok'].get('skor')}/10, {H['pembaca']['lisan']['rata_kata']} kata/kalimat, nilai {H['nilai']:.1f} (kecil lebih baik), Rp{H['rupiah']:.0f}", flush=True)

    V = [{**H, "jawaban": f"RENCANA\n{H['rencana']}\nNASKAH\n{H['naskah']}"} for H in lama]
    if not V:
        with ThreadPoolExecutor(3) as p:
            V = list(p.map(versi, range(1, a.versi + 1)))
        for H in V:
            catat(H)
    baik = min(V, key=lambda H: H["nilai"])
    for k in range(1, a.putaran + 1):
        if baik["nilai"] < 6:
            break
        minta = "Penonton yang tidak tahu rencanamu melaporkan ini:\n" + json.dumps(baik["pembaca"], ensure_ascii=False, indent=1) + "\n\nPerbaiki sebabnya, bukan hanya kalimatnya. Jangan menambal dengan kalimat penjelasan. Ganti kalimat datar dengan yang mengubah keadaan, pertahankan yang terbaik. Tulis ulang RENCANA dan NASKAH lengkap dengan bentuk yang sama."
        s, (rencana, naskah), r1 = coba([*awal, {"role": "assistant", "content": baik["jawaban"]}, {"role": "user", "content": minta}], pisah)
        _, K, r2 = baca(rencana, naskah)
        H = {"versi": baik["versi"], "putaran": k, "jawaban": s, "rencana": rencana, "naskah": naskah, "pembaca": K, "nilai": nilai(K), "rupiah": r1 + r2}
        catat(H)
        if H["nilai"] < baik["nilai"]:
            baik = H
    if not a.tanpa_lucu:
        calon = []
        def perkuat(n):
            s, (rencana, naskah), r1 = coba([*awal, {"role": "assistant", "content": baik["jawaban"]}, {"role": "user", "content": LUCU}], pisah)
            _, K, r2 = baca(rencana, naskah)
            return {"versi": f"lucu-{n}", "putaran": 0, "jawaban": s, "rencana": rencana, "naskah": naskah, "pembaca": K, "nilai": nilai(K), "rupiah": r1 + r2}
        with ThreadPoolExecutor(3) as p:
            calon = list(p.map(perkuat, range(1, 4)))
        for H in calon:
            catat(H)
        utuh = [H for H in calon if H["nilai"] <= baik["nilai"] + 4]
        baik = min(utuh, key=lambda H: H["nilai"]) if utuh else baik  # lelucon yang merusak cerita ditolak
    f = folder(a.id) / "naskah.txt"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(baik["naskah"] + "\n", "utf8")
    print(f"dipakai: versi {baik['versi']} putaran {baik['putaran']} -> {f}")


if __name__ == "__main__":
    main()
