"""Halaman penilaian pemilik: satu file HTML berisi video, tanpa memberi tahu asalnya.

  python tools/rate.py single video/*/draf.mp4              layak tayang atau tidak, beserta alasannya
  python tools/rate.py pair a1.mp4:b1.mp4 a2.mp4:b2.mp4 uji buta dua pilihan; posisi diacak, kunci disimpan terpisah
  python tools/rate.py count <penilaian.json> <kunci.json> buka kunci uji buta setelah semua dinilai
"""
import json
import random
import secrets
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from stage.environment import ROOT  # noqa: E402

PAGES = """<!doctype html><html lang="id"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Penilaian</title>
<style>body{font:17px/1.5 system-ui;margin:0;background:#f6efe0;color:#2b1f22}main{max-width:900px;margin:auto;padding:24px}section{border-top:2px solid #2b1f22;padding:20px 0}.v{display:flex;gap:16px;flex-wrap:wrap}figure{margin:0;flex:1 1 260px}video{width:100%;max-height:70vh;background:#000}label{display:inline-block;margin:10px 18px 0 0}textarea{width:100%;box-sizing:border-box;font:inherit;margin-top:10px}button{font:inherit;font-weight:700;padding:12px 20px;background:#1f7a6b;color:#fff;border:0;border-radius:8px}:focus-visible{outline:3px solid #e4572e}</style>
<main><h1>Penilaian</h1><p>__PETUNJUK__ Jawaban tersimpan di peramban ini. Setelah selesai, unduh hasilnya.</p><div id="isi"></div><button id="unduh">Unduh penilaian.json</button><p id="sisa" role="status"></p></main>
<script>const D=__DATA__,K='nilai-'+D.id,J=JSON.parse(localStorage.getItem(K)||'{}'),isi=document.getElementById('isi');
const simpan=()=>{localStorage.setItem(K,JSON.stringify(J));const n=D.soal.filter(s=>J[s.id]?.pilih).length;document.getElementById('sisa').textContent=n+' dari '+D.soal.length+' sudah dinilai'};
D.soal.forEach((s,i)=>{const e=document.createElement('section');e.innerHTML='<h2>'+(i+1)+'</h2><div class="v">'+s.video.map((v,j)=>'<figure><video controls playsinline preload="metadata" src="'+v+'"></video>'+(s.video.length>1?'<figcaption>'+'AB'[j]+'</figcaption>':'')+'</figure>').join('')+'</div>'+D.pilihan.map(([n,t])=>'<label><input type="radio" name="'+s.id+'" value="'+n+'"> '+t+'</label>').join('')+'<textarea rows="2" placeholder="Alasan singkat" aria-label="Alasan nomor '+(i+1)+'"></textarea>';
e.querySelectorAll('input').forEach(r=>{r.checked=J[s.id]?.pilih===r.value;r.onchange=()=>{(J[s.id]??={}).pilih=r.value;simpan()}});const a=e.querySelector('textarea');a.value=J[s.id]?.alasan||'';a.oninput=()=>{(J[s.id]??={}).alasan=a.value;simpan()};isi.append(e)});simpan();
document.getElementById('unduh').onclick=()=>{const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([JSON.stringify({id:D.id,jawaban:J},null,1)]));a.download='penilaian.json';a.click()}</script></html>"""


def create(kind, content):
    id_ = secrets.token_hex(4)
    d = ROOT / "out" / f"rating-{id_}"
    d.mkdir(parents=True)
    questions, key, r = [], {}, random.Random(secrets.randbits(64))
    left = [i % 2 == 0 for i in range(len(content))]  # balanced positions, then shuffled (K-003)
    r.shuffle(left)
    for i, x in enumerate(content):
        v = x.rsplit(":", 1) if kind == "pair" else [x]
        if any(not Path(q).is_file() for q in v) or (kind == "pair" and len(v) != 2):
            raise SystemExit(f"GALAT: {x} tidak bisa dibaca. Untuk pair tulis a.mp4:b.mp4")
        ordered = v if left[i] else v[::-1]
        name = []
        for q in ordered:
            f = secrets.token_hex(5) + ".mp4"
            shutil.copy(q, d / f)
            name.append(f)
        questions.append({"id": f"s{i}", "video": name})
        key[f"s{i}"] = {"A": ordered[0], **({"B": ordered[1]} if len(ordered) > 1 else {}), "pertama": v[0]}
    choices = [["A", "A lebih baik"], ["B", "B lebih baik"], ["seri", "Setara"]] if kind == "pair" else [["ya", "Layak tayang"], ["tidak", "Belum layak"]]
    data = {"id": id_, "soal": questions, "pilihan": choices}
    (d / "index.html").write_text(PAGES.replace("__DATA__", json.dumps(data)).replace("__PETUNJUK__", "Tonton dengan suara, lalu pilih yang lebih baik." if kind == "pair" else "Tonton dengan suara, lalu jawab: layak tayang atau belum?"), "utf8")
    k = ROOT / "out" / f"key-{id_}.json"
    k.write_text(json.dumps(key, indent=1), "utf8")
    return {"buka": str(d / "index.html"), "kunci": str(k), "catatan": "Jangan buka kunci sebelum semua dinilai"}


def count(score, key):
    J, K = json.loads(Path(score).read_text("utf8"))["jawaban"], json.loads(Path(key).read_text("utf8"))
    if [s for s in K if not J.get(s, {}).get("pilih")]:
        raise SystemExit("GALAT: masih ada yang belum dinilai. Kunci tidak dibuka.")
    if "B" not in next(iter(K.values())):
        return {"layak": sum(J[s]["pilih"] == "ya" for s in K), "dari": len(K), "rinci": [{"video": K[s]["A"], **J[s]} for s in K]}
    win = [None if J[s]["pilih"] == "seri" else K[s][J[s]["pilih"]] == K[s]["pertama"] for s in K]
    return {"pertama_menang": win.count(True), "kedua_menang": win.count(False), "seri": win.count(None), "rinci": [{"pilih": J[s]["pilih"] if J[s]["pilih"] == "seri" else K[s][J[s]["pilih"]], "alasan": J[s].get("alasan", "")} for s in K]}


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) < 2 or a[0] not in ("single", "pair", "count") or (a[0] == "count" and len(a) != 3):
        raise SystemExit(__doc__)
    print(json.dumps(count(*a[1:]) if a[0] == "count" else create(a[0], a[1:]), ensure_ascii=False))
