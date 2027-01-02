# Cacat episode empat (penuh oleh Ember) dan sebabnya

Penilaian pemilik: "masih jelek, naskahnya gaje, positioning jelek, animasi juga kurang". N1, N2, N4, N5, P1 sampai P4, dan A1 sampai A3 sudah diperbaiki lewat mesin gerak dan `tools/crew.py` (T-050). N3 diperbaiki: kalimat pendek baru dihukum bila separah episode-dua. Semua angka hasil ukur sendiri.

## Naskah
| No | Sebab | Bukti |
|---|---|---|
| N1 | Tokoh kunci premis hilang. Puncak ceritanya "pelanggan asli datang", tetapi daftar tokoh premis hanya berisi dua orang dan penulis dilarang memakai tokoh lain. Tidak ada yang memeriksa | `premise-episode-empat.json` nomor 0; naskah akhir tanpa pelanggan |
| N2 | Tidak ada ambang lulus. Premis terbaik hanya 9,0 dari 20 (logis 4 dari 10), naskah terpilih bernilai 32,5 padahal target di bawah 6, tetap lanjut | `premise.py` dan `script.py` selalu mengambil yang terbaik dari yang ada |
| N3 | Nilai menghukum kalimat pendek. Perbaikan K-019 berlebihan: naskah `episode-tiga` yang disukai pemilik justru terkena hukuman, `episode-empat` tidak | `score()`, lihat angka di log |
| N4 | Pembaca uji mencari lubang logika, tidak menilai lucu, wajar, atau maju. Diminta menilai itu, Ember membedakan dengan tegas: episode empat 3/3/2, episode dua dan tiga 5 sampai 9, sama di tiga urutan | uji buta 3 naskah; baru 3 naskah, jadi petunjuk, belum bukti kuat |
| N5 | Aturan penulis terlalu menyetir. Premis yang sama dengan perintah satu kalimat menghasilkan dialog yang lebih wajar dan memunculkan pelanggan aslinya sendiri | uji perintah polos, satu kali |

## Posisi
| No | Sebab | Bukti |
|---|---|---|
| P1 | Jarak antartokoh tidak diperiksa kecuali kepala sudah saling menembus | median 0,66 m; 50% waktu di bawah 0,75 m. `episode-dua`: 2,1 m dan 4% |
| P2 | Set tidak punya titik berdiri untuk melayani orang yang duduk. Di 5 dari 8 set yang dicek ada meja yang tidak terjangkau dari titik berdiri mana pun | warkop, kantor, ruang tamu, pos ronda, taman |
| P3 | `createFoothold` yang baru memperbolehkan 0,6 m dari orang lain. Terlalu dekat untuk kepala sebesar ini | `engine/route.js` |
| P4 | Ember tidak melihat gambar, hanya daftar temuan. Ia membuang aksi jalan dan menaruh kopi di meja sejak awal agar temuan hilang | `dibuang.jsonl`; sama dengan H3 |

## Animasi
| No | Sebab | Bukti |
|---|---|---|
| A1 | Mesin terlalu diam bila tidak disuruh. Tangan pembicara nyaris tidak bergerak 63 sampai 66% waktu di ketiga episode, termasuk yang dipoles | `laporan.json`, ambang 6% lebar layar per detik |
| A2 | Ember tidak memberi reaksi pendengar sama sekali: 0 aksi saat orang lain bicara. `episode-dua`: 31 | `direction.json` |
| A3 | Aksinya itu-itu saja: 9 dari 33 hanya angguk atau geleng | `direction.json` |
| A4 | Pemeriksa tidak punya ukuran kurang gerak atau kurang reaksi, jadi video datar dinyatakan bersih | `stage/quality.py` |

## Urutan perbaikan yang diusulkan
1. N1, N2, N4, N3, N5: premis dan naskah lemah ditolak, lalu ditulis ulang.
2. A1, A2, A4: gerak bicara dan reaksi pendengar otomatis dari mesin.
3. P1, P3, P2: jarak sehat dijaga mesin, titik melayani ditambah di set.
4. P4: Ember melihat lembar gambar sebelum render.
