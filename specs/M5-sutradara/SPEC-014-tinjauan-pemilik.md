---
id: SPEC-014
judul: Tinjauan pemilik di tengah pengerjaan
milestone: M5
status: draf
---
# SPEC-014: Tinjauan pemilik di tengah pengerjaan

Agen mengerjakan, pemilik memutuskan di beberapa titik saja. Asalnya: cacat video pertama lolos dari pemeriksa kode dan baru ketahuan setelah frame-nya dilihat (K-015).

## Siapa memperbaiki apa
| Jenis masalah | Contoh | Ditangani |
|---|---|---|
| Isi video | Kalimat, emosi, kamera, jeda | Agen murah, per baris |
| Selera | Kurang lucu, musik mengganggu | Pemilik memberi catatan, agen menjalankan |
| Cacat mesin | Kaki menembus kursi, tokoh hilang | Antrean `lapor`; dikerjakan model kuat atau manusia, lalu diberi tes |

Agen murah tidak boleh mengakali cacat mesin dengan mengubah cerita.

## Titik berhenti
| Tahap | Yang dilihat pemilik | Kenapa di sini |
|---|---|---|
| 1. Cerita | Dialog dan ringkasan | Mengubahnya belum memakan biaya suara dan render |
| 2. Papan cerita | Satu gambar per baris, dengan suara | Kamera, emosi, dan musik sudah terasa tanpa render penuh |
| 3. Draf | Video utuh | Gerak dan irama baru bisa dinilai saat diputar |

Mode per video: `penuh` (tiga tahap), `ringkas` (cerita dan draf, bawaan), `bebas` (tanpa berhenti, hasilnya ditandai belum ditinjau).

## Cara kerja
1. Agen memanggil `serahkan(id, tahap)`. Alat menyimpan versinya, lalu agen berhenti.
2. Pemilik membuka aplikasi lokal (SPEC-016): memutar video, memberi catatan pada detik yang sedang tampil, lalu memilih **Setuju** atau **Perbaiki**. Detik diterjemahkan kode menjadi nomor baris.
3. Agen memanggil `mulai(id)` dan menerima catatan yang masih terbuka. Tiap catatan dijawab dengan perubahan yang dibuat atau alasan tidak bisa.
4. Tinjauan berikutnya menandai baris yang berubah dan bisa memutar draf sebelumnya. Baris yang berubah tanpa diminta ditandai.

## Aturan
- Persetujuan terikat pada sidik arahan, suara, tokoh, set, dan versi mesin. Bila salah satunya berubah, persetujuan gugur.
- Kecuali pada mode `bebas`, `render(final)` ditolak tanpa persetujuan draf yang masih berlaku. Suara dan render draf ditolak bila cerita belum pernah disetujui.
- Kunci ini berlaku untuk agen lewat MCP dan agen di dalam aplikasi. Terminal dianggap tangan pemilik, jadi agen yang punya akses terminal bisa melewatinya.
- Menyetujui dan mengganti mode hanya bisa dari aplikasi, tidak tersedia di MCP.
- Setelah tiga putaran pada catatan yang sama, agen berhenti dan melapor.
- Catatan yang muncul di tiga video diusulkan menjadi aturan di `selera.md`. Pemilik yang mengesahkan.
