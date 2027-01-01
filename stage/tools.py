"""Delapan alat agen (SPEC-010). CLI dan MCP memanggil fungsi yang sama. Jawaban pendek; rincian ada di file."""
import json
import os
import subprocess
import sys
import time

from . import modules, quality, review, characters, video
from .direction import GERAK_KAM, nomori_naskah, pustaka
from .environment import AKAR
from .music import milik
from .suggest import pilihan

BATAS = 6000


def _jawab(d: dict, lanjut: str, batas: int = BATAS) -> dict:
    d = {**d, "langkah_berikutnya": lanjut}
    s = json.dumps(d, ensure_ascii=False)
    if len(s) <= batas:
        return d
    f = AKAR / "out/answer.json"
    f.parent.mkdir(exist_ok=True)
    f.write_text(s, "utf8")
    return {"ringkas": s[: batas - 400], "lengkap": str(f), "langkah_berikutnya": lanjut}


def mulai(id: str, kebutuhan: str = "", naskah: str = "") -> dict:
    """Mulai atau lanjutkan satu video. Bila konteksmu hilang, panggil ini dengan id yang sama."""
    d = video.folder(id)
    baru = not d.is_dir()
    d.mkdir(parents=True, exist_ok=True)
    c = d / "catatan.json"
    C = json.loads(c.read_text("utf8")) if c.is_file() else {"kebutuhan": "", "percobaan": {}}
    if kebutuhan:
        C["kebutuhan"] = kebutuhan
    if naskah:
        n = d / "naskah.txt"
        if n.is_file() and n.read_text("utf8").strip() != naskah.strip():
            raise ValueError("naskah pemilik sudah tersimpan dan berbeda. Naskah tidak boleh diubah agen; minta pemilik mengganti naskah.txt sendiri")
        n.write_text(naskah, "utf8")
    video.tulis(c, C)
    ada = {n: (d / f).is_file() for n, f in (("arahan", "arahan.json"), ("suara", "audio.wav"), ("lembar", "lembar.jpg"), ("draf", "draf.mp4"), ("final", "final.mp4"))}
    if not ada["arahan"]:
        lanjut = "Baca panduan('direction'), pilih bahan dengan cari(), lalu tulis_arahan()" + (". Dialog ditulis sebagai nomornya: {\"naskah\": 1, \"emosi\": ..., \"kamera\": ..., \"aksi\": [...]}, tanpa tokoh dan teks; semua nomor dipakai sekali dan berurutan" if (d / "naskah.txt").is_file() else "")
    elif not ada["suara"]:
        lanjut = "suara('buat')"
    elif not ada["draf"]:
        lanjut = "periksa() untuk tata letak, perbaiki temuannya, lihat() bila bisa melihat gambar, lalu render('draf')"
    else:
        lanjut = "periksa(), lalu render('final') bila bersih"
    info, dulu = review.untuk_agen(id)
    lanjut = dulu or lanjut
    return _jawab({"id": id, "baru": baru, **({"tinjauan": info} if info else {}), "kebutuhan": C["kebutuhan"], "sudah_ada": ada, **({"naskah_pemilik": nomori_naskah((d / "naskah.txt").read_text("utf8"))[:12000]} if (d / "naskah.txt").is_file() else {}), **({"arahan": json.loads((d / "arahan.json").read_text("utf8"))} if ada["arahan"] else {})}, lanjut, 24000)


def panduan(topik: str = "") -> str:
    ada = {f.stem: f for f in sorted((AKAR / "guides").glob("*.md"))}
    if topik not in ada:
        return f"Topik: {', '.join(ada)}" if not topik else f'topik "{topik}" tidak ada. {pilihan(topik, ada)}'
    return ada[topik].read_text("utf8")


def cari(jenis: str, kata: str = "") -> dict:
    """Jenis: tokoh, set, aksi, emosi, benda, bunyi, modul, gerak, kamera, musik, benda_set."""
    P = pustaka()
    baca = lambda f: json.loads(f.read_text("utf8"))
    if jenis == "tokoh":
        D = {i: {k: v for k, v in baca(AKAR / "characters" / f"{i}.json").items() if k in ("nama", "peran", "sifat", "cara_bicara", "kata_khas")} for i in P["tokoh"]}
    elif jenis == "set":
        D = {}
        for i in P["set"]:
            s = baca(AKAR / "set" / i / "set.json")
            t = {}
            for n, v in s["titik"].items():
                t.setdefault(v["jenis"], []).append(n)
            D[i] = {"nama": s.get("nama", i), "guna": s.get("guna", ""), **t}
    elif jenis in ("aksi", "emosi"):
        D = {k: {x: y for x, y in v.items() if x in ("guna", "isi", "wajib") and y} for k, v in P[jenis].items()}
    elif jenis == "bunyi":
        from .sound import BUNYI
        D = {k: v[1] for k, v in BUNYI.items()}
    elif jenis in ("modul", "gerak"):
        D = {f.stem: {k: v for k, v in baca(f).items() if k in ("guna", "isi", "contoh", "status")} for f in (AKAR / ("modules" if jenis == "modul" else "library/gestures")).glob("*.json")}
    elif jenis == "benda":
        D = dict.fromkeys(P["benda"], "bisa dipegang")
    elif jenis == "benda_set":
        from .factory.catalog import KATALOG
        D = {k: {"ukuran": [v["w"], v["h"], v["d"]] if "w" in v else v.get("ukuran"), "guna": v.get("guna", "")} for k, v in KATALOG.items()}
    elif jenis == "kamera":
        D = {"lebar": "seluruh ruangan dan tokoh", "sangat_dekat_<tokoh>": "mata dan mulut", "dekat_<tokoh>": "kepala dan bahu", "sedang_<tokoh>": "pinggang ke atas", "penuh_<tokoh>": "kepala sampai kaki", "dua_<a>_<b>": "dua orang", "bahu_<a>_<b>": "dari belakang a melihat b", "benda_<benda>": "benda dari dekat", "gerak_kamera": list(GERAK_KAM)}
    elif jenis == "musik":
        from .songs import LAGU, SUASANA
        D = {"suasana": {k: {"guna": v, "lagu": {n: L["rasa"] for n, L in LAGU.items() if L["suasana"] == k}} for k, v in SUASANA.items()}, "tanpa": "hening; kuat untuk bagian yang serius", "perintah_di_baris": {"henti": "musik putus di kata itu", "masuk": "musik mulai lagi; boleh ganti lagu", "naik": "lebih keras", "turun": "lebih pelan"}}
        D |= {n: "musik milik pemilik" for n in milik()}
    else:
        raise ValueError(f'jenis "{jenis}" tidak ada. {pilihan(jenis, ["tokoh", "set", "aksi", "emosi", "benda", "bunyi", "modul", "gerak", "kamera", "musik", "benda_set"])}')
    if kata:
        D = {k: v for k, v in D.items() if all(w in (k + json.dumps(v, ensure_ascii=False)).lower() for w in kata.lower().split())}
    return _jawab({jenis: D}, "Nama di atas dipakai persis di arahan" if D else "Tidak ada yang cocok. Buat sendiri lewat buat(); baca panduan('create')")


def _aksi_cerita(A: dict) -> dict[tuple, int]:
    """Aksi yang menggerakkan cerita, dihitung per adegan. Diubah waktunya atau dipindah barisnya boleh, hilang tidak."""
    n = {}
    for i, s in enumerate(A["adegan"]):
        for b in s["baris"]:
            for x in b.get("aksi") or []:
                if x.get("lakukan") in ("jalan", "ambil", "taruh", "beri", "makan"):
                    k = (i, x.get("siapa") or b.get("tokoh"), x["lakukan"], x.get("benda") or "")
                    n[k] = n.get(k, 0) + 1
    return n


def _jaga_aksi(id: str, lama: dict, baru: dict, alasan: str) -> None:
    """Sesudah ada temuan, model murah cenderung menghapus aksi supaya temuannya hilang (H2)."""
    dialog = lambda A: [[b.get("teks") for b in s["baris"]] for s in A["adegan"]]  # noqa: E731
    if dialog(lama) != dialog(baru):
        return
    a, b = _aksi_cerita(lama), _aksi_cerita(baru)
    hilang = [f"adegan {k[0]}: {k[1]} {k[2]} {k[3]}".strip() for k, v in a.items() if b.get(k, 0) < v]
    if hilang and not alasan:
        raise ValueError(f'aksi cerita hilang: {"; ".join(hilang)}. Kembalikan dan perbaiki posisinya (jalan lebih dulu, atau pindahkan bendanya). Bila memang harus dibuang, sertakan "buang_aksi": "alasannya" di arahan; pemilik akan membacanya')
    if hilang:
        with (video.folder(id) / "dibuang.jsonl").open("a", encoding="utf8") as f:
            f.write(json.dumps({"aksi": hilang, "alasan": alasan}, ensure_ascii=False) + "\n")


def tulis_arahan(id: str, arahan: dict | str, baris: str = "") -> dict:
    """Simpan dan periksa arahan. Semua galat dikembalikan sekaligus. Untuk mengubah satu baris saja: baris="0.2" dan arahan berisi baris pengganti itu. Untuk mengubah posisi, benda, atau musik satu adegan: baris="0" dan arahan berisi kunci yang diganti saja."""
    if isinstance(arahan, str):
        try:
            arahan = json.loads(arahan)
        except json.JSONDecodeError as e:
            raise ValueError(f"JSON rusak di baris {e.lineno} kolom {e.colno}: {e.msg}. Di sekitar: {arahan[max(0, e.pos - 40):e.pos + 20]!r}") from None
    alasan = str(arahan.pop("buang_aksi", "") or "").strip() if isinstance(arahan, dict) else ""
    if not baris and isinstance(arahan, dict) and "adegan" not in arahan and isinstance(arahan.get("naskah"), int) and (video.folder(id) / "arahan.json").is_file():
        nomor = [f"{i}.{j}" for i, s in enumerate(video.muat(id)["adegan"]) for j, b in enumerate(s["baris"]) if b.get("teks")]  # satu baris dikirim tanpa menyebut letaknya
        baris = nomor[arahan["naskah"] - 1] if 0 < arahan["naskah"] <= len(nomor) else ""
    if baris:
        a, _, b = baris.partition(".")
        A = video.muat(id)
        if a.isdigit() and not b and int(a) < len(A["adegan"]):  # isi adegan: posisi, benda, musik, dan lainnya; baris yang tidak dikirim tetap
            A["adegan"][int(a)] = {**A["adegan"][int(a)], **arahan}
        elif not (a.isdigit() and b.isdigit() and int(a) < len(A["adegan"]) and int(b) < len(A["adegan"][int(a)]["baris"])):
            raise ValueError(f'baris "{baris}" tidak ada. Tulis adegan.baris, misalnya 0.2. Adegan: {[len(s["baris"]) for s in A["adegan"]]} baris, dihitung dari 0')
        else:
            lama_ = A["adegan"][int(a)]["baris"][int(b)]
            A["adegan"][int(a)]["baris"][int(b)] = arahan if {"teks", "diam", "naskah"} & set(arahan) else {**{k: lama_[k] for k in ("tokoh", "teks", "diam") if k in lama_}, **arahan}
        arahan = A
    from .story import catatan
    d = video.folder(id)
    lama = video.muat(id) if (d / "rencana.json").is_file() and (d / "arahan.json").is_file() else None
    A = video.simpan_arahan(id, arahan, (lambda A: _jaga_aksi(id, lama, A, alasan)) if lama else None)
    return _jawab({"tersimpan": f"video/{id}/arahan.json", "adegan": len(A["adegan"]), "baris": sum(len(s["baris"]) for s in A["adegan"]), "catatan_cerita": catatan(A)}, "Pertimbangkan catatan cerita, lalu suara('buat')")


def suara(aksi: str, id: str = "", penyedia: str = "", tokoh_: str = "", pilih: str = "") -> dict:
    """aksi: periksa, daftar, usul, pilih, biaya, buat."""
    from . import voice as S
    if aksi == "periksa":
        return _jawab({n: S.penyedia(n).periksa() for n in ([penyedia] if penyedia else S.PENYEDIA)}, "suara('buat') bila siap")
    nama = penyedia or "dalang"
    if aksi == "daftar":
        return _jawab({"suara": S.penyedia(nama).suara()}, "suara('usul', tokoh_='...') untuk usulan dari kartu")
    if aksi in ("usul", "pilih"):
        f = AKAR / "characters" / f"{tokoh_}.json"
        if not f.is_file():
            raise ValueError(f'tokoh_ "{tokoh_}" tidak ada. {pilihan(tokoh_, pustaka()["tokoh"])}')
        k, D = json.loads(f.read_text("utf8")), S.penyedia(nama).suara()
        if aksi == "pilih":
            if pilih not in D:
                raise ValueError(f'pilih: suara "{pilih}" tidak ada di {nama}. {pilihan(pilih, D)}')
            kini = k.setdefault("suara", {}).get(nama)
            if kini and kini != pilih:  # kartu dipakai bersama; suara tokoh tidak boleh berubah di video lain
                raise ValueError(f'{tokoh_} sudah memakai suara {nama} "{kini}" di semua video. Pakai itu. Bila video ini memang perlu suara lain, tulis di arahan: "suara": {{"penyedia": "{nama}", "tokoh": {{"{tokoh_.split("@")[0]}": "{pilih}"}}}}')
            k["suara"][nama] = pilih
            video.tulis(f, k)
            return _jawab({"tokoh": tokoh_, nama: pilih}, "suara('buat')")
        kata = set(f"{k.get('peran', '')} {k.get('sifat', '')} {k.get('cara_bicara', '')}".lower().replace(",", " ").split())
        pakai = {json.loads(q.read_text("utf8")).get("suara", {}).get(nama) for q in (AKAR / "characters").glob("*.json") if q != f}
        urut = sorted(D, key=lambda s: (s in pakai, -len(kata & set(str(D[s]).lower().replace(",", " ").split()))))[:3]
        if not S.penyedia(nama).berbayar:
            import soundfile as sf
            contoh = f"Halo, saya {k['nama']}. {' '.join(str(x).capitalize() + '.' for x in k.get('kata_khas', [])[:2])}"
            keluar = {}
            for s, (x, sr, *_) in zip(urut, S.buat(nama, [{"teks": contoh, "suara": s} for s in urut])):
                g = AKAR / "out/voice-samples" / f"{tokoh_}-{s}.wav"
                g.parent.mkdir(parents=True, exist_ok=True)
                sf.write(g, x, sr)
                keluar[s] = {"ciri": D[s], "contoh": str(g)}
        else:
            keluar = {s: {"ciri": D[s]} for s in urut}
        return _jawab({"usulan": keluar}, f"suara('pilih', tokoh_='{tokoh_}', penyedia='{nama}', pilih='{urut[0]}')")
    if aksi == "biaya":
        n, batas, b = video.baris_suara(video.muat(id))
        return _jawab({**S.rencana_biaya(S.penyedia(n), [x for _, x in b]), "batas": batas}, "suara('buat')")
    if aksi == "buat":
        return _jawab(video.siapkan(id), "periksa() sekarang, sebelum render: tata letak sudah bisa diperiksa. Lalu lihat() bila bisa melihat gambar")
    raise ValueError(f'aksi "{aksi}" tidak ada. {pilihan(aksi, ["periksa", "daftar", "usul", "pilih", "biaya", "buat"])}')


def lihat(id: str, waktu: list[float] | None = None, baris: str = "") -> dict:
    """Lembar frame. baris="0.2" menampilkan enam frame dari adegan 0 baris 2."""
    return _jawab(video.lihat(id, waktu, baris or None), "Buka gambar lembar. Bila ada yang salah, ubah arahan; bila tidak, render('draf')")


def buat(jenis: str, isi: dict | str) -> dict:
    """Buat tokoh, set, gerak, atau modul. Hasil gerak dan modul masuk karantina sampai disetujui pemilik."""
    isi = json.loads(isi) if isinstance(isi, str) else isi
    if jenis == "tokoh":
        return _jawab(characters.simpan(isi), f"Lihat lembarnya, lalu suara('usul', tokoh_='{isi['id']}')")
    if jenis == "figuran":
        return _jawab(characters.simpan(characters.figuran(int(isi["nomor"]))), "Pakai id ini di arahan.tokoh")
    if jenis == "gerak":
        return _jawab(modules.buat_gerak(isi.get("nama", ""), isi.get("langkah") or [], isi.get("guna", "")), "Pakai sebagai aksi di arahan, lalu lihat() barisnya")
    if jenis == "modul":
        return _jawab(modules.buat_modul(isi.get("nama", ""), isi.get("kode", ""), {k: v for k, v in isi.items() if k in ("guna", "isi", "contoh", "pembuat", "lisensi")}, isi.get("set", "uji@1"), isi.get("ganti", False)), "Lihat gambarnya, lalu pasang di adegan.modul")
    if jenis == "set":
        from .factory.set import GalatSet, rakit
        if (AKAR / "set" / str(isi.get("id")) / "set.json").is_file() and not isi.pop("timpa", False):
            n, _, v = str(isi["id"]).partition("@")
            raise GalatSet([f"{isi['id']} sudah ada dan mungkin dipakai video lain. Pakai id {n}@{int(v or 1) + 1}"])
        rakit(isi)  # galat denah muncul sekarang, sebelum pekerjaan panjang
        f = AKAR / "out/layouts" / f"{isi['id']}.json"
        video.tulis(f, isi)
        return _latar("set", f"set-{isi['id']}", ["set", str(f)])
    raise ValueError(f'jenis "{jenis}" tidak ada. {pilihan(jenis, ["tokoh", "figuran", "gerak", "modul", "set"])}')


def _segar(id_: str) -> None:
    """Rencana lama membuat pemeriksa dan render bekerja pada arahan yang sudah tidak ada."""
    d = video.folder(id_)
    if (d / "rencana.json").is_file() and (d / "arahan.json").is_file() and (d / "arahan.json").stat().st_mtime_ns > (d / "rencana.json").stat().st_mtime_ns:
        raise ValueError("arahan berubah sejak suara('buat') terakhir. Jalankan suara('buat') dulu; kalau tidak, yang diperiksa dan dirender adalah arahan lama")


def periksa(id: str) -> dict:
    _segar(id)
    h = quality.periksa(id)
    lanjut = "Perbaiki temuan dari yang paling awal, lalu suara('buat') dan periksa() lagi" if h["jumlah"] else "render('draf')" if h["video"].startswith("belum") else "render('final'), lalu minta pemilik menilai"
    f = video.folder(id) / "dibuang.jsonl"
    if f.is_file():
        h["aksi_dibuang"] = [json.loads(x) for x in f.read_text("utf8").splitlines()]
    return _jawab(h, lanjut)


def render(id: str, mode: str = "draf", tunggu: int = 50) -> dict:
    """Mulai render di latar. Panggil lagi dengan isi sama untuk menanyakan kemajuan."""
    if mode not in ("draf", "final"):
        raise ValueError(f'mode "{mode}" tidak ada. {pilihan(mode, ["draf", "final"])}')
    _segar(id)
    video.muat(id, "rencana.json")
    return _latar("render", f"render-{id}-{mode}", ["render", id, "--mode", mode], tunggu)


def _latar(apa: str, nama: str, perintah: list[str], tunggu: int = 50) -> dict:
    """Jalankan perintah CLI di latar; keadaannya di file supaya bisa ditanya oleh proses lain."""
    d = AKAR / "out/jobs"
    d.mkdir(parents=True, exist_ok=True)
    catat, keluar = d / f"{nama}.json", d / f"{nama}.log"
    K = json.loads(catat.read_text("utf8")) if catat.is_file() else {}
    if not (K and _hidup(K["pid"])) and not (K and not K.get("dibaca")):
        with keluar.open("w") as f:
            p = subprocess.Popen([sys.executable, "-m", "stage", *perintah], stdout=f, stderr=subprocess.STDOUT, cwd=AKAR, start_new_session=os.name != "nt")
        K = {"pid": p.pid, "mulai": time.time(), "dibaca": False}
        _ANAK[p.pid] = p
        video.tulis(catat, K)
    batas = time.time() + tunggu
    while _hidup(K["pid"]) and time.time() < batas:
        time.sleep(0.4)
    isi = keluar.read_text("utf8", "replace").strip().splitlines()
    if _hidup(K["pid"]):
        return _jawab({"status": "berjalan", "kemajuan": isi[-1] if isi else "menyiapkan", "detik": round(time.time() - K["mulai"])}, f"Panggil {apa} lagi dengan isi yang sama untuk melihat kemajuan")
    K["dibaca"] = True
    video.tulis(catat, K)
    try:
        return _jawab({"status": "selesai", **json.loads(isi[-1])}, "periksa() lalu tonton hasilnya" if apa == "render" else "cari('set') untuk melihat titiknya")
    except (ValueError, IndexError):
        return _jawab({"status": "gagal", "galat": "\n".join(isi[-4:])[:900]}, "Perbaiki penyebabnya lalu ulangi")


_ANAK: dict[int, subprocess.Popen] = {}


def _hidup(pid: int) -> bool:
    if pid in _ANAK:
        return _ANAK[pid].poll() is None
    if os.name == "nt":
        return str(pid) in subprocess.run(["tasklist", "/FI", f"PID eq {pid}"], capture_output=True, text=True).stdout
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False
