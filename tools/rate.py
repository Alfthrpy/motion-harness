"""Halaman penilaian pemilik: satu file HTML berisi video, tanpa memberi tahu asalnya.

  python alat/nilai.py satu video/*/draf.mp4              layak tayang atau tidak, beserta alasannya
  python alat/nilai.py pasang a1.mp4:b1.mp4 a2.mp4:b2.mp4 uji buta dua pilihan; posisi diacak, kunci disimpan terpisah
  python alat/nilai.py hitung <penilaian.json> <kunci.json> buka kunci uji buta setelah semua dinilai
"""
import json
import random
import secrets
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from panggung.lingkungan import AKAR  # noqa: E402

HAL = """<!doctype html><html lang="id"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Penilaian</title>
<style>body{font:17px/1.5 system-ui;margin:0;background:#f6efe0;color:#2b1f22}main{max-width:900px;margin:auto;padding:24px}section{border-top:2px solid #2b1f22;padding:20px 0}.v{display:flex;gap:16px;flex-wrap:wrap}figure{margin:0;flex:1 1 260px}video{width:100%;max-height:70vh;background:#000}label{display:inline-block;margin:10px 18px 0 0}textarea{width:100%;box-sizing:border-box;font:inherit;margin-top:10px}button{font:inherit;font-weight:700;padding:12px 20px;background:#1f7a6b;color:#fff;border:0;border-radius:8px}:focus-visible{outline:3px solid #e4572e}</style>
<main><h1>Penilaian</h1><p>__PETUNJUK__ Jawaban tersimpan di peramban ini. Setelah selesai, unduh hasilnya.</p><div id="isi"></div><button id="unduh">Unduh penilaian.json</button><p id="sisa" role="status"></p></main>
<script>const D=__DATA__,K='nilai-'+D.id,J=JSON.parse(localStorage.getItem(K)||'{}'),isi=document.getElementById('isi');
const simpan=()=>{localStorage.setItem(K,JSON.stringify(J));const n=D.soal.filter(s=>J[s.id]?.pilih).length;document.getElementById('sisa').textContent=n+' dari '+D.soal.length+' sudah dinilai'};
D.soal.forEach((s,i)=>{const e=document.createElement('section');e.innerHTML='<h2>'+(i+1)+'</h2><div class="v">'+s.video.map((v,j)=>'<figure><video controls playsinline preload="metadata" src="'+v+'"></video>'+(s.video.length>1?'<figcaption>'+'AB'[j]+'</figcaption>':'')+'</figure>').join('')+'</div>'+D.pilihan.map(([n,t])=>'<label><input type="radio" name="'+s.id+'" value="'+n+'"> '+t+'</label>').join('')+'<textarea rows="2" placeholder="Alasan singkat" aria-label="Alasan nomor '+(i+1)+'"></textarea>';
e.querySelectorAll('input').forEach(r=>{r.checked=J[s.id]?.pilih===r.value;r.onchange=()=>{(J[s.id]??={}).pilih=r.value;simpan()}});const a=e.querySelector('textarea');a.value=J[s.id]?.alasan||'';a.oninput=()=>{(J[s.id]??={}).alasan=a.value;simpan()};isi.append(e)});simpan();
document.getElementById('unduh').onclick=()=>{const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([JSON.stringify({id:D.id,jawaban:J},null,1)]));a.download='penilaian.json';a.click()}</script></html>"""


def buat(jenis, isi):
    id_ = secrets.token_hex(4)
    d = AKAR / "out" / f"nilai-{id_}"
    d.mkdir(parents=True)
    soal, kunci, r = [], {}, random.Random(secrets.randbits(64))
    kiri = [i % 2 == 0 for i in range(len(isi))]  # posisi seimbang, lalu diacak (K-003)
    r.shuffle(kiri)
    for i, x in enumerate(isi):
        v = x.rsplit(":", 1) if jenis == "pasang" else [x]
        if any(not Path(q).is_file() for q in v) or (jenis == "pasang" and len(v) != 2):
            raise SystemExit(f"GALAT: {x} tidak bisa dibaca. Untuk pasang tulis a.mp4:b.mp4")
        urut = v if kiri[i] else v[::-1]
        nama = []
        for q in urut:
            f = secrets.token_hex(5) + ".mp4"
            shutil.copy(q, d / f)
            nama.append(f)
        soal.append({"id": f"s{i}", "video": nama})
        kunci[f"s{i}"] = {"A": urut[0], **({"B": urut[1]} if len(urut) > 1 else {}), "pertama": v[0]}
    pilihan = [["A", "A lebih baik"], ["B", "B lebih baik"], ["seri", "Setara"]] if jenis == "pasang" else [["ya", "Layak tayang"], ["tidak", "Belum layak"]]
    data = {"id": id_, "soal": soal, "pilihan": pilihan}
    (d / "index.html").write_text(HAL.replace("__DATA__", json.dumps(data)).replace("__PETUNJUK__", "Tonton dengan suara, lalu pilih yang lebih baik." if jenis == "pasang" else "Tonton dengan suara, lalu jawab: layak tayang atau belum?"), "utf8")
    k = AKAR / "out" / f"kunci-{id_}.json"
    k.write_text(json.dumps(kunci, indent=1), "utf8")
    return {"buka": str(d / "index.html"), "kunci": str(k), "catatan": "Jangan buka kunci sebelum semua dinilai"}


def hitung(nilai, kunci):
    J, K = json.loads(Path(nilai).read_text("utf8"))["jawaban"], json.loads(Path(kunci).read_text("utf8"))
    if [s for s in K if not J.get(s, {}).get("pilih")]:
        raise SystemExit("GALAT: masih ada yang belum dinilai. Kunci tidak dibuka.")
    if "B" not in next(iter(K.values())):
        return {"layak": sum(J[s]["pilih"] == "ya" for s in K), "dari": len(K), "rinci": [{"video": K[s]["A"], **J[s]} for s in K]}
    menang = [None if J[s]["pilih"] == "seri" else K[s][J[s]["pilih"]] == K[s]["pertama"] for s in K]
    return {"pertama_menang": menang.count(True), "kedua_menang": menang.count(False), "seri": menang.count(None), "rinci": [{"pilih": J[s]["pilih"] if J[s]["pilih"] == "seri" else K[s][J[s]["pilih"]], "alasan": J[s].get("alasan", "")} for s in K]}


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) < 2 or a[0] not in ("satu", "pasang", "hitung") or (a[0] == "hitung" and len(a) != 3):
        raise SystemExit(__doc__)
    print(json.dumps(hitung(*a[1:]) if a[0] == "hitung" else buat(a[0], a[1:]), ensure_ascii=False))
