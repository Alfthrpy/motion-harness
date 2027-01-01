# 2027-01-01, sesi 02: bangun di cloud

## Permintaan pemilik
Kerjakan semua yang bisa dikerjakan di cloud sampai habis. Setelah itu pemilik menguji Blender dan GPU di PC lokal (NVIDIA GTX). Uji model lewat Kenari. Di tengah sesi: lengan diperbaiki karena terlihat aneh, dan uji agen dipindah ke Muse Ember karena DeepSeek lambat.

## Posisi sekarang
- Semua tiket yang bisa dibuktikan di cloud berstatus `done` atau `tinjau`. Sisanya menunggu pemilik atau PC ber-GPU.
- **Langkah berikutnya:** ikuti [docs/testing/local.md](../docs/testing/local.md) di PC pemilik, lalu isi Bukti T-001, T-003, T-008, dan T-020.
- Setelah itu pemilik memilih gaya (T-005), menyetujui tokoh (T-017), dan menilai video (T-002, T-032). Jawaban itu menutup gerbang M0 (T-006).

- Tanggapan pemilik setelah menonton: videonya bagus, tetapi masih perlu diperbaiki agen kuat, jadi perlu titik tinjauan manusia; musik latarnya jelek. Rencananya SPEC-014 (T-040 sampai T-042) dan SPEC-015 (T-043 sampai T-045). Belum ada kodenya.

## Yang jadi
- Alur penuh dari ide atau naskah sampai MP4 lewat CLI dan MCP.
- 10 set, 8 tokoh bawaan, 18 emosi, 70 benda, 3 gaya, 4 suasana per set.
- Dua video dibuat model murah tanpa bantuan: `wifi-kantin` (DeepSeek, naskah pemilik) dan `janji-tetangga` (Ember, 60 detik dari satu kalimat ide).

## Keputusan
- Ember menjadi agen utama; DeepSeek untuk gerak, modul, dan denah ([ADR-004](../docs/adr/004-model-per-role.md)).
- Batas biaya uji Rp10.000 dipasang agen dan ditegakkan kode; terpakai Rp9.321.
- `tinjau`: pekerjaan agen terbukti, tinggal penilaian pemilik atau uji lokal.
- Blender hanya memanggang cahaya. Geometri dibuat kode sendiri.
- `bahu_a_b` berarti melihat b dari balik bahu a, sesuai panduan; sebelumnya kode memakai arti terbalik.

## Hasil ukur
- Kecepatan di cloud tanpa GPU: sekitar 4 frame per detik (540x960) saat mesin sibuk. Bukan patokan.
- Awal kata pada 152 kata sintetis: median 5 ms, p90 168 ms.
- Kenyaringan akhir: -14 LUFS, selisih paling besar 0,5.

## Belum / jebakan
- ElevenLabs baru diuji dengan tiruan API, belum dengan kunci asli.
- EEVEE dan kecepatan GPU belum dicoba.
- Penekanan kata dari dalang kadang dilewati karena kata seperti "lima" tidak ditemukan dalam audio. Videonya tetap jadi, hanya tekanannya hilang.
- Apakah gerak dan ceritanya enak ditonton. Belum ada manusia yang menilai.

## Pelajaran
K-007 sampai K-015. Yang paling sering: pemeriksa bilang bersih, tetapi cacatnya langsung terlihat saat frame dibuka.
