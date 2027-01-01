import importlib.util

from stage.environment import ROOT

s = importlib.util.spec_from_file_location("script", ROOT / "tools/script.py")
N = importlib.util.module_from_spec(s)
s.loader.exec_module(N)


def test_telegram_sentences_score_worse():
    broken = N.spoken_stats("RAKA: Password ganti. Belum lunas. Aku panik.\nAYU: File jam sembilan.")
    whole = N.spoken_stats("RAKA: Password-nya saya ganti soalnya utang kopi kamu belum dibayar.\nAYU: Lho, saya kan harus kirim file sebelum jam sembilan.")
    assert broken["bagian_pendek"] == 1 and whole["bagian_pendek"] == 0 and whole["rata_kata"] > 8
    assert N.score({"lisan": broken}) > N.score({"lisan": whole}) == 0


def test_story_that_is_not_understood_scores_worse():
    assert N.score({"cocok": {"skor": 4}}) > N.score({"cocok": {"skor": 9}})


def test_short_story_does_not_get_long_story_shape():
    from tools.script import writer_guide
    p, q = writer_guide(60), writer_guide(110)
    assert "114 sampai 144 kata" in p and "Kalimat yang enak diucapkan" in p and "3 sampai 5 adegan" not in p
    assert "3 sampai 5 adegan" in q


def test_premise_with_one_broken_leg_drops():
    from tools.premise import rank
    P = [{"judul": "timpang"}, {"judul": "rata"}, {"judul": "tanpa nilai"}]
    N = [{"no": 0, "kejutan": 10, "logis": 1, "jelas": 9, "pukulan": 8}, {"no": 1, "kejutan": 6, "logis": 6, "jelas": 6, "pukulan": 6}, {"no": 9}]
    assert [p["judul"] for p in rank(P, N)] == ["rata", "timpang", "tanpa nilai"]
