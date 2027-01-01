"""Mengukur model murah memakai panduan dan pemeriksa yang sama dengan alat agen.

  python tools/model_trial.py <peran> [--model deepseek|ember] [--ulang 1] [--batas 10000] [--hanya 0,3]
peran: direction, set, gesture, module. Biaya total lintas menjalankan dicatat di docs/research/model-trials/cost.json dan dihentikan pada batas.
Lewat Kenari; alamat dan kunci dari LLM_BASE_URL dan LLM_API_KEY di .env, atau disisipkan proxy.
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
from stage.environment import AKAR, kunci  # noqa: E402

MODEL = {"deepseek": ("deepseek-v4-1-flash-1214", 1625, 3000), "ember": ("muse-ember-1-1", 1500, 5500)}  # rupiah per sejuta token masuk, keluar
D = AKAR / "docs/research/model-trials"
IDE = """Satpam takut pada kucing yang ternyata pemilik gedung|Nenek lebih jago main gim daripada cucunya|Manajer rapat daring lupa mematikan mikrofon|Anak SD bertanya sampai kapten kapal menyerah|Pembeli menawar jeruk sampai penjual bingung sendiri|Siswi membuktikan jam dinding sekolah bohong|Utang kopi dibayar dengan janji ketiga puluh|Satpam menangkap pencuri yang ternyata bosnya|Kapten kapal tersesat karena peta terbalik|Dua tetangga rebutan kursi taman
Anak magang salah kirim pesan ke bos|Nenek menitip pesan lewat cucu dan pesannya berubah|Ujian tanpa soal, hanya ada kertas kosong|Kopi pahit yang ternyata bukan kopi|Lampu kapal mati tepat saat kapten pidato|Penjaga warung punya kembaran|Kunci motor hilang padahal dipegang|Manajer belajar antre|Anak menjual pertanyaan seharga seribu|Hantu kantor yang ternyata petugas kebersihan
Bu Sari cuti dan warung dijaga Raka|Nina menolak contekan dengan cara licik|Surat cinta salah alamat|Bola masuk ke rumah yang penghuninya pemarah|Satpam berlatih wawancara untuk jadi artis|Kapten mewawancarai awak yang takut ruang angkasa|Hadiah ulang tahun yang sudah dibuka|Tamu yang tidak mau pulang|Telepon penting saat tawar-menawar|Dua orang pura-pura saling kenal""".replace("\n", "|").split("|")
RUANG = ["kamar kos sempit mahasiswa", "pos ronda malam", "toko kelontong", "ruang tunggu puskesmas", "dapur nenek", "studio siaran radio", "perpustakaan kecil", "gudang penuh kardus", "halaman belakang dengan gerobak bakso", "ruang kendali kapal selam"]
GERAK = ["kepleset kulit pisang lalu menyeimbangkan badan", "membungkuk hormat dalam lalu tegak lagi", "joget kemenangan kecil dua ketukan", "mengendap-endap sambil menengok kanan kiri", "bersin keras sampai badan tersentak", "menggigil kedinginan sambil memeluk diri", "melempar sesuatu ke samping lalu menepuk tangan bersih", "mengangkat kotak berat dari lantai dengan susah payah", "pura-pura tidak melihat lalu bersiul", "menguap panjang sambil meregangkan badan"]
MODUL = ["hujan deras dengan cipratan di lantai", "balon warna-warni naik pelan", "grafik batang yang tumbuh dari nol", "asap tipis dari gelas kopi", "kunang-kunang berkelip", "jam pasir besar yang mengalir", "roda sepeda berputar dengan jari-jari", "kertas beterbangan tertiup kipas", "kembang api kecil berulang", "kereta mainan berjalan memutar"]
kunci_biaya, kunci_uji = threading.Lock(), threading.Semaphore(2)


class Habis(RuntimeError):
    pass


def tanya(model: str, pesan: list, batas: float, maks: int = 12000, usaha: str = "") -> tuple[str, dict]:
    m, u = panggil(model, pesan, batas, maks, usaha=usaha)
    return m.get("content") or "", u


def panggil(model: str, pesan: list, batas: float, maks: int = 12000, alat: list | None = None, usaha: str = "") -> tuple[dict, dict]:
    nama, masuk, keluar = MODEL[model]
    f = D / "cost.json"
    with kunci_biaya:
        b = json.loads(f.read_text()) if f.is_file() else {"rupiah": 0.0, "panggilan": 0}
        if b["rupiah"] > batas - 60:
            raise Habis(f"biaya Rp{b['rupiah']:.0f} mendekati batas Rp{batas:.0f}")
    isi = {"model": nama, "messages": pesan, "max_tokens": maks, "temperature": 0.7, **({"tools": alat} if alat else {}), **({"reasoning_effort": usaha} if usaha else {})}
    for ke in range(4):
        mulai = time.time()
        try:
            r = urllib.request.Request((kunci("LLM_BASE_URL") or "https://kenari.id/v1").rstrip("/") + "/chat/completions", data=json.dumps(isi).encode(), headers={"Authorization": f"Bearer {kunci('LLM_API_KEY') or 'proxy'}", "Content-Type": "application/json", "User-Agent": "motion-harness"})
            with urllib.request.urlopen(r, timeout=900) as h:
                d = json.load(h)
            if not d.get("choices"):  # kadang HTTP 200 berisi galat penyedia
                raise ConnectionError(str(d.get("error") or d)[:200])
            break
        except (urllib.error.URLError, TimeoutError, ConnectionError, ValueError) as e:
            if ke == 3:
                raise RuntimeError(f"Kenari gagal: {getattr(e, 'code', None) or e or type(e).__name__}") from None
            time.sleep(3 * (ke + 1))
    u = d.get("usage") or {}
    a, c = u.get("prompt_tokens", 0), u.get("completion_tokens", 0)
    rp = (a * masuk + c * keluar) / 1e6
    with kunci_biaya:
        b = json.loads(f.read_text()) if f.is_file() else {"rupiah": 0.0, "panggilan": 0}
        b = {"rupiah": round(b["rupiah"] + rp, 2), "panggilan": b["panggilan"] + 1}
        f.write_text(json.dumps(b))
    return d["choices"][0]["message"], {"masuk": a, "keluar": c, "rupiah": round(rp, 2), "detik": round(time.time() - mulai, 1), "henti": d["choices"][0].get("finish_reason")}


def ambil_json(s: str):
    m = re.findall(r"```(?:json)?\s*\n(.*?)```", s, re.S)
    t = m[-1] if m else s[s.find("{"): s.rfind("}") + 1]
    try:
        return json.loads(t)
    except json.JSONDecodeError as e:
        raise ValueError(f"JSON rusak di baris {e.lineno}: {e.msg}. Di sekitar: {t[max(0, e.pos - 40):e.pos + 20]!r}") from None


def bahan(*jenis) -> str:
    return "\n\n".join(f"## cari({j})\n{json.dumps(tools.cari(j)[j], ensure_ascii=False)}" for j in jenis)


def periksa_arahan(s):
    a = ambil_json(s)
    g = direction.periksa({"id": "uji", **a})
    if g:
        raise direction.GalatArahan(g)
    from stage.story import catatan
    B = [b for q in a["adegan"] for b in q["baris"]]
    return {"hasil": a, "kata": sum(len(b.get("teks", "").split()) for b in B), "baris": len(B), "catatan": catatan(a)}


def periksa_set(s):
    from stage.factory.set import rakit
    a = ambil_json(s)
    b = rakit(a)
    return {"hasil": a, "benda": len(a["benda"]), "titik": len(b[2])}


def periksa_gerak(s):
    a = ambil_json(s)
    g = direction._periksa_rangkaian("gerak", a)
    if g:
        raise ValueError("\n".join(g[:10]))
    return {"hasil": a}


def periksa_modul(s):
    m = re.findall(r"```(?:js|javascript)\s*\n(.*?)```", s, re.S)
    if not m:
        raise ValueError("tulis kode di dalam blok ```js")
    g = modules.periksa_kode(m[-1])
    if g:
        raise ValueError("\n".join(g))
    f = AKAR / "modules" / f"_coba_uji{threading.get_ident()}.js"
    f.parent.mkdir(exist_ok=True)
    f.write_text(m[-1], "utf8")
    try:
        with kunci_uji:
            h = modules.uji(f, {}, "uji@1")
    finally:
        f.unlink()
    if not h["lolos"]:
        raise ValueError("\n".join(h["galat"]))
    return {"hasil": m[-1], "diam": h["diam"], "ms": h["ms"], "gambar": h["gambar"]}


def soal(peran):
    if peran == "direction":
        pandu = "\n\n".join(tools.panduan(t) for t in ("direction", "story", "camera")) + "\n\n" + bahan("tokoh", "set", "aksi", "emosi", "benda", "bunyi", "kamera", "musik")
        return IDE, periksa_arahan, pandu, "Tulis arahan video sekitar 30 detik untuk ide: {}. Jawab hanya satu blok JSON."
    if peran == "set":
        return RUANG, periksa_set, tools.panduan("create").split("## Set")[1].split("## Tokoh")[0] + "\n\n" + bahan("benda_set") + "\n\nContoh lengkap:\n" + (AKAR / "library/layouts/warkop.json").read_text("utf8"), "Rancang set: {}. Isi 10 sampai 20 benda supaya terasa dihuni, minimal 3 titik berdiri, 1 duduk bila masuk akal, 2 taruh. Jawab hanya satu blok JSON."
    if peran == "gesture":
        return GERAK, periksa_gerak, tools.panduan("create").split("## Modul")[0], "Rangkai gerak: {}. Jawab hanya satu blok JSON."
    return MODUL, periksa_modul, tools.panduan("create").split("## Modul")[1].split("## Set")[0], "Tulis modul: {}. Jawab hanya satu blok ```js."


def satu(peran, model, i, ulang, batas, putaran):
    daftar, periksa, pandu, minta = soal(peran)
    pesan = [{"role": "system", "content": "Kamu membuat video dengan harness panggung. Ikuti panduan.\n\n" + pandu}, {"role": "user", "content": minta.format(daftar[i])}]
    catat = {"peran": peran, "model": model, "tugas": daftar[i], "ulang": ulang, "putaran": 0, "sah": False, "galat": [], "pakai": []}
    for p in range(1, putaran + 1):
        catat["putaran"] = p
        try:
            s, u = tanya(model, pesan, batas)
        except (Habis, RuntimeError) as e:
            catat["henti"] = str(e)
            break
        catat["pakai"].append(u)
        try:
            catat.update(periksa(s), sah=True)
            if peran == "direction" and catat["catatan"]:  # satu putaran revisi memakai catatan cerita, seperti yang dilihat agen
                pesan += [{"role": "assistant", "content": s}, {"role": "user", "content": "Arahan sah. Catatan cerita:\n- " + "\n- ".join(catat["catatan"]) + "\n\nRevisi seperlunya tanpa merusak ceritanya, lalu kirim ulang seluruhnya."}]
                try:
                    s, u = tanya(model, pesan, batas)
                    catat["pakai"].append(u)
                    r = periksa(s)
                    catat["revisi"] = {"hasil": r["hasil"], "catatan": r["catatan"]}
                except (Habis, RuntimeError, ValueError) as e:
                    catat["revisi"] = {"galat": str(e)[:600]}
            break
        except ValueError as e:
            catat["galat"].append(str(e)[:1500])
            pesan += [{"role": "assistant", "content": s}, {"role": "user", "content": f"{e}\n\nPerbaiki dan kirim ulang seluruhnya."}]
    return catat


def main():
    a = argparse.ArgumentParser()
    a.add_argument("peran", choices=["direction", "set", "gesture", "module"])
    a.add_argument("--model", default="ember", choices=MODEL)
    a.add_argument("--ulang", type=int, default=1)
    a.add_argument("--batas", type=float, default=10000)
    a.add_argument("--putaran", type=int, default=3)
    a.add_argument("--hanya", default="")
    a = a.parse_args()
    pilih = [int(x) for x in a.hanya.split(",")] if a.hanya else range(len(soal(a.peran)[0]))
    D.mkdir(parents=True, exist_ok=True)
    keluar, n, sah = D / f"{a.peran}-{a.model}.jsonl", 0, []
    with ThreadPoolExecutor(6) as k, keluar.open("a", encoding="utf8") as f:
        for h in (x.result() for x in as_completed([k.submit(satu, a.peran, a.model, i, u, a.batas, a.putaran) for u in range(a.ulang) for i in pilih])):
            g = h.pop("gambar", None)
            if g:
                import base64
                (AKAR / "out/model-trials").mkdir(parents=True, exist_ok=True)
                (AKAR / "out/model-trials" / f"{a.model}-{h['tugas'][:30].replace(' ', '_')}-{h['ulang']}.png").write_bytes(base64.b64decode(g))
            f.write(json.dumps(h, ensure_ascii=False) + "\n")
            f.flush()
            n += 1
            sah.append(h["putaran"] if h["sah"] else 0)
            if not h["sah"]:
                print("GAGAL", h["tugas"], (h["galat"] or [h.get("henti")])[-1][:300].replace("\n", " | "))
    print(json.dumps({"peran": a.peran, "model": a.model, "tugas": n, "sah": sum(x > 0 for x in sah), "putaran_1": sah.count(1), "putaran_2": sah.count(2), "putaran_3": sah.count(3), **json.loads((D / "cost.json").read_text())}))


if __name__ == "__main__":
    main()
