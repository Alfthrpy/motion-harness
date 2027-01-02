---
id: SPEC-025
judul: Sutradara bertahap
milestone: M5
status: draf
---
# SPEC-025: Sutradara bertahap

Naskah drama menjadi video jadi dengan jumlah panggilan LLM yang terbatas. Model murah memutuskan **makna**; kode mengurus **ruang, tangan, dan kamera** dengan mencoba lalu mengukur di mesin yang sama dengan render.

## Siapa memutuskan apa
| Diputuskan model | Diputuskan kode |
|---|---|
| siapa melakukan apa pada baris mana, tempat mulai yang masuk akal, benda yang ada | siapa memegang apa, jalan yang tertinggal, tangan mana, titik yang bentrok, kapan boleh keluar |
| perasaan, gerak, kata yang ditekan, siapa yang dilihat penonton, momen puncak | ukuran bidikan, urutan bidikan, waktu, jeda, baris reaksi |

## Aturan
- Jawaban model dikunci skema JSON: nama emosi, tokoh, benda, titik, dan kata dalam kalimat hanya bisa dipilih dari yang ada. Penyedia tanpa skema mendapat skemanya di dalam pesan, lalu jawabannya dirapikan kode.
- **Dunia dicatat.** Kode memainkan naskah baris demi baris: posisi, pegangan, duduk, dan siapa yang hadir. Aksi yang mustahil diperbaiki atau dilewati, dan dicatat di `director.json` (`repairs`).
- **Mencoba, bukan menebak.** Bidikan dan posisi dipilih, diukur pemeriksa, lalu yang bermasalah diberi hukuman dan dipilih ulang. Hasil terbaik yang disimpan, bukan yang terakhir.
- **Mata menjawab pertanyaan tertutup** dan paling banyak dua putaran. Keluhan hanya memicu bidikan lain atau akting baris itu. Perubahan yang menambah cacat terukur dibatalkan.
- **Selalu selesai.** Setelah batas putaran, video dirender dan diserahkan beserta sisa temuannya. Berhenti hanya untuk peninjauan pemilik, batas biaya, atau galat nyata.
- Hasilnya `direction.json` biasa. Pemilik dan agen bebas mengubah apa pun sesudahnya; arahan yang sudah diubah orang tidak ditimpa.
- Yang bukan drama bertokoh, yang butuh bahan baru, dan catatan pemilik dikerjakan agen bebas (SPEC-010). Agen itu juga menyelesaikan render sendiri bila langkahnya habis.

## Bukti selesai
- Tes: tiap pelanggaran dunia yang pernah terjadi punya kasusnya.
- Perbandingan sebelum dan sesudah memakai naskah yang sama, tidak dari `docs/testing/30-stories.md`.
- Satu episode dari naskah sampai video tanpa campur tangan.
