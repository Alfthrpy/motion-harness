"""Frame acuan (SPEC-012): menjaga video yang sudah disetujui dari perubahan fondasi.

  python tools/reference.py simpan <id>     simpan rencana dan frame acuan (setelah pemilik setuju)
  python tools/reference.py banding [<id>]  render ulang frame yang sama; yang berubah ditampilkan berdampingan
Disimpan di video/<id>/acuan/ dan tidak di-commit.
"""
import json
import shutil
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from stage import video  # noqa: E402
from stage.environment import AKAR  # noqa: E402


def waktu(R):
    return [round(R["durasi"] * (i + 0.5) / 8, 2) for i in range(8)]


def simpan(id_):
    d = video.folder(id_) / "acuan"
    R = video.muat(id_, "rencana.json")
    shutil.rmtree(d, ignore_errors=True)
    d.mkdir(parents=True)
    shutil.copy(video.folder(id_) / "rencana.json", d)
    h = video.node(d, "--lihat", ",".join(map(str, waktu(R))))
    return {"id": id_, "acuan": len(h["frame"])}


def banding(id_, batas=1.0):
    d = video.folder(id_) / "acuan"
    if not (d / "rencana.json").is_file():
        raise ValueError(f"{id_} belum punya acuan. Jalankan: python tools/reference.py simpan {id_}")
    k = d / "baru"
    shutil.rmtree(k, ignore_errors=True)
    k.mkdir()
    shutil.copy(d / "rencana.json", k)
    R = json.loads((d / "rencana.json").read_text("utf8"))
    beda, pasang = {}, []
    for f in video.node(k, "--lihat", ",".join(map(str, waktu(R))))["frame"]:
        a, b = (np.asarray(Image.open(x).convert("RGB")).astype(int) for x in (d / "lihat" / Path(f).name, f))
        q = float((np.abs(a - b).max(-1) > 12).mean() * 100) if a.shape == b.shape else 100.0  # persen piksel yang terlihat berubah
        if q > batas:
            beda[Path(f).stem] = round(q, 1)
            pasang.append(np.concatenate([a, b], 1) if a.shape == b.shape else b)
    h = {"id": id_, "berubah_persen_piksel": beda}
    if pasang:
        im = Image.fromarray(np.concatenate(pasang[:4], 1).astype(np.uint8))
        im.thumbnail((3200, 1400))
        im.save(d / "banding.jpg")
        h["lihat"] = str(d / "banding.jpg") + " (kiri lama, kanan baru)"
    return h


if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in ("simpan", "banding"):
        raise SystemExit(__doc__)
    semua = sys.argv[2:] or [f.parent.parent.name for f in (AKAR / "video").glob("*/acuan/rencana.json")]
    H = [(simpan if sys.argv[1] == "simpan" else banding)(i) for i in semua]
    print(json.dumps(H, ensure_ascii=False))
    raise SystemExit(any(h.get("berubah_persen_piksel") for h in H))
