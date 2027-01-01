import importlib.util

from stage.environment import AKAR

s = importlib.util.spec_from_file_location("script", AKAR / "tools/script.py")
N = importlib.util.module_from_spec(s)
s.loader.exec_module(N)


def test_kalimat_telegram_dinilai_lebih_buruk():
    patah = N.lisan("RAKA: Password ganti. Belum lunas. Aku panik.\nAYU: File jam sembilan.")
    utuh = N.lisan("RAKA: Password-nya saya ganti soalnya utang kopi kamu belum dibayar.\nAYU: Lho, saya kan harus kirim file sebelum jam sembilan.")
    assert patah["bagian_pendek"] == 1 and utuh["bagian_pendek"] == 0 and utuh["rata_kata"] > 8
    assert N.nilai({"lisan": patah}) > N.nilai({"lisan": utuh}) == 0


def test_cerita_yang_tidak_tertangkap_dinilai_lebih_buruk():
    assert N.nilai({"cocok": {"skor": 4}}) > N.nilai({"cocok": {"skor": 9}})


def test_cerita_pendek_tidak_mendapat_bentuk_cerita_panjang():
    from tools.script import panduan_penulis
    p, q = panduan_penulis(60), panduan_penulis(110)
    assert "114 sampai 144 kata" in p and "Kalimat yang enak diucapkan" in p and "3 sampai 5 adegan" not in p
    assert "3 sampai 5 adegan" in q


def test_premis_dengan_satu_kaki_patah_turun():
    from tools.premise import urutkan
    P = [{"judul": "timpang"}, {"judul": "rata"}, {"judul": "tanpa nilai"}]
    N = [{"no": 0, "kejutan": 10, "logis": 1, "jelas": 9, "pukulan": 8}, {"no": 1, "kejutan": 6, "logis": 6, "jelas": 6, "pukulan": 6}, {"no": 9}]
    assert [p["judul"] for p in urutkan(P, N)] == ["rata", "timpang", "tanpa nilai"]
