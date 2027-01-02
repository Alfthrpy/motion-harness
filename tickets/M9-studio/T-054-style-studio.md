---
id: T-054
judul: Studio gaya
milestone: M9
spec: SPEC-020
butuh: T-051
status: tinjau
---
# T-054: Studio gaya

Spec: [SPEC-020 Studio gaya](../../specs/M9-studio/SPEC-020-style-studio.md)

## Kriteria selesai
- [x] Gaya bisa diubah dengan pratinjau langsung, disimpan, dijadikan bawaan, dan dihapus
- [x] Ada gaya bawaan baru yang tidak kekuningan
- [x] Gaya lama tetap menghasilkan gambar yang sama
- [x] Gaya satu video bisa diganti tanpa agen dan kembali ke peninjauan
- [x] Permintaan dengan kata-kata mengubah setelan
- [ ] **[pemilik]** Gaya Jernih sudah tidak kekuningan dan enak dilihat
- [ ] **[pemilik]** Mengubah gaya terasa mudah

## Bukti
- `tests/py/test_look.py` dan `tests/js/grade.test.js` lulus; seluruh tes: 262 Python, 7 render, 73 JS.
- Empat video lama: gambar dan suara sama persis dengan sebelum perubahan mesin.
- Di browser: pratinjau siap 2 detik tanpa GPU, simpan sebagai gaya baru, ubah lagi, jadikan bawaan, lebar 390 px tanpa luapan.
- Model sungguhan, permintaan "lebih dingin, kayak komik cetak, garis tebal": lima setelan berubah sesuai, Rp9,19.
- `tidur-di-warkop` diganti ke Jernih lewat aplikasi: draf digambar ulang dan kembali menunggu pemilik. Datanya sudah dikembalikan.

## Belum
- Kertas dan Cetak masih memakai cat ruangan asli, jadi ikut kekuningan sampai pemilik mengubahnya.
- Pratinjau langsung belum dicoba di Windows.
