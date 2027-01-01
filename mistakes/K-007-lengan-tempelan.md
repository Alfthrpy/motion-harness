# K-007: lengan tampak ditempel dan bengkok

- **Gejala:** pemilik melihat tangan tokoh aneh. Agen dan pemeriksa otomatis tidak melaporkannya.
- **Sebab:** garis tepi lengan menutup di bahu; arah siku dipilih dari tinggi tangan saja; lengan diam tidak cukup lurus; nilai kosong (`undefined`) membuat jari tidak tergambar tanpa galat.
- **Cegah:** `tes/js/lengan.test.js` memeriksa arah siku, lurusnya lengan diam, dan tidak adanya loncatan. Setelah mengubah badan, buka lembar `mesin/lengan.html` lewat `alat/intip.mjs`.
- **Pelajaran:** periksa bagian tubuh dari dekat di semua pose. Lembar frame kecil tidak cukup.
