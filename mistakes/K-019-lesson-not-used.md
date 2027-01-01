# K-019: pelajaran sudah tertulis, tetapi kode tetap melanggarnya
Status: dicegah
Kata kunci: dalang, emosi, vocoder, intonasi, telegram, subtitle

## Gejala
Pemilik: naskah tidak bisa dimengerti, intonasi dan potongan kata tidak cocok, suaranya jelek.

## Penyebab
1. K-005 sudah mencatat emosi DSP dalang terdengar rusak. Penghubung `dalang_.py` tetap memetakan emosi tokoh ke sana: 44 dari 53 baris episode diolah vocoder.
2. Panduan meminta "rata-rata di bawah 12 kata" tanpa batas bawah. Hasilnya rata-rata 3,5 kata per kalimat, 55% paling banyak tiga kata. Suara membacanya patah-patah dan penonton kehilangan konteks.
3. Subtitle dipotong tiap tiga kata tanpa melihat frasa.
4. Pembaca uji di ruang penulis menilai lubang logika, tidak pernah ditanya apakah ceritanya tertangkap.

## Pencegahan
Dalang selalu dikirim polos. `spoken_stats()` di `tools/script.py` mengukur kalimat telegram, pembaca menceritakan ulang dan dibandingkan dengan rencana, dan `split_subtitles` memotong per frasa. Dijaga tes di `test_voice.py`, `test_direction.py`, dan `test_script.py`. Sebelum menulis penghubung, cari kata kuncinya di `mistakes/`.

## Asal
Log `2027-01-01-07-voice-and-script`.
