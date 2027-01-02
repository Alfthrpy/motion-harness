# K-026: render yang dilanjutkan sedikit berbeda di Windows
Status: dicegah
Kata kunci: Windows, GPU, kanvas 2D, frame tidak identik, lanjut render, d3d11

## Gejala
Di Windows, dua atau tiga frame pertama sesudah halaman render dibuka punya garis tokoh yang sedikit lain (rata-rata 0,7 sampai 0,85 dari 255). Render penuh selalu sama, tetapi render yang dilanjutkan atau sebagian bisa tampak meloncat.

## Penyebab
Dengan GPU menyala, Chromium menggambar kanvas 2D tokoh di GPU untuk beberapa frame, lalu pindah ke CPU setelah kanvasnya berulang kali dibaca. Linux tanpa GPU tidak mengalaminya, jadi tes di sana selalu lolos.

## Pencegahan
`tools/render.mjs` memakai `--disable-accelerated-2d-canvas`; ruang 3D tetap di GPU. Tes `test_twenty_single_frames_are_identical` dan `test_killed_then_resumed` sekarang juga dijalankan di Windows sebelum rilis.

## Asal
T-063
