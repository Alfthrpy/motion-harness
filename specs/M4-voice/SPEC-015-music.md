---
id: SPEC-015
judul: Musik latar
milestone: M4
status: draf
---
# SPEC-015: Musik latar

Pemilik menilai musik sekarang jelek (2027-01-01). Spec ini menggantikannya.

## Keadaan musik lama
- Nada dibuat dari rumus sederhana, bukan alat musik yang direkam.
- Hanya akor berulang dengan hiasan acak. Tidak ada melodi, bagian, atau penutup.
- Satu jenis untuk seluruh video, tidak tahu kapan lelucon atau adegan berganti.
- `music` di tingkat adegan diterima pemeriksa tetapi tidak dipakai, tanpa peringatan.

## Sumber musik
| Pilihan | Kelebihan | Kekurangan |
|---|---|---|
| A. Pustaka rekaman berlisensi jelas | Suara alat asli, ringan, hasilnya tetap | Perlu kurasi; bisa terdengar berulang |
| B. Lagu ditulis kode, dimainkan sampel alat asli | Panjang dan hentinya bisa pas dengan cerita | Mutu komposisi belum tentu bagus |
| C. Model pembuat musik, lokal atau awan | Ragam paling banyak | Berat atau berbayar; lisensi bobot dan hasil harus dicek |

Ketiganya memenuhi kontrak yang sama: suasana dan durasi masuk; WAV, tempo, letak ketukan, bagian, dan lisensi keluar. Yang dipakai B, ditambah musik milik pemilik sebagai A: [ADR-005](../../docs/adr/005-music-source.md). C tidak diuji.

## Musik mengikuti cerita
- Tiap adegan punya musiknya sendiri, boleh `tanpa`.
- Perintah menempel ke kata: `tokens_in`, `stop_reason`, `rise`, `turun`. Contoh utama: musik berhenti tepat sebelum kalimat lucu.
- Pergantian jatuh di ketukan terdekat. Akhir lagu memakai penutup, bukan dipotong.
- `stop_reason` memotong lagu tepat di kata; tempo digeser sedikit supaya potongannya jatuh di ketukan. `rise` dan `turun` digeser ke ketukan terdekat.
- Agen memilih dari `search(musik)` berdasarkan suasana dan alat, bukan membuat lagu sendiri.

## Campuran
- Musik turun mengikuti suara orang dan naik lagi di jeda, tanpa terdengar memompa.
- Daerah nada suara manusia dikurangi pada musik agar dialog jelas.
- Pemilik bisa mengganti musik sendiri di aplikasi; suara dicampur ulang dan ditempel ke video tanpa menggambar ulang.
- Pemeriksa mengukur selisih dialog dan musik. Ukuran ini tidak berarti musiknya enak.

## Selesai bila
Pemilik memilih musik baru dalam uji buta melawan musik lama dan versi tanpa musik.
