# Riset 001: bedah video referensi
Tanggal: 2027-01-01. File dari pemilik, tidak disimpan di repo karena karya kreator lain (@garispustaka). Dipakai untuk mempelajari teknik, bukan untuk ditiru tokohnya.

## Hasil ukur
| Hal | Nilai |
|---|---|
| Format | 576 x 1024, 30 fps, 60,97 detik |
| Potongan keras | 0 terdeteksi (ffmpeg `scene > 0.25`; potongan halus bisa lolos) |
| Kata terucap | sekitar 196, atau 3,2 kata per detik (Whisper small) |
| Kenyaringan | -14,1 LUFS, LRA 2,7 |
| Hening di atas 0,25 detik | 1 kali, sekitar detik 48 (ambang -35 dB) |

## Terlihat di frame
- Kepala berupa bidang datar. Saat nengok, mata, alis, dan mulut bergeser seolah menempel di bola.
- Telinga dan blok rambut samping muncul di sisi yang berlawanan dengan arah nengok.
- Kedip terjadi di sekitar awal nengok.
- Kamera hampir selalu bergerak; perpindahan antar tokoh berupa geser cepat dengan blur.
- Bayangan dan cahaya jendela jatuh di lantai 3D, sehingga tokoh terasa berada di ruangan.
- Tokoh latar ikut bereaksi. Layar TV menjadi panggung grafik yang dianimasikan.
- Subtitle 1-2 kata mengikuti ucapan.

## Dugaan, belum terbukti
Dibuat dari kode atau mesin 3D, bukan model video generatif: teks, angka, dan wajah tetap konsisten selama satu menit.

## Kelemahan yang bisa kita lampaui
- Bentuk mulut sedikit.
- Badan dan tangan kaku; berat badan jarang berpindah.
- Hampir tidak ada hening, jadi momen penting kurang diberi ruang.
