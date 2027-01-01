# K-016: nama parameter tanpa arti membuat agen yakin pada hasil yang terbalik
Status: dicegah
Kata kunci: gerak, wajah, kelopak, tidur, agen

## Gejala
Catatan pemilik berbunyi "matanya harus merem penuh". Ember membuat gerak dengan `kelopak: 1`, lalu menjawab "mata merem penuh". Di gambar, matanya justru terbuka lebar. Semua pemeriksa kode lolos.

## Penyebab
Agen hanya menerima daftar nama `wajah`, tanpa arti angkanya. `kelopak` 1 berarti terbuka. Emosi untuk tidur juga belum ada di pustaka.

## Pencegahan
- `guides/create.md` menjelaskan arah tiap angka wajah, dan tes menolak kunci wajah yang belum dijelaskan.
- Emosi `tidur` ditambahkan.
- Jawaban agen ditampilkan sebagai pengakuan di halaman tinjau, tidak menutup catatan. Pemilik yang menutupnya setelah melihat gambarnya.

## Asal
Uji T-041, video `tidur-di-warkop`, 2027-01-01.
