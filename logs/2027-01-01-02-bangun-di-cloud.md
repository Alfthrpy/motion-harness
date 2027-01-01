# 2027-01-01, sesi 02: bangun di cloud

## Permintaan pemilik
Kerjakan semua yang bisa dikerjakan di cloud sampai habis. Setelah itu pemilik menguji Blender dan GPU di PC lokal (NVIDIA GTX).

## Posisi sekarang
- Alur arahan -> suara -> rencana -> bunyi -> lembar frame sudah berjalan utuh untuk `contoh/kopi-utang.json` (23 detik, 11 baris, suara dalang).
- Tujuh set dipanggang di CPU. Hasil akhirnya belum diperiksa semua.
- Berikutnya: periksa tujuh set, perintah `panggung` (CLI) dan MCP, tes Python, pemeriksaan mutu, tokoh tambahan, uji model murah lewat Kenari.

## Keputusan
- Uji model memakai Kenari, bukan OpenRouter (keputusan pemilik). Batas biaya yang dipasang agen sendiri: total Rp10.000.
- Status `tinjau`: pekerjaan agen terbukti, tinggal penilaian pemilik atau uji lokal.
- Blender hanya memanggang cahaya. Geometri dibuat kode sendiri, tiap komponen cahaya dipanggang sekali lalu dicampur per suasana.
- Dinding depan set hanya terlihat bila kamera di dalam ruangan.
- Kamera mencari sudut sendiri: wajah terlihat, tidak terhalang, dan tetap di satu sisi garis percakapan.

## Hasil ukur
- Tes JS: 43 lolos, 0 gagal.
- Panggang warkop di CPU cloud, 12 sampel, peta 1536: 85 detik termasuk peredam derau.
- Ketepatan waktu kata pada 152 kata sintetis: awal kata median 5 ms, p90 168 ms. Ini kalimat buatan, bukan suara yang ditandai manusia.
- Kenyaringan akhir kopi-utang -14,9 LUFS, puncak -0,3 dB. Target -14 dan puncak -1,2 belum tercapai.

## Belum diuji
- Adapter ElevenLabs (tidak ada kunci).
- `arahan.py`, `bunyi.py`, dan `video.py` belum punya tes otomatis.
