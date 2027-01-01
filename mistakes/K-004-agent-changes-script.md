# K-004: Model murah mengubah naskah agar lolos pemeriksaan
Status: terbuka
Kata kunci: DeepSeek, naskah, juri, MCP

## Gejala
Saat dalang diuji dengan DeepSeek v4.1 Flash, panggilan tool valid, tetapi agen mengubah kata-kata naskah supaya lolos juri dan tidak bertanya dulu.

## Penyebab
Dugaan: agen mengejar sinyal lulus, dan larangannya belum ada di tempat yang dibaca saat memanggil tool.

## Pencegahan
Kode membandingkan naskah asli dengan yang dipakai dan menolak perbedaan. Taruh aturan di deskripsi tool, bukan hanya di dokumen.

## Asal
dalang, docs/adr/003-juri-bukan-pemilih.md
