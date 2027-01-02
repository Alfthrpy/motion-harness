import json

import pytest

from stage import tools, video
from stage.direction import check
from tools import migrate_json as M

OLD = {"judul": "Kopi", "set": "warkop@1", "suasana": "sore", "musik": "lucu", "tokoh": ["raka@1", "bu_sari@1"], "adegan": [{"niat": "Raka mau ngutang",
    "posisi": {"raka": "depan_etalase", "bu_sari": "kasir"}, "emosi": {"raka": "senang"},
    "baris": [{"tokoh": "raka", "teks": "Bu Sari, kopi satu.", "emosi": "senang", "kamera": "sedang_raka", "aksi": [{"lakukan": "lambai", "pada_kata": "Bu"}]},
              {"tokoh": "bu_sari", "teks": "Kopi, atau utang?", "kamera": "dekat_bu_sari", "aksi": [{"siapa": "raka", "lakukan": "emosi", "jadi": "gugup", "sesudah_kata": "utang"}]}]}]}


def test_old_direction_becomes_valid():
    new = M.convert(OLD)
    assert M.is_old(OLD) and not M.is_old(new) and M.convert(new) == new
    assert check(new) == []
    b = new["scenes"][0]["lines"][1]
    assert (b["character"], b["camera"], b["actions"][0]["become"], b["text"]) == ("bu_sari", "close_bu_sari", "nervous", "Kopi, atau utang?")


def test_old_files_say_how_to_convert(tmp_path, monkeypatch):
    monkeypatch.setattr(video, "VIDEO", tmp_path)
    d = video.folder("lama")
    d.mkdir(parents=True)
    (d / "arahan.json").write_text(json.dumps(OLD), "utf8")
    with pytest.raises(ValueError, match="migrate_json"):
        video.load("lama")
    with pytest.raises(ValueError, match="bahasa Inggris"):
        tools.write_direction("lama", OLD)
