# Cacat "Gorengan Terakhir" (episode-ember)

Draf 150 detik, ditulis dan disutradarai Muse Ember 1.1. `check` tata letak: 0 temuan. Daftar ini disusun dari 61 frame (satu per baris) dan 12 frame tambahan. Suara, tempo lucu, dan gerak antarframe **belum** dinilai. Cara mengulang: `video/episode-ember/arahan.json`, lalu `voice('create')` dan `preview()` pada detik yang disebut. Baris ditulis adegan.baris, dihitung dari 0.

## Status perbaikan, 2027-01-01
Dilihat dari 24 frame pratinjau episode yang sama, belum dari render ulang penuh.

| Status | Nomor |
|---|---|
| Diperbaiki, ada tesnya | H2, H4, B1, B2, T1 |
| Diperbaiki, baru dilihat di pratinjau | B3, B4, B5, T2, K2, K4, K6, K7, K8 |
| Pemeriksa lebih ketat | H1, K5, K9, B7 |
| **Belum tuntas** | K1 dan K3 (Bu Sari di titik `kasir` masih difoto dari balik meja, kepala Mbah Tun terpotong di kiri), C2 (bendanya ada, aksi mencabut belum) |
| Belum dikerjakan | H3, B6, C1, C3, C4, C5 |
| Diganti pendekatan | C6: pembaca menceritakan ulang; naskah episode ini ditinggalkan karena pemilik tidak bisa mengikutinya (K-019) |

## Urutan perbaikan yang disarankan
1. **H1, H2, K2, K3**: pemeriksa dan kamera. Satu perbaikan menutup banyak bidikan di semua video.
2. **B1, B2, B3, B4**: tangan dan benda.
3. **T1**: tokoh duduk berputar menembus sandaran.
4. **C1 sampai C4**: aksi cerita yang hilang. Cukup mengubah arahan setelah nomor 1 beres.

## Pemeriksa dan alur agen (akar dari banyak cacat lain)
| No | Tingkat | Gejala | Penyebab | Bukti | Arah perbaikan |
|---|---|---|---|---|---|
| H1 | A | `check` melaporkan 0, padahal daftar ini berisi puluhan | `stage/quality.py` `tata_letak` hanya melihat kepala tokoh. Benda, perabot, kepala orang lain yang terpotong, wajah terlalu kecil, dan tokoh yang tidak bicara tidak diperiksa | pasti | Render lembar kecil berisi nomor tokoh dan benda per piksel, lalu hitung bagian wajah pembicara yang benar-benar terlihat |
| H2 | A | Aksi penting hilang dari video akhir | Ember menghapus aksi supaya temuan hilang: `jalan` di 1.8 dan 2.9, serta `ambil ponsel` di 3.6. Saran pemeriksa waktu itu memang membolehkan "hapus aksinya" | pasti (arahan antarputaran dibandingkan) | Kalimat saran sudah diubah. Masih perlu: bandingkan arahan sebelum dan sesudah, lalu tolak aksi yang hilang tanpa pengganti |
| H3 | B | Ember tidak tahu gambarnya janggal | `tools/agent.py` dan `stage/agent.py` menyuruhnya mengandalkan `check`; frame tidak pernah dikirim, padahal modelnya menerima gambar | pasti | Kirim lembar frame sekali sebelum render, ukur apakah temuannya benar |
| H4 | C | Agen berputar memeriksa hal yang sama | Dulu `check` membaca rencana lama setelah arahan berubah | pasti, **sudah diperbaiki** (`_ensure_fresh` di `stage/tools.py`) | Selesai; ada tesnya |

## Kamera
| No | Tingkat | Di mana | Gejala | Penyebab | Bukti | Arah perbaikan |
|---|---|---|---|---|---|---|
| K1 | A | 0.0 (0,3-3,2), 0.5 (11,9-14,3), 2.4 (82,1-84,3), 4.3 (139,9-141,7) | Bu Sari difoto dari seberang meja: taplak memenuhi bawah gambar. Di 2.4 gelas dan di 4.3 kertas besar dan kabur di depan badannya | `terhalang` di `engine/camera.js` hanya mengenal tokoh dan `set.halang`; benda kecil tidak ikut. Meja hanya dihitung dengan bobot 0,5 sampai 0,8 | pasti | Masukkan benda ke penghalang; beri hukuman untuk perabot yang dekat kamera |
| K2 | A | 0.10 (23,4-26,0), 4.4 (142,0-143,6) | Papan coklat menutupi sepertiga kanan gambar dan pinggir kepala Mbah Tun | Kamera di (2,49; -2,0) berada di samping rak (x 0,77-1,87). `terhalang` hanya menguji garis ke tengah kepala, bukan ke tepi bingkai | pasti (dihitung) | Uji juga garis ke kiri dan kanan kepala serta tepi bingkai |
| K3 | B | 0.0, 0.5, 2.4, 4.3 (kiri); 0.17, 0.18 (kanan); 3.2, 3.5, 3.9 (kiri) | Kepala orang lain terpotong di tepi, kadang hanya telinga atau separuh wajah | Di `findAngle` hukumannya cuma 0,8, kalah oleh syarat lain | pasti | Naikkan hukuman, atau geser bingkai sedikit agar kepala itu masuk utuh atau keluar |
| K4 | A | 3.4 (111,4-113,6), 3.5 (sekitar 115, wajah Raka menempel di wajah Mbah Tun), 3.7 (118,1-119,9), 3.12 (129,4-131,2), juga 3.6 | Kepala Mbah Tun menutupi mulut dan sebagian wajah Raka saat Raka bicara | Tumpang kepala 18-21%. Ambang `wajah_tertutup` di `quality.py` baru berbunyi bila hampir setengah menutup, padahal wajah Raka menghadap sisi yang tertutup. Titik `tengah` dan `duduk_kursi` di dapur juga hanya berjarak 0,63 m | pasti | Hitung dari letak mata dan mulut, bukan lingkaran kepala; jauhkan kedua titik |
| K5 | A | 0.7 (16,9-17,9) | Ayu dan termos besar di depan, Raka yang sedang berpikir terselip di belakang | `dua` memilih sudut dari belakang etalase. Pemeriksa melewatkannya karena `wajah_tertutup` hanya berlaku untuk tokoh yang bicara | pasti | Periksa semua tokoh yang disebut di nama bidikan |
| K6 | B | 2.2 (76,6-79,0) wajah 8% lebar; 2.9 (94,2-97,1) 6%; 3.0 (99,2-102,1) 6%; 4.0 (131,5-133,9) 7% | Pembicara terlalu kecil untuk dibaca wajahnya di HP. Di 2.2 Raka juga membelakangi kamera saat kalimat lucunya | `lebar` memuat semua tokoh, jadi makin banyak orang makin jauh. Tidak ada pemeriksaan ukuran wajah. Temuan membelakangi hanya berlaku bila |putar| > 2,2 | pasti (diukur) | `lebar` cukup 1-1,5 detik untuk pembuka lalu potong ke pembicara; peringatan bila wajah pembicara < 10% |
| K7 | B | 0.11, 0.13, 0.14 (26,3-36,6), 1.0, 2.9, 4.5 | Punggung Raka di tengah gambar; di 4.5 ia seharusnya terlihat berpikir | Raka berdiri di `tengah`, di antara kamera dan lawan bicaranya. `dua` yang terlalu sempit jatuh ke `lebar`, yang hanya bergeser 48 derajat dari depan | pasti | Saat `dua` jatuh ke `lebar`, tokoh yang disebut wajib terlihat wajahnya |
| K8 | B | 0.4, 0.11-0.14, 2.3, 4.1, 4.2 | Bu Sari hampir selalu tertutup Ayu atau stoples | `kasir` dan `depan_etalase` di `set/warkop@1` punya x yang sama (1,451), segaris dengan kamera | pasti | Geser `depan_etalase` ke samping sekitar 0,5 m |
| K9 | C | Seluruh video; 14 dari 61 baris | `sedang_raka` berulang dengan sudut yang hampir sama, terasa bolak-balik | Ember memilih bidikan aman setelah ditegur; tidak ada peringatan pengulangan | dugaan | Hitung bidikan yang sama berurutan per adegan |

## Tangan dan benda
| No | Tingkat | Di mana | Gejala | Penyebab | Bukti | Arah perbaikan |
|---|---|---|---|---|---|---|
| B1 | A | 0.3 (8,4-9,7), 2.5 (84,6-85,7) | Raka menggaruk kepala dengan ponsel; ponselnya menempel di dahi | `garuk_kepala`, `pikir`, `tepuk_jidat`, dan `lambai` di `engine/motion.js` selalu memakai tangan kanan, tanpa melihat tangan itu memegang apa | pasti | Pakai tangan yang kosong; bila dua-duanya penuh, cukup kepala yang bergerak |
| B2 | A | 0.18 (45,8-46,6) | Gelas dan ponsel bertumpuk di satu titik di depan dagu | `beri` di `engine/scene.js:114` selalu memindah benda ke tangan kanan penerima, yang sudah memegang ponsel | pasti | Terima dengan tangan kosong; tolak di pemeriksa arahan bila keduanya penuh |
| B3 | A | 0.18, 1.3 (56,2-58,6) | Ponsel melayang di dagu tanpa tangan | Lengan sisi jauh digambar di belakang badan (`engine/body.js:202`), tetapi bendanya tetap digambar di depan (`engine/scene.js:108`) | dugaan kuat | Gambar tangan pemegang di depan badan, atau sembunyikan benda bersama lengannya |
| B4 | A | 4.3 (139,9-141,7), 4.7 (147,0-149,6) | Kertas berdiri tegak di meja dan menutupi mulut Mbah Tun di kalimat penutup | Kertas ada di `atas_meja` sejak awal adegan dan tidak pernah diambil. Semua benda digambar sebagai papan tegak; tidak ada bentuk rebah | pasti | Benda pipih (kertas, amplop, uang, buku) direbahkan saat di meja |
| B5 | B | 0.1, 0.8, 1.1, 1.5, 4.2 | "Mengetik" di HP terlihat seperti tangan menyilang di pinggang, layar HP di pinggul | `ketik` memakai pose papan ketik komputer | pasti | Aksi baru `ketik_hp`: HP setinggi dada, satu tangan memegang, jempol bergerak |
| B6 | B | 3.0 sampai 3.12 (99-131) | Mbah Tun memegang kertas antrean terus, termasuk saat HP yang dibahas | Tidak ada `taruh` setelah `ambil` | pasti | Ingatkan benda yang dipegang lebih dari beberapa baris tanpa dipakai |
| B7 | B | 0.17 (42,1-45,5) | Serah terima gelas nyaris tidak terlihat dan lengannya silang | Bidikan `dekat_ayu` memotong di dada, sedangkan gelas diserahkan di perut. Jaraknya 1,37 m, di bawah batas pemeriksa 1,5 m | pasti | Serah terima pakai `dua`; turunkan batas ke sekitar 1,1 m |

## Tokoh dan set
| No | Tingkat | Di mana | Gejala | Penyebab | Bukti | Arah perbaikan |
|---|---|---|---|---|---|---|
| T1 | A | 3.2 (105,4-107,9), 3.5 (113,9-116,9), 3.9 (122,6-124,6) | Sandaran kursi melintang di depan dada Mbah Tun | `nengok` di `engine/motion.js:80` memutar badan bila sasaran jauh di samping, walau tokohnya duduk. Badan berputar, kursinya tidak. Raka berdiri di belakang kursi | pasti | Saat duduk, hanya kepala dan sedikit bahu yang berputar; pindahkan titik lawan bicara ke depan kursi |
| T2 | B | Semua adegan | Jam dinding warkop dan kantor 4.50, dapur 5.30; ceritanya menjelang pukul 9 dan waktu adalah taruhannya | `pukul` ditulis tetap di denah set dan dipanggang ke model | pasti | Jarum jam jadi bagian terpisah, diatur lewat `adegan.jam` |

## Cerita
| No | Tingkat | Di mana | Gejala | Penyebab | Arah perbaikan |
|---|---|---|---|---|---|
| C1 | A | 3.4-3.7 (111-120) | HP Mbah, penyelamat cerita, tidak pernah dipegang; Raka mengetik di udara dan HP tetap di meja | Aksi `ambil ponsel` dihapus (H2) | Raka jalan ke meja, ambil, lalu `ketik_hp` dengan bidikan benda |
| C2 | A | 2.1-2.3 (73,8-81,8) | Raka mencabut router hanya lewat dialog; ia cuma mengangkat tangan | Benda `router` dan `kabel` tidak ada di `engine/props.js`, dan tidak ada aksi mencabut | Tambah bendanya; lampu warkop atau ikon WiFi ikut mati |
| C3 | A | 4.3-4.7 (139,9-149,6) | Gorengan terakhir, inti judulnya, tidak pernah sampai ke Mbah atau Raka dan tidak ada di gambar penutup | Bu Sari mengambil piring lalu tidak ada `beri`; kamera penutup mendekat ke wajah | Bu Sari memberikan piring; tutup dengan bidikan piring di antara keduanya |
| C4 | B | Seluruh video | Tidak ada tokoh yang berjalan sama sekali | `jalan` dihapus (H2) | Kembalikan: Raka pergi dari kantor, Bu Sari ke dapur |
| C5 | B | 1.9 ke 2.0, 4.0 | Raka tiba-tiba kembali di warkop; Dimas tiba-tiba ada di warkop | Tidak ada adegan atau kalimat penghubung | Bel pintu dan langkah masuk di awal adegan |
| C6 | C | 1.2, 3.9, 4.0 | "Meja sebelah presentasi" dan "yang antar makan berdua yang diantar" sulit dipahami sekali dengar | Dugaan: kalimat dipadatkan demi batas kata | Uji tiap kalimat: dibacakan sekali, pembaca diminta mengulang artinya |
