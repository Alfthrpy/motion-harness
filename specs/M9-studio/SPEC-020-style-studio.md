---
id: SPEC-020
judul: Studio gaya
milestone: M9
status: draf
---
# SPEC-020: Studio gaya

Pemilik bisa melihat, mengubah, dan memilih gaya gambar tanpa menyentuh kode. Alasannya: gaya lama terasa kekuningan, dan itu selera, jadi kendalinya ada di pemilik.

## Dari mana kuningnya
Ada tiga sumber, masing-masing punya kendali sendiri di `style.grade`:
| Sumber | Kendali | Cara kerja |
|---|---|---|
| Cat dinding, kusen, lantai berwarna krem | `paint`, `paint_color` | Shader set mengganti warna kuning dan krem saja. Kayu, merah, hijau, biru, dan tokoh tidak berubah. |
| Cahaya panggang dan pantulannya | `neutral` | Cahaya hangat dibuat putih. Malam yang biru tetap biru. |
| Warna akhir | `warmth`, `brightness`, `contrast`, `saturation` | Koreksi seluruh gambar di `engine/post.js`. |

Tanpa `grade`, gambar sama persis dengan sebelumnya. Set tidak perlu dipanggang ulang.

## Aturan
- Gaya bawaan (`jernih`, `utama`, `kertas`, `cetak`) tidak pernah ditimpa. Mengubahnya selalu membuat gaya baru.
- Gaya buatan pemilik yang sudah dipakai video mendapat versi baru, jadi video lama tidak berubah.
- Bawaan untuk video baru: `jernih@1`. Pilihan pemilik disimpan di `styles/default.json` dan tidak di-commit.
- Setelan yang boleh diubah ada di satu daftar, `SLIDERS` di `stage/look.py`. Nilai dari halaman dan dari model lewat pemeriksaan yang sama.
- Permintaan dengan kata-kata hanya boleh menghasilkan nilai setelan, bukan kode.
- Ganti gaya satu video tidak memakai agen: rencana disusun ulang dari suara yang ada, draf digambar ulang, lalu diserahkan lagi ke pemilik. Cerita dan suara tetap.

## Pratinjau langsung
`app/preview.html` menjalankan mesin gambar yang sama di dalam bingkai tersendiri. Server hanya membuka berkas mesin, gaya, tokoh, dan set. Kode buatan agen (modul, `build.js`) tidak dibuka, jadi tidak pernah berjalan di halaman pemilik.
