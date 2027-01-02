---
id: SPEC-018
judul: Studio aset
milestone: M9
status: draf
---
# SPEC-018: Studio aset

Satu halaman untuk melihat, mengatur, dan membuat semua bahan video. Alamatnya `#/aset`.

## Jenis
| Jenis | Bisa dibuat di studio | Asal |
|---|---|---|
| Tokoh, tempat, gerak, efek | ya, dari satu kalimat | `characters/`, `set/`, `library/gestures/`, `modules/` |
| Figuran | ya, gratis tanpa LLM | disimpan sebagai tokoh |
| Musik, benda di tangan, perabot | tidak, hanya dilihat dan diatur | pustaka dan `music/` |

## Mengatur
- Kategori, favorit, sembunyi, nama tampilan, dan catatan disimpan di `assets/catalog.json`, satu berkas yang dilacak Git dan ditulis utuh di bawah kunci. Tempatnya bukan di `library/`, karena isi folder itu ikut menentukan cache render.
- Berkas dan id aset tidak pernah diubah.
- Aset tersembunyi, dan aset buatan studio yang belum disetujui, tidak muncul di `search`. Video yang sudah memakainya tetap sah.

## Membuat
1. Pemilik memilih jenis dan menulis satu kalimat, boleh berawal dari aset yang ada. Variasi tokoh dan tempat menjadi versi berikutnya (`@n+1`); gerak dan efek mendapat nama baru. Yang lama tidak berubah.
2. Satu proses per pekerjaan di `out/asset-jobs/`. Kemajuan dibaca dari berkas, jadi muat ulang halaman atau menutup aplikasi tidak menghentikannya. Hentikan mematikan seluruh anak prosesnya.
3. Jawaban LLM diperiksa pemeriksa yang sama dengan MCP. Kesalahannya dikirim balik, paling banyak 4 putaran.
4. Panjang jawaban dihitung dari sisa uang, jadi biaya tidak melewati batas per pekerjaan (bawaan Rp500). Model tanpa harga yang diketahui ditandai apa adanya.
5. Tempat dibangun di folder pekerjaan dan baru masuk `set/` setelah lengkap. Bila Blender gagal, rancangannya dipakai lagi tanpa biaya. Tempat punya antrean sendiri.
6. Hasil menunggu persetujuan pemilik, sama dengan `stage approve`.

Tanpa kunci LLM, halaman memberi pesan siap tempel untuk agen pemilik lewat MCP.

## Membuang
Hanya aset buatan studio yang belum disetujui dan tidak disebut berkas video mana pun. Dipindah ke `out/trash/` dan bisa dikembalikan.

## Gambar
Digambar mesin yang sama dengan video, disimpan di `out/asset-pictures/` menurut sidik isi, dan muncul bertahap di latar.

## Keamanan
Mengikuti pagar aplikasi (SPEC-016). Id diperiksa terhadap daftar aset nyata sebelum menjadi jalur berkas; hanya gambar hasil sendiri yang dilayani. Persetujuan, kategori, dan tempat sampah tidak ada di MCP.
