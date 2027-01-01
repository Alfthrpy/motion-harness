"""Agen bawaan aplikasi: memakai alat yang sama dengan MCP dan berhenti di titik tinjau pemilik. Catatan kerjanya di video/<id>/agen.jsonl."""
import asyncio
import json
import time

from . import llm, tinjauan
from .video import folder

SISTEM = """Kamu membuat video motion dengan alat panggung. Selalu mulai dengan mulai(id), lalu ikuti langkah_berikutnya di setiap jawaban alat.
Sebelum menulis arahan pertama, baca panduan arahan, cerita, dan kamera, dan lihat bahan lewat cari. Kamu tidak bisa melihat gambar; andalkan periksa.
Pemilik meninjau pekerjaanmu. Setelah serahkan() berhasil, jawab satu kalimat tanpa memanggil alat. Bila ada catatan pemilik, ubah hanya baris yang dicatat kecuali catatannya untuk seluruh video, lalu jawab tiap nomor dengan jujur."""
SEBUT = {"mulai": "Melihat keadaan video", "panduan": "Membaca panduan", "cari": "Memilih tokoh, tempat, dan gerak", "tulis_arahan": "Menulis adegan", "periksa": "Memeriksa video", "render": "Merender draf", "buat": "Membuat bahan baru", "serahkan": "Menyiapkan untuk ditinjau", "jawab_catatan": "Menjawab catatanmu"}


def kerjakan(id_: str, langkah: int = 40) -> dict:
    from .server import ALAT, server
    d = folder(id_)
    C = json.loads((d / "catatan.json").read_text("utf8"))
    batas, n, hasil, rupiah = C.get("batas_rupiah", 3000), 0, "langkah habis", 0.0
    daftar = [{"type": "function", "function": {"name": t.name, "description": t.description, "parameters": getattr(t, "input_schema", None) or t.inputSchema}} for t in asyncio.run(server.list_tools()) if t.name in ALAT]
    pesan = [{"role": "system", "content": SISTEM}, {"role": "user", "content": f"id: {id_}\nKebutuhan: {C.get('kebutuhan') or 'lanjutkan'}"}]
    lalu = pengeluaran(id_)
    with (d / "agen.jsonl").open("a", encoding="utf8") as f:
        def tulis(**k):
            f.write(json.dumps({"pada": round(time.time(), 1), **k}, ensure_ascii=False) + "\n")
            f.flush()
        tulis(jenis="mulai", sebut="Agen mulai bekerja", model=llm.model())
        try:
            for n in range(1, langkah + 1):
                if lalu + rupiah >= batas:
                    hasil = f"batas biaya Rp{batas} tercapai"
                    break
                tulis(jenis="pikir", sebut="Agen berpikir")
                m, u = llm.panggil(pesan, daftar)
                rupiah += u["rupiah"] or 0
                P = m.get("tool_calls") or []
                pesan.append({"role": "assistant", "content": m.get("content") or "", **({"tool_calls": P} if P else {})})
                tulis(jenis="biaya", **u)
                if not P:
                    if tinjauan.menunggu(tinjauan.baca(id_)) or ((d / "final.mp4").is_file() and not tinjauan.terbuka(tinjauan.baca(id_))):
                        hasil = "diserahkan"
                        break
                    pesan.append({"role": "user", "content": "Jawaban terpotong. Pikirkan lebih singkat dan langsung panggil alat." if u["henti"] == "length" else "Belum ada yang diserahkan. Panggil mulai(id) dan ikuti langkah_berikutnya."})
                for c in P:
                    nama = c["function"]["name"]
                    tulis(jenis="alat", alat=nama, sebut=SEBUT.get(nama, "Bekerja") if nama != "suara" else "Merekam suara")
                    try:
                        isi = json.loads(c["function"]["arguments"] or "{}")
                        if nama not in ALAT:
                            raise ValueError(f'alat "{nama}" tidak ada. Pilih: {", ".join(ALAT)}')
                        if nama not in ("panduan", "cari", "buat") and isi.setdefault("id", id_) != id_:
                            raise ValueError(f'kamu hanya boleh mengerjakan id "{id_}"')
                        if nama == "suara" and "tokoh" in isi:
                            isi["tokoh_"] = isi.pop("tokoh")
                        if nama == "render":
                            isi["tunggu"] = 7200  # menunggu di sini gratis; bertanya berulang lewat LLM tidak
                        h = ALAT[nama](**isi)
                    except (ValueError, TypeError, RuntimeError, FileNotFoundError, KeyError, AttributeError, IndexError) as e:
                        h = {"galat": str(e)[:3000]}
                    if isinstance(h, dict) and h.get("galat"):
                        tulis(jenis="galat", alat=nama, isi=h["galat"][:600])
                    pesan.append({"role": "tool", "tool_call_id": c["id"], "content": h if isinstance(h, str) else json.dumps(h, ensure_ascii=False)})
        except RuntimeError as e:
            hasil = str(e)
        h = {"id": id_, "langkah": n, "rupiah": round(rupiah, 2), "hasil": hasil}
        tulis(jenis="selesai", sebut="Agen berhenti" if hasil != "diserahkan" else "Diserahkan kepadamu", **{k: v for k, v in h.items() if k != "id"})
    return h


def pengeluaran(id_: str) -> float:
    f = folder(id_) / "agen.jsonl"
    return sum(json.loads(x).get("rupiah") or 0 for x in f.read_text("utf8").splitlines() if '"biaya"' in x) if f.is_file() else 0.0
