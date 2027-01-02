---
id: T-062
judul: Sutradara bertahap yang selalu selesai
milestone: M5
spec: SPEC-025
butuh: T-061
status: tinjau
---
# T-062: Sutradara bertahap yang selalu selesai

Spec: [SPEC-025 Sutradara bertahap](../../specs/M5-director/SPEC-025-director.md)

## Kriteria selesai
- [x] Jawaban model dikunci skema; penyedia tanpa skema tetap jalan
- [x] Dunia disimulasikan: pegangan, keluar masuk, jalan, tangan, titik bentrok
- [x] Bidikan dan posisi dicari dengan mengukur, hasil terbaik disimpan
- [x] Mata dibatasi dua putaran, lalu selalu render dan serah
- [x] Agen bebas ikut menyelesaikan render saat langkahnya habis
- [x] Dibandingkan dengan cara lama memakai naskah yang sama
- [x] Satu episode dari ide sampai video tanpa campur tangan pada isinya
- [ ] **[pemilik]** Gerak, posisi, dan kameranya masuk akal

## Bukti
- Tes: `tests/py/test_blocking.py`, `tests/py/test_director.py`, tambahan di `test_eyes.py`, `test_review.py`, `test_direction.py`, dan `tests/js/render.test.js`.
- Perbandingan (hasil ukur sendiri, 2 Januari 2027, muse-ember-1-1, naskah buatan sendiri, tanpa mata). "Cara lama" adalah agen bebas 40 langkah, dihentikan saat pertama kali meminta render. Keduanya diukur dengan mesin yang sudah diperbaiki.

| Naskah | Cara | Panggilan | Detik | Biaya | Hasil | Bobot cacat |
|---|---|---|---|---|---|---|
| kunci ronda | lama | 35 | 425 | Rp1.079 | sampai render | 8 |
| kunci ronda | bertahap | 2 | 85 | Rp65 | sampai render | 0 |
| gorengan | lama | 40 | 558 | Rp1.681 | langkah habis, tanpa video | 5 |
| gorengan | bertahap | 2 | 64 | Rp64 | sampai render | 0 |

  Dua naskah terlalu sedikit untuk angka rata-rata. Keduanya juga dipakai saat menyetel, jadi angka 0 itu batas atas yang baik, bukan janji. Bobot 0 untuk cara bertahap memakai jawaban model yang sama, diukur ulang sesudah perbaikan terakhir.
- Dari ide saja, cerita baru yang tidak dipakai menyetel: pura-pura sakit (5 panggilan, Rp119, 0 temuan pada putaran ukur kedua). Dua adegan di dua tempat: mula-mula sisa 4 temuan, sesudah perbaikan sisa 1.
- Episode utuh `sakit-dadakan`: `stage agent` dua kali, dengan persetujuan cerita di antaranya tanpa perubahan. 7 panggilan, Rp141, draf 57,5 detik, 0 temuan terukur.
- Akar posisi yang salah ternyata di mesin, lihat [K-024](../../mistakes/K-024-people-built-one-by-one.md). Alasan agen lama kehabisan langkah ada di [K-025](../../mistakes/K-025-world-state-left-to-the-model.md).

## Batas yang diketahui
- Dua orang yang sama-sama duduk menghasilkan episode yang minim gerak; penulis belum didorong memberi perbuatan.
- Satu benda tiap jenis per adegan. "Dua piring" dimainkan sebagai satu piring.
- Tes sesudah perubahan terakhir: Python 352 dan JS 97 lolos.
