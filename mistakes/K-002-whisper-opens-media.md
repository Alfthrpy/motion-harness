# K-002: Jangan mengandalkan faster-whisper untuk membuka file media
Status: terbuka
Kata kunci: whisper, av, audio, transkripsi

## Gejala
`TypeError: open() got an unexpected keyword argument 'metadata_errors'` saat `transcribe("ref.mp4")`.

## Penyebab
Dugaan: versi PyAV yang terpasang tidak cocok dengan faster-whisper. Terjadi di Python global, bukan di lingkungan uv milik dalang.

## Pencegahan
Ubah dulu dengan ffmpeg ke WAV mono 16 kHz, baca sebagai array numpy, lalu kirim array-nya. Cara ini terbukti jalan. Pakai lingkungan yang versinya dikunci.

## Asal
Saat membedah video referensi, logs/2027-01-01-01-perencanaan.md
