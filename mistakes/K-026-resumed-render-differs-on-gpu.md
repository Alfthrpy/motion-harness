# K-026: render yang dilanjutkan sedikit berbeda di Windows
Status: dicegah
Kata kunci: Windows, GPU, tekstur, mipmap, frame tidak identik, lanjut render, d3d11

## Gejala
Di Windows, frame pertama sesudah halaman render dibuka punya garis tokoh yang sedikit lain (rata-rata 0,6 sampai 0,9 dari 255). Render penuh selalu sama dengan render penuh, tetapi render sebagian atau yang dilanjutkan bisa tampak meloncat.

## Penyebab
Hanya gambar pertama di tekstur tokoh yang berbeda. Dugaan yang cocok dengan hasil ukur: Direct3D membuat mipmap gambar pertama lewat jalur lain dari gambar berikutnya. Linux tidak mengalaminya, jadi tes di sana selalu lolos. Mematikan kanvas 2D di GPU sempat dicoba dan tidak berpengaruh.

## Pencegahan
`createSheet` di `engine/scene.js` mengunggah tekstur kosong dua kali sebelum frame pertama. Sesudahnya selisihnya nol. `test_twenty_single_frames_are_identical` dan `test_killed_then_resumed` sekarang juga dijalankan di Windows sebelum rilis.

## Asal
T-063
