"""Agen model murah yang memegang alat panggung, dari satu kalimat sampai MP4.

  python tools/agent.py <id> "<kebutuhan>" [--model deepseek|ember] [--langkah 40] [--lupa 8] [--batas 10000]
--lupa N menghapus seluruh percakapan setelah langkah ke-N, untuk membuktikan pekerjaan bisa dilanjutkan dari file (SPEC-010).
"""
import argparse
import asyncio
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools.model_trial import D, panggil  # noqa: E402
from stage import tools  # noqa: E402
from stage.environment import AKAR  # noqa: E402
from stage.server import server  # noqa: E402

SISTEM = """Kamu membuat video motion dengan alat panggung sampai MP4 draf selesai dan bersih, tanpa bertanya. Selalu mulai dengan mulai(id). Ikuti langkah_berikutnya di setiap jawaban alat.
Sebelum menulis arahan, baca panduan arahan, cerita, dan kamera, dan lihat bahan lewat cari. Kamu tidak bisa melihat gambar; andalkan periksa. Setelah render draf selesai dan periksa tidak punya temuan, jawab singkat tanpa memanggil alat."""


def main():
    a = argparse.ArgumentParser()
    a.add_argument("id"), a.add_argument("kebutuhan")
    a.add_argument("--model", default="ember"), a.add_argument("--naskah", default="", help="file naskah pemilik; harus dipakai kata demi kata"), a.add_argument("--langkah", type=int, default=40), a.add_argument("--lupa", type=int, default=0), a.add_argument("--batas", type=float, default=10000)
    a = a.parse_args()
    alat_ = [{"type": "function", "function": {"name": t.name, "description": t.description, "parameters": getattr(t, "input_schema", None) or t.inputSchema}} for t in asyncio.run(server.list_tools())]
    awal = [{"role": "system", "content": SISTEM}, {"role": "user", "content": f"id: {a.id}\nKebutuhan: {a.kebutuhan}"}]
    if a.naskah:
        tools.mulai(a.id, a.kebutuhan, Path(a.naskah).read_text("utf8"))
        awal[1]["content"] += "\nNaskah pemilik sudah tersimpan; mulai(id) menampilkannya."
    pesan, biaya, mulai, n = list(awal), 0.0, time.time(), 0
    catat = (D / f"agent-{a.id}.jsonl").open("w", encoding="utf8")
    def tulis(**k):
        catat.write(json.dumps(k, ensure_ascii=False) + "\n")
        catat.flush()
    for n in range(1, a.langkah + 1):
        m, u = panggil(a.model, pesan, a.batas, 30000, alat_, "medium")
        biaya += u["rupiah"]
        panggilan = m.get("tool_calls") or []
        pesan.append({"role": "assistant", "content": m.get("content") or "", **({"tool_calls": panggilan} if panggilan else {})})
        tulis(langkah=n, teks=m.get("content"), alat=[(c["function"]["name"], c["function"]["arguments"]) for c in panggilan], **u)
        if not panggilan:
            if (AKAR / "video" / a.id / "draf.mp4").is_file():
                break
            pesan.append({"role": "user", "content": "Jawaban terpotong. Pikirkan lebih singkat dan langsung panggil alat." if u["henti"] == "length" else "draf.mp4 belum ada. Lanjutkan dengan mulai(id) untuk melihat langkah berikutnya."})
        for c in panggilan:
            nama = c["function"]["name"]
            try:
                isi = json.loads(c["function"]["arguments"] or "{}")
                fungsi = getattr(tools, nama) if nama in {t["function"]["name"] for t in alat_} else None
                if fungsi is None:
                    raise ValueError(f'alat "{nama}" tidak ada. Pilih: {", ".join(t["function"]["name"] for t in alat_)}')
                if nama == "suara" and "tokoh" in isi:
                    isi["tokoh_"] = isi.pop("tokoh")
                if nama == "render":
                    isi["tunggu"] = 7200  # menunggu di sini gratis; bertanya berulang lewat LLM tidak
                h = fungsi(**isi)
            except (ValueError, TypeError, RuntimeError, FileNotFoundError, KeyError, AttributeError, IndexError) as e:
                h = {"galat": str(e)}
            s = h if isinstance(h, str) else json.dumps(h, ensure_ascii=False)
            print(n, nama, c["function"]["arguments"][:80].replace("\n", " "), "->", s[:160].replace("\n", " "), flush=True)
            tulis(langkah=n, hasil=nama, isi=s[:3000])
            pesan.append({"role": "tool", "tool_call_id": c["id"], "content": s})
        if n == a.lupa:
            pesan = list(awal)
            print("--- ingatan dihapus ---", flush=True)
    terpaksa = False
    if not (AKAR / "video" / a.id / "draf.mp4").is_file() and (AKAR / "video" / a.id / "rencana.json").is_file():
        print("--- langkah habis; arahan terakhir dirender apa adanya ---", flush=True)
        tools.render(a.id, tunggu=7200)
        terpaksa = True
    h = {"id": a.id, "terpaksa": terpaksa, "model": a.model, "langkah": n, "rupiah": round(biaya, 2), "menit": round((time.time() - mulai) / 60, 1), "selesai": (terpaksa or not panggilan) and (AKAR / "video" / a.id / "draf.mp4").is_file()}
    tulis(**h)
    print(json.dumps(h))


if __name__ == "__main__":
    main()
