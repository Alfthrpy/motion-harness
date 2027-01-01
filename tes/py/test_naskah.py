import importlib.util

from panggung.lingkungan import AKAR

s = importlib.util.spec_from_file_location("naskah", AKAR / "alat/naskah.py")
N = importlib.util.module_from_spec(s)
s.loader.exec_module(N)


def test_kalimat_telegram_dinilai_lebih_buruk():
    patah = N.lisan("RAKA: Password ganti. Belum lunas. Aku panik.\nAYU: File jam sembilan.")
    utuh = N.lisan("RAKA: Password-nya saya ganti soalnya utang kopi kamu belum dibayar.\nAYU: Lho, saya kan harus kirim file sebelum jam sembilan.")
    assert patah["bagian_pendek"] == 1 and utuh["bagian_pendek"] == 0 and utuh["rata_kata"] > 8
    assert N.nilai({"lisan": patah}) > N.nilai({"lisan": utuh}) == 0


def test_cerita_yang_tidak_tertangkap_dinilai_lebih_buruk():
    assert N.nilai({"cocok": {"skor": 4}}) > N.nilai({"cocok": {"skor": 9}})
