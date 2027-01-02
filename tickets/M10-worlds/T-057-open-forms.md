---
id: T-057
judul: Bentuk bebas
milestone: M10
spec: SPEC-023
butuh: T-056
status: tinjau
---
# T-057: Bentuk bebas

Spec: [SPEC-023 Bentuk bebas](../../specs/M10-worlds/SPEC-023-open-forms.md)

## Kriteria selesai
- [x] Video tanpa tokoh, tanpa ruangan, atau tanpa kata lolos pemeriksaan dan bisa dirender
- [x] Modul agen melukis di layar mengikuti kata, dan hasilnya tidak bergantung urutan frame
- [x] Agen menggambar bagian tokoh dan benda sendiri, dan menggerakkan bagian itu
- [x] Dunia dengan permintaan rinci memakai nama, bentuk, dan warna yang diminta
- [x] Dua video nyata dibuat penuh oleh model: satu tanpa tokoh, satu dengan tokoh yang tidak ada bagiannya
- [ ] **[pemilik]** Agen berani keluar dari bentuk dialog, dan hasilnya layak

## Bukti
- `tests/py/test_free.py`, `tests/js/free.test.js`. Kartu lama digambar persis sama (`cards.golden.json`). Dari empat video lama, tiga sama persis; `episode-tiga` berubah satu frame karena gerak `pegang_telinga` yang dulu rusak kini benar ([K-021](../../mistakes/K-021-steps-all-at-once.md)).
- Muse Ember 1.1 lewat aplikasi, tanpa campur tangan: "kenapa kopi bikin melek" (30 detik, tanpa tokoh, satu modul layar buatannya sendiri, lolos uji pada kiriman pertama) dan "naga takut lilin" (naga bersayap serta kue berlilin yang digambarnya sendiri, diceritakan narator).
- Dua catatan pemilik lewat aplikasi dikerjakan agen sendiri: gagang cangkir dan wajah ngantuk, sayap yang mengibas.
- "Lampu di dasar laut" dari dunia tanpa tokoh: ilustrasi tiga makhluk, teks bertumpuk ditangkap `check()` lalu dirapikan agen.
- Dunia "Sebelas Ribu Meter" dari permintaan rinci: judul, bentuk, dan palet gelapnya dipakai di ketiga arah.

## Belum
- Agen tidak melihat gambar. Letak tulisan diperiksa `check()`, tetapi bentuk yang salah, misalnya gagang cangkir lepas, baru ketahuan saat ditinjau pemilik.
- Belum ada kategori kamera khusus untuk panggung kosong selain bidikan biasa dan `free`.
