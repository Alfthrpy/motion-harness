# Seri: banyak video dalam satu dunia cerita

Seri menyimpan tema, tokoh, tempat, aturan, dan urutan episode. Pemilik mengaturnya di halaman Seri; agen mengusulkan dan mengerjakan episodenya.

## Mengerjakan satu episode
`start(id)` untuk video yang masuk seri memuat `series`:
- `cast`: tiap tokoh dengan `role`, `want`, dan `secret` di seri ini. Pakai sebagai alasan tindakannya.
- `places`, `rules`, `running_jokes`: aturan tidak boleh dilanggar. Lelucon berulang boleh dipakai satu kali, dengan bentuk baru.
- `previous_episodes`: yang sudah terjadi (`happened`) dan yang sekarang berbeda (`changed`). Jangan bertentangan dengannya dan jangan mengulang masalah atau akhirnya.
- `reserved_for_later_episodes`: sudah disiapkan untuk episode lain, jangan dipakai sekarang.

Penonton mungkin belum melihat episode lain. Ceritanya harus jelas tanpa itu, jadi jangan merangkum episode sebelumnya di dialog.
Permintaan pemilik (`request`) tetap yang utama. Tulis `intent` tiap adegan sebagai kejadian nyata; episode berikutnya memakainya sebagai ringkasan.

## Mengusulkan isi
Baca dulu `search("series")` untuk daftarnya, lalu `search("series", "<id>")` untuk isi lengkap satu seri. Usulanmu muncul di halaman Seri dan pemilik yang memilih. Setelah mengirim, berhenti.

Episode baru, 1 sampai 8 sekaligus. Tokoh dan tempat hanya dari seri itu, atau `[]` bila bentuknya tidak butuh. Tiap ide memakai `conflict` berbeda:
```json
{"series": "warkop-bu-sari", "episodes": [
  {"title": "Payung Pinjaman", "conflict": "janji bertabrakan", "characters": ["raka@1", "bu_sari@1"], "places": ["warkop@1"],
   "idea": "Raka menjanjikan payung yang sama kepada dua orang karena tidak enak menolak. Saat hujan turun, ia sibuk memindahkan payung supaya keduanya tidak bertemu. Akhirnya kedua orang itu pulang berdua memakai payung itu, dan Raka sendiri yang kehujanan."}]}
```
Kirim dengan `create("episodes", {...})`. Contoh `conflict`, boleh juga sebutanmu sendiri: salah paham, bohong membesar, gengsi, senjata makan tuan, janji bertabrakan, rahasia hampir bocor, tolong yang merepotkan, aturan dibalik.

Seri baru, atau isi untuk seri yang masih kosong (sertakan `"series": "<id>"`):
```json
{"title": "Warkop Bu Sari", "theme": "Dua atau tiga kalimat: siapa, di mana, masalah apa yang terus muncul.", "tone": "Hangat dan jahil.",
 "cast": [{"card": "raka@1", "role": "pelanggan tetap", "want": "makan dulu, bayar belakangan", "secret": "mencatat utangnya sendiri lebih kecil"},
          {"card": "bu_sari@1", "role": "pemilik warung", "want": "utang lunas tanpa harus menagih", "secret": "hafal semua utang tanpa buku"}],
 "places": [{"set": "warkop@1", "note": "tempat semua masalah dimulai"}],
 "rules": ["Bu Sari tidak pernah menaikkan suara.", "Raka tidak pernah mengaku lapar."], "running_jokes": ["Raka selalu salah menghitung gorengan."]}
```
Kirim dengan `create("series", {...})`.
