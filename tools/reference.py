"""Frame acuan (SPEC-012): menjaga video yang sudah disetujui dari perubahan fondasi.

  python tools/reference.py save <id>     simpan rencana dan frame acuan (setelah pemilik setuju)
  python tools/reference.py compare [<id>]  render ulang frame yang sama; yang berubah ditampilkan berdampingan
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
from stage.environment import ROOT  # noqa: E402


def times(R):
    return [round(R["durasi"] * (i + 0.5) / 8, 2) for i in range(8)]


def save(id_):
    d = video.folder(id_) / "acuan"
    R = video.load(id_, "rencana.json")
    shutil.rmtree(d, ignore_errors=True)
    d.mkdir(parents=True)
    shutil.copy(video.folder(id_) / "rencana.json", d)
    h = video.node(d, "--stills", ",".join(map(str, times(R))))
    return {"id": id_, "acuan": len(h["frame"])}


def compare(id_, limit=1.0):
    d = video.folder(id_) / "acuan"
    if not (d / "rencana.json").is_file():
        raise ValueError(f"{id_} belum punya acuan. Jalankan: python tools/reference.py save {id_}")
    k = d / "baru"
    shutil.rmtree(k, ignore_errors=True)
    k.mkdir()
    shutil.copy(d / "rencana.json", k)
    R = json.loads((d / "rencana.json").read_text("utf8"))
    diff, pair = {}, []
    for f in video.node(k, "--stills", ",".join(map(str, times(R))))["frame"]:
        a, b = (np.asarray(Image.open(x).convert("RGB")).astype(int) for x in (d / "lihat" / Path(f).name, f))
        q = float((np.abs(a - b).max(-1) > 12).mean() * 100) if a.shape == b.shape else 100.0  # percent of pixels visibly changed
        if q > limit:
            diff[Path(f).stem] = round(q, 1)
            pair.append(np.concatenate([a, b], 1) if a.shape == b.shape else b)
    h = {"id": id_, "berubah_persen_piksel": diff}
    if pair:
        im = Image.fromarray(np.concatenate(pair[:4], 1).astype(np.uint8))
        im.thumbnail((3200, 1400))
        im.save(d / "banding.jpg")
        h["lihat"] = str(d / "banding.jpg") + " (kiri lama, kanan baru)"
    return h


if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in ("save", "compare"):
        raise SystemExit(__doc__)
    everything = sys.argv[2:] or [f.parent.parent.name for f in (ROOT / "video").glob("*/acuan/rencana.json")]
    H = [(save if sys.argv[1] == "save" else compare)(i) for i in everything]
    print(json.dumps(H, ensure_ascii=False))
    raise SystemExit(any(h.get("berubah_persen_piksel") for h in H))
