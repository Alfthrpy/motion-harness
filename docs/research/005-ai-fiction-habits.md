# 005: Mengapa cerita AI terasa buatan AI

Tanggal: 2027-01-02. Sumber: Russell dkk., *StoryScope: Investigating idiosyncrasies in AI fiction*, COLM 2026, [arXiv 2604.03136](https://arxiv.org/abs/2604.03136) v6. Dibaca penuh termasuk tabel 14 sampai 17.

## Isi paper
10.272 ide cerita, masing-masing ditulis satu manusia dan lima model (Claude, DeepSeek, Gemini, GPT, Kimi), sekitar 5.000 kata per cerita. Setiap cerita diberi 304 ciri tentang **pilihan cerita**, bukan gaya kalimat. Dari ciri itu saja, manusia dan AI terbedakan dengan macro-F1 93,2%. Setelah kalimatnya dipoles supaya tidak berbau AI, angkanya hanya turun dari 95,5% ke 93,9%.

**Artinya untuk kita: memperhalus kata tidak menyembuhkan naskah. Yang harus diubah rencananya.**

| Kebiasaan | Manusia | AI | Dipakai di panduan |
|---|---|---|---|
| Narator mengucapkan temanya | 52% | 77% | Tidak ada yang mengucapkan pelajaran |
| Dialog dipakai berdebat filsafat | 34% | 59% | Tokoh membahas uang, piring, dan jam |
| Selesai lewat pengertian batin | 27% | 47% | Masalah selesai karena kejadian |
| Selesai karena pilihan tokoh utama | 46% | 69% | Kejadian luar boleh ikut campur |
| Tanpa cerita sampingan | 57% | 79% | Urusan kedua yang ikut menentukan |
| Tokoh utama abu-abu | 59% | 38% | Dua-duanya sedikit salah |
| Kejutan mengubah arti adegan awal (1 sampai 5) | 3,28 | 2,95 | Kalimat berarti dua |
| Menyebut rujukan nyata dengan namanya | 47% | 24% | Detail khas |
| Perasaan lewat tubuh ("dada sesak") | 38% | 81% | Perasaan disebut biasa |
| Perasaan disebut langsung | 29% | 8% | sama |
| Tokoh dikenalkan lewat gambaran luar | 30% | 52% | Dikenal dari ucapannya |

Cerita manusia juga lebih beragam: 24,7% masuk sepersepuluh cerita terlangka, AI 7,1%. Karena itu panduan menyuruh membuang ide pertama dan tidak memakai semua resep sekaligus.

## Yang tidak bisa disimpulkan dari paper
- **Khas manusia tidak sama dengan bagus.** Paper mengukur perbedaan, bukan mutu atau kelucuan.
- Bahannya prosa panjang berbahasa Inggris dari buku terbit. Kita menulis dialog komedi Indonesia 60 detik. Kilas balik, banyak lokasi, dan penciuman tidak dibawa.
- Muse Ember tidak diuji. Cirinya ditemukan dan dinilai oleh LLM; validasi manusianya 12 cerita.
- Petunjuk untuk penulis di bawah ini tafsiran kami, bukan saran penulis paper.

## Bukti di naskah kita
"Kue Ulang Tahun Bos" ditutup "Berarti kita berdua yang salah. Kita hadapi bos bersama." Itu pelajaran yang diucapkan dan penyelesaian lewat saling mengerti sekaligus. "Sakit Tanggal Satu" melunak lewat "Ibu dulu juga begitu".

## Uji
`tools/writing_trial.py`: ide sama, Muse Ember 1.1 menulis dengan dan tanpa `guides/writing.md`, 16 naskah per cara. DeepSeek membaca tanpa tahu mana yang mana; tiap pasangan dinilai dua kali dengan urutan ditukar.

| | Putaran 1, tanpa | Putaran 1, dengan | Putaran 2, tanpa | Putaran 2, dengan |
|---|---|---|---|---|
| Lebih ingin ditonton (dari 32) | 12 | 20 | 9 | 23 |
| Lebih lucu | 13 | 19 | 14 | 18 |
| Lebih jelas sekali dengar | 18 | 14 | 16 | 16 |
| Lebih seperti orang sungguhan | 11 | 21 | 14 | 18 |
| Selesai lewat saling mengerti (dari 16) | 3 | 3 | 6 | 1 |
| Masalah utama tidak selesai | 1 | 5 | 1 | 4 |

- **Putaran 1** membuka dua cacat panduan: "tiga detail khas" menjadi hujan angka yang harus dihitung penonton, dan banyak adegan memudar tanpa pukulan akhir. Panduan diperbaiki.
- **Putaran 2** memakai delapan ide baru yang ditulis sesudah perbaikan itu.
- Hitungan "pelajaran diucapkan" putaran 1 (75% lawan 44%) **dibuang**: dibaca langsung, kebanyakan hanya punchline. Definisinya dipertajam di putaran 2, hasilnya 1 lawan 0 dari 16, jadi di naskah sependek ini ceramah memang jarang.

## Batas uji
- Yang menilai satu model murah, bukan manusia. Pasangan dengan urutan ditukar bukan bukti yang berdiri sendiri; yang sungguh terpisah hanya 16 per putaran.
- Unggul tipis di "lucu" bisa jadi kebetulan. Masalah yang tidak selesai masih lebih sering daripada tanpa panduan.
- Biaya kedua putaran Rp3.386, ditambah beberapa panggilan dari dua kali jalan yang gagal di awal.
- Belum diuji sampai jadi video.
