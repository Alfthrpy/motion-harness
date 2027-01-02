import importlib.util

from stage.environment import ROOT

s = importlib.util.spec_from_file_location("script", ROOT / "tools/script.py")
N = importlib.util.module_from_spec(s)
s.loader.exec_module(N)


def test_telegram_sentences_score_worse():
    broken = N.spoken_stats("RAKA: Password ganti. Belum lunas. Aku panik.\nAYU: File jam sembilan.")
    whole = N.spoken_stats("RAKA: Password-nya saya ganti soalnya utang kopi kamu belum dibayar.\nAYU: Lho, saya kan harus kirim file sebelum jam sembilan.")
    assert broken["short_share"] == 1 and whole["short_share"] == 0 and whole["mean_words"] > 8
    assert N.score({"spoken": broken}) > N.score({"spoken": whole}) == 0


def test_story_that_is_not_understood_scores_worse():
    assert N.score({"match": {"score": 4}}) > N.score({"match": {"score": 9}})


def test_short_story_does_not_get_long_story_shape():
    from tools.script import writer_guide
    p, q = writer_guide(60), writer_guide(110)
    assert "114 sampai 144 kata" in p and "Kalimat yang enak diucapkan" in p and "3 sampai 5 adegan" not in p
    assert "3 sampai 5 adegan" in q


def test_premise_with_one_broken_leg_drops():
    from tools.premise import rank
    P = [{"title": "timpang"}, {"title": "align"}, {"title": "tanpa nilai"}]
    N = [{"no": 0, "surprise": 10, "logical": 1, "clear": 9, "punch": 8}, {"no": 1, "surprise": 6, "logical": 6, "clear": 6, "punch": 6}, {"no": 9}]
    assert [p["title"] for p in rank(P, N)] == ["align", "timpang", "tanpa nilai"]


def test_writing_guide_replaces_the_old_plan_and_can_be_left_out():
    from tools.script import writer_guide
    assert "tidak terasa buatan mesin" in writer_guide(60) and "## Rencanakan dulu" not in writer_guide(60)
    assert "tidak terasa buatan mesin" not in writer_guide(60, False) and "## Rencanakan dulu" in writer_guide(60, False)


def test_reader_must_quote_the_script():
    from tools.writing_trial import tally
    script = "RAKA: Yang penting kita jujur, Bu."
    real, made_up = ({"script": script, "tag": {"lesson": {"quote": q}, "ending": {"kind": "event"}, "right": "one", "clear": 8}} for q in ("yang penting kita jujur", "kejujuran itu mahal"))
    assert tally([real])["lesson_spoken"] == 1 and tally([made_up])["lesson_spoken"] == 0
