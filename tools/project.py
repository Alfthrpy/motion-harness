#!/usr/bin/env python3
"""Pelacak proyek. Status hanya ditulis di file tiket; papan dibuat dari situ.

python3 tools/project.py lanjut   posisi terakhir dan tiket yang siap
python3 tools/project.py papan    buat ulang papan tiket, daftar kesalahan, dan status di INDEX.md
python3 tools/project.py cek      periksa konsistensi; keluar dengan kode 1 bila ada masalah
"""
import re
import sys
from pathlib import Path

AKAR = Path(__file__).resolve().parents[1]
STATUS = ("todo", "doing", "blocked", "tinjau", "done")
BERES = ("tinjau", "done")  # tinjau: tinggal kriteria [pemilik] atau [lokal]
MULAI, AKHIR = "<!-- otomatis: mulai -->", "<!-- otomatis: akhir -->"


def baca(path: Path) -> dict:
    teks = path.read_text(encoding="utf-8")
    cocok = re.match(r"---\n(.*?)\n---\n", teks, re.S)
    data = {}
    for baris in cocok[1].splitlines() if cocok else []:
        kunci, _, nilai = baris.partition(":")
        data[kunci.strip()] = nilai.strip()
    return data | {"path": path, "teks": teks}


def muat(akar: Path):
    milestone = [baca(p) for p in sorted((akar / "milestones").glob("M*.md"))]
    spec = [baca(p) for p in sorted((akar / "specs").glob("*/SPEC-*.md"))]
    tiket = [baca(p) for p in sorted((akar / "tickets").glob("*/T-*.md"))]
    return milestone, spec, sorted(tiket, key=lambda t: t.get("id", ""))


def butuh(t: dict) -> list[str]:
    return [x.strip() for x in t.get("butuh", "").split(",") if x.strip()]


def siap(tiket: list[dict]) -> list[dict]:
    selesai = {t.get("id") for t in tiket if t.get("status") in BERES}
    return [t for t in tiket if t.get("status") == "todo" and set(butuh(t)) <= selesai]


def log_terakhir(akar: Path) -> Path | None:
    semua = sorted((akar / "logs").glob("[0-9]*.md"))
    return semua[-1] if semua else None


def bagian(teks: str, judul: str) -> str:
    cocok = re.search(rf"^## {re.escape(judul)}\n(.*?)(?=^## |\Z)", teks, re.S | re.M)
    return cocok[1].strip() if cocok else ""


def rel(path: Path, dari: Path) -> str:
    return path.relative_to(dari).as_posix()


def keluaran(akar: Path) -> dict[Path, str]:
    milestone, spec, tiket = muat(akar)
    papan = ["# Papan tiket", "", "Dibuat oleh `python3 tools/project.py papan`. Jangan disunting; ubah status di file tiket.", ""]
    ringkas = ["| Milestone | Isi | Spec | Selesai | Ditinjau |", "|---|---|---|---|---|"]
    for m in milestone:
        punya = [t for t in tiket if t.get("milestone") == m["id"]]
        papan += [f"## {m['id']}: {m['judul']}", "", "| Tiket | Judul | Spec | Butuh | Status |", "|---|---|---|---|---|"]
        papan += [f"| [{t['id']}]({rel(t['path'], akar / 'tickets')}) | {t['judul']} | {t['spec']} | {t.get('butuh') or '-'} | {t['status']} |"
                  for t in punya]
        papan.append("")
        tautan = ", ".join(f"[{s['id']}]({rel(s['path'], akar)})" for s in spec if s.get("milestone") == m["id"])
        tinjau = sum(t["status"] == "tinjau" for t in punya)
        ringkas.append(f"| [{m['id']}]({rel(m['path'], akar)}) | {m['judul']} | {tautan} | "
                       f"{sum(t['status'] == 'done' for t in punya)}/{len(punya)} | {tinjau} |")
    log = log_terakhir(akar)
    if log:
        ringkas += ["", f"Log terakhir: [{log.stem}]({rel(log, akar)})"]
    index = (akar / "INDEX.md").read_text(encoding="utf-8")
    if MULAI not in index or AKHIR not in index:
        raise SystemExit(f"INDEX.md: penanda {MULAI} dan {AKHIR} harus ada")
    awal, sisa = index.split(MULAI, 1)
    index = awal + MULAI + "\n" + "\n".join(ringkas) + "\n" + AKHIR + sisa.split(AKHIR, 1)[1]

    salah = ["# Kesalahan dan pelajaran", "",
             "Cari kata kunci pekerjaanmu di sini sebelum mulai. Salin [_TEMPLATE.md](_TEMPLATE.md) untuk menambah.",
             "`terbuka` = belum ada pencegah yang terbukti; `dicegah` = sudah menjadi aturan atau tes.", "",
             "Dibuat oleh `python3 tools/project.py papan`. Jangan disunting.", "",
             "| # | Pelajaran | Kata kunci | Status |", "|---|---|---|---|"]
    for p in sorted((akar / "mistakes").glob("K-*.md")):
        teks = p.read_text(encoding="utf-8")
        ambil = lambda pola: (re.search(pola, teks, re.M) or ["", "?"])[1]
        salah.append(f"| [{p.stem[:5]}]({p.name}) | {ambil(r'^# K-[0-9]+: (.+)$')} | {ambil(r'^Kata kunci: (.+)$')} | {ambil(r'^Status: (.+)$')} |")
    return {akar / "tickets/README.md": "\n".join(papan).rstrip() + "\n",
            akar / "mistakes/README.md": "\n".join(salah) + "\n",
            akar / "INDEX.md": index}


def periksa(akar: Path) -> list[str]:
    milestone, spec, tiket = muat(akar)
    masalah = []
    for jenis, daftar, wajib in (("milestone", milestone, ("id", "judul")),
                                 ("spec", spec, ("id", "judul", "milestone", "status")),
                                 ("tiket", tiket, ("id", "judul", "milestone", "spec", "status"))):
        terlihat = set()
        for d in daftar:
            di = rel(d["path"], akar)
            kurang = [k for k in wajib if not d.get(k)]
            if kurang:
                masalah.append(f"{di}: bagian atas kurang {', '.join(kurang)}")
            if d.get("id") in terlihat:
                masalah.append(f"{di}: id {d['id']} dipakai dua kali")
            terlihat.add(d.get("id"))
    if masalah:  # pemeriksaan lain butuh data dasar yang lengkap
        return masalah

    peta_m, peta_s, peta_t = ({d["id"]: d for d in x} for x in (milestone, spec, tiket))
    for d in spec + tiket:
        di = rel(d["path"], akar)
        if d["milestone"] not in peta_m:
            masalah.append(f"{di}: milestone {d['milestone']} tidak ada")
        elif d["path"].parent.name != peta_m[d["milestone"]]["path"].stem:
            masalah.append(f"{di}: harus berada di folder {peta_m[d['milestone']]['path'].stem}")
        if not d["path"].name.startswith(d["id"] + "-"):
            masalah.append(f"{di}: nama file harus diawali {d['id']}-")
    for s in spec:
        if not any(t["spec"] == s["id"] for t in tiket):
            masalah.append(f"{rel(s['path'], akar)}: belum punya tiket")
    for t in tiket:
        di = rel(t["path"], akar)
        if t["status"] not in STATUS:
            masalah.append(f"{di}: status \"{t['status']}\" tidak dikenal. Pilih: {', '.join(STATUS)}")
        if t["spec"] not in peta_s:
            masalah.append(f"{di}: {t['spec']} tidak ada")
        elif peta_s[t["spec"]]["milestone"] != t["milestone"]:
            masalah.append(f"{di}: milestone berbeda dengan {t['spec']}")
        for b in butuh(t):
            if b not in peta_t:
                masalah.append(f"{di}: butuh {b}, tetapi tiket itu tidak ada")
            elif t["status"] == "done" and peta_t[b]["status"] != "done":
                masalah.append(f"{di}: done, padahal {b} belum done. Pakai tinjau")
            elif t["status"] in ("doing", "tinjau") and peta_t[b]["status"] not in BERES:
                masalah.append(f"{di}: {t['status']}, padahal {b} belum tinjau atau done")
        kriteria = bagian(t["teks"], "Kriteria selesai")
        if not re.search(r"^- \[[ x]\] ", kriteria, re.M):
            masalah.append(f"{di}: kriteria selesai kosong")
        if t["status"] == "done":
            if "- [ ]" in kriteria:
                masalah.append(f"{di}: done, tetapi masih ada kriteria yang belum dicentang")
        if t["status"] == "tinjau":
            sisa = [b for b in kriteria.splitlines() if b.startswith("- [ ]")]
            if any("**[pemilik]**" not in b and "**[lokal]**" not in b for b in sisa):
                masalah.append(f"{di}: tinjau, tetapi ada kriteria terbuka yang bukan [pemilik] atau [lokal]")
            if not sisa and all(peta_t[b]["status"] == "done" for b in butuh(t) if b in peta_t):
                masalah.append(f"{di}: semua kriteria sudah dicentang. Ubah status menjadi done")
        if t["status"] in BERES and bagian(t["teks"], "Bukti") in ("", "Belum ada."):
            masalah.append(f"{di}: {t['status']}, tetapi bagian Bukti kosong")

    def berputar(i, jalur=()):
        return i in jalur or any(berputar(b, jalur + (i,)) for b in butuh(peta_t[i]) if b in peta_t)
    putaran = [i for i in peta_t if berputar(i)]
    if putaran:
        masalah.append(f"tickets: saling menunggu tanpa ujung: {', '.join(putaran)}")
    aktif = [t["id"] for t in tiket if t["status"] == "doing"]
    if len(aktif) > 1:
        masalah.append(f"tickets: hanya boleh satu doing, sekarang {', '.join(aktif)}")

    for p in sorted((akar / "logs").glob("[0-9]*.md")):
        if not re.match(r"\d{4}-\d\d-\d\d-\d\d-[a-z0-9-]+\.md$", p.name):
            masalah.append(f"{rel(p, akar)}: nama harus YYYY-MM-DD-NN-topik.md")
        if not bagian(p.read_text(encoding="utf-8"), "Posisi sekarang"):
            masalah.append(f"{rel(p, akar)}: bagian \"Posisi sekarang\" kosong")
    if not log_terakhir(akar):
        masalah.append("logs: belum ada log sesi")

    for p in sorted(akar.rglob("*.md")):
        if any(x in p.parts for x in ("node_modules", ".venv", "out", "models")):
            continue
        for tuju in re.findall(r"\]\(([^)#\s]+)[^)]*\)", p.read_text(encoding="utf-8")):
            if not re.match(r"[a-z]+:", tuju) and not (p.parent / tuju).exists():
                masalah.append(f"{rel(p, akar)}: tautan rusak {tuju}")
    for p, isi in keluaran(akar).items():
        if not p.exists() or p.read_text(encoding="utf-8") != isi:
            masalah.append(f"{rel(p, akar)}: belum mutakhir. Jalankan: python3 tools/project.py papan")
    return masalah


def lanjut(akar: Path) -> str:
    _, _, tiket = muat(akar)
    log = log_terakhir(akar)
    out = [f"LOG TERAKHIR: {rel(log, akar)}" if log else "LOG TERAKHIR: belum ada"]
    if log:
        teks = log.read_text(encoding="utf-8")
        out += [bagian(teks, "Posisi sekarang"), "", "BELUM / JEBAKAN", bagian(teks, "Belum / jebakan") or "-"]
    for judul, daftar in (("SEDANG DIKERJAKAN", [t for t in tiket if t.get("status") == "doing"]),
                          ("MENUNGGU PEMILIK ATAU LOKAL", [t for t in tiket if t.get("status") == "tinjau"]),
                          ("TERTAHAN", [t for t in tiket if t.get("status") == "blocked"]),
                          ("SIAP DIKERJAKAN", siap(tiket))):
        out += ["", judul] + ([f"- {t['id']} {t['judul']} ({rel(t['path'], akar)})" for t in daftar] or ["-"])
    return "\n".join(out)


def main() -> int:
    perintah = sys.argv[1] if len(sys.argv) == 2 else ""
    if perintah == "lanjut":
        print(lanjut(AKAR))
    elif perintah == "papan":
        for p, isi in keluaran(AKAR).items():
            p.write_text(isi, encoding="utf-8")
        print("Papan diperbarui.")
    elif perintah == "cek":
        masalah = periksa(AKAR)
        print("\n".join(masalah) if masalah else "Semua konsisten.")
        return bool(masalah)
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
