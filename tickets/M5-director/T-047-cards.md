---
id: T-047
judul: Kartu produk dan video promo MALAS
milestone: M5
spec: SPEC-017
butuh: T-027
status: tinjau
---
# T-047: Kartu produk dan video promo MALAS

Spec: [SPEC-017 Kartu produk dan penutup](../../specs/M5-sutradara/SPEC-017-kartu.md)

## Kriteria selesai
- [x] Kartu `ponsel` dan `penutup` bisa ditulis di arahan dan menempel ke kata
- [x] Salah tulis, gambar di luar `aset/`, dan warna yang keliru ditolak dengan saran
- [x] Satu video promo utuh dari cerita sampai draf MP4
- [ ] **[pemilik]** Ceritanya lucu dan cara MALAS ditampilkan pas
- [ ] **[lokal]** Render final 1080p di PC pemilik

## Bukti
- `video/malas-promo`: draf 59 detik, 3 adegan, 886 frame; pemeriksaan teknis 0 temuan.
- `pytest tes/py/test_kartu.py`; seluruh tes Python (154) dan JS (59) lolos.
