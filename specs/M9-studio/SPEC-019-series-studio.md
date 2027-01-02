---
id: SPEC-019
judul: Studio seri
milestone: M9
status: draf
---
# SPEC-019: Studio seri

Satu seri adalah satu dunia cerita untuk banyak video. Tokoh, aturan, dan candaannya diingat dari episode ke episode.

## Data
- Isi seri: `series/<id>.json`, ikut di-commit. Ditulis utuh lalu ditukar, di bawah kunci. Nomor `rev` menolak simpanan yang menimpa perubahan dari tempat lain.
- Keadaan kerja (usulan, antrean, biaya): `out/series/<id>.json`, tidak di-commit, tetap ada setelah aplikasi dibuka ulang.
- Seri menyimpan: judul, tema, nada, tokoh (peran, kemauan, rahasia), tempat, aturan, candaan berulang, bawaan video (gaya, musik, durasi, suara, cara memeriksa), babak, dan episode.
- Id episode tidak pernah dipakai ulang. Satu video hanya masuk satu seri.

## Perilaku
1. **Usulan tidak mengubah apa pun** sampai pemilik memilih. Ini berlaku untuk model bawaan dan agen lewat MCP.
2. **Ide episode** harus memakai tokoh dan tempat seri, dan tidak mirip dengan episode lain atau ide yang pernah ditolak. Kesalahan dikirim balik ke model, paling banyak tiga percobaan dan Rp500 per usulan. Batas diperiksa sebelum tiap panggilan, jadi panggilan terakhir bisa sedikit melewatinya.
3. **Buat episode ini** memakai jalur pembuatan video biasa. Ide dan bawaan seri masuk ke permintaan. `start(id)` mengirim isi seri, ringkasan episode sebelumnya, dan ide yang disimpan untuk episode berikutnya.
4. **Konteks seri tidak boleh menggeser arahan.** Ukurannya dibatasi sisa ruang jawaban MCP. Episode paling lama dipendekkan lebih dulu, isi seri paling akhir.
5. **Antrean** mengerjakan satu video dalam satu waktu untuk semua seri. Antrean menunggu di tiap titik persetujuan, dan berhenti saat batas biaya total tercapai, ada galat, atau pemilik menghentikannya.
6. **Ringkasan** ditulis sekali setelah cerita disetujui. Tanpa kunci LLM, isinya diambil dari maksud tiap adegan. Suntingan pemilik tidak ditimpa.
7. **Membuang episode atau menghapus seri tidak menghapus video.** Seri yang dihapus dipindah ke `out/series/deleted/`.
8. **Tanpa kunci LLM** semuanya tetap bisa diisi sendiri, dan halaman menampilkan pesan untuk agen MCP.

## MCP
`guide("series")`, `search("series")`, `search("series", "<id>")`, `create("series", {...})`, `create("episodes", {...})`. Kedua `create` hanya menaruh usulan.

## Keamanan
Sama dengan aplikasi: id dicocokkan dengan pola ketat, tulisan ditampilkan sebagai teks, kunci tidak pernah ada di jawaban atau log.

## Di luar cakupan
Gambar sampul buatan sendiri, mengunggah ke media sosial, dan mengerjakan beberapa video sekaligus.
