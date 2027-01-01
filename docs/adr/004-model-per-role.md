# ADR-004: pembagian model per peran
Status: diterima sementara (2027-01-01). Ditinjau lagi setelah pemilik menilai video.

## Konteks
Hasil [model-trials](../research/model-trials/) lewat Kenari, dengan panduan repo ini dan perbaikan dari pesan galat, paling banyak tiga putaran. "Sah" berarti lolos pemeriksa, **bukan** berarti bagus.

| Peran | Model | Sah | Sah langsung | Rata-rata Rp per tugas |
|---|---|---|---|---|
| Arahan | DeepSeek | 30/30 | 18 | 48 |
| Arahan | Ember | 11/11 | 7 | 82 |
| Gerak | DeepSeek | 30/30 | 27 | 4 |
| Gerak | Ember | 10/10 | 3 | 22 |
| Denah set | DeepSeek | 29/30 | 21 | 40 |
| Denah set | Ember | 4/5 | 2 | 123 |
| Modul | DeepSeek | 9/9 | 6 | 18 |

- **Kecepatan:** Muse Ember menulis sekitar 250 token per detik dalam satu sesi agen; arahan 60 detik selesai sekitar 30 detik. DeepSeek untuk tugas sejenis melewati 115 detik, dan di agen melewati 240 detik sehingga terputus.
- **Agen penuh:** DeepSeek menyelesaikan video 36 detik dari naskah pemilik dalam 31 langkah, 9,4 menit, Rp721, dan naskahnya utuh. Ember membuat video 60 detik dari satu kalimat ide dalam 37 langkah sampai MP4 pertama, Rp1.019, dengan ingatan dihapus di tengah jalan. Ember lalu terus memoles dan berhenti karena batas 40 langkah.
- **Penonton:** Ember menonton 10 video tiga kali. Tebakan emosinya sama dengan arahan pada 115 dari 228 penilaian (50%; menebak acak dari 18 pilihan sekitar 6%). Jawabannya juga berubah antar ulangan, misalnya 4/6 lalu 2/6 untuk video yang sama. Belum jelas apakah wajahnya yang kurang terbaca atau penontonnya yang keliru; itu perlu mata manusia.

## Keputusan
| Peran | Model | Alasan |
|---|---|---|
| Agen utama dan arahan | Muse Ember 1.1 | Jauh lebih cepat; selisih biayanya puluhan rupiah per arahan |
| Gerak, modul, dan denah set | DeepSeek v4.1 flash | Lebih murah, dan pada uji ini lebih sering lolos; lambatnya tidak mengganggu karena jarang dikerjakan |
| Kritik video | Kode dulu, Ember hanya pemberi petunjuk | Tebakan emosinya terlalu sering meleset untuk memutuskan apa pun |

Semua peran tetap bisa ditukar: harness tidak bergantung pada satu model.

## Batas bukti
- Arahan diuji 30 tugas sekali; gerak 10 tugas tiga kali; set 10 tugas tiga kali; kritik 10 video tiga kali. Modul diuji dua kali, dan pemeriksanya berubah di antaranya.
- Ember diuji lebih sedikit daripada DeepSeek. Kualitas cerita kedua model belum dibandingkan oleh manusia.
