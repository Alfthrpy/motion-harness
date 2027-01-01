# ADR-005: lagu ditulis di repo, dimainkan sampel alat asli
Status: dipakai, menunggu penilaian pemilik (2027-01-01)

## Konteks
Pemilik menilai musik lama jelek. Musik itu bunyi sintetis dengan akor berulang, tanpa melodi dan tanpa penutup (SPEC-015).

## Keputusan
- Bawaan: 14 lagu yang ditulis sebagai data (`panggung/lagu.py`), dua per suasana, dimainkan dengan rekaman alat asli berlisensi CC0.
- Alasannya: panjang, henti, dan penutup lagu bisa dipaskan ke kata dan akhir video. Rekaman jadi harus dipotong.
- Musik milik pemilik bisa ditaruh di `musik/` dan langsung bisa dipilih.
- Model pembuat musik tidak dipakai: berat atau berbayar, dan lisensi hasilnya perlu dicek per layanan.

## Akibat
- Ukuran repo bertambah sekitar 7 MB.
- Mutu lagu bergantung pada tulisan di `lagu.py`. Agen penulisnya tidak bisa mendengar; telinga pemilik yang memutuskan.
- Bila pemilik menolak, pustaka rekaman berlisensi jelas menjadi bawaan. Penempatan per kata dan campurannya tetap terpakai.
