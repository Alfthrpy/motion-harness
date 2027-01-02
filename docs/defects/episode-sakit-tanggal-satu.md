# Cacat dua percobaan drama (T-059)

Permintaan: "Anak kos pura-pura sakit supaya tidak ditagih uang sewa", sekitar 60 detik, dibuat penuh oleh Muse Ember 1.1 dengan mata menyala. **Percobaan pertama tidak menghasilkan video:** 40 langkah habis, Rp1.052. Sebab dibaca dari `agent.jsonl` dan `direction.json`.

| No | Gejala | Penyebab | Bukti | Perbaikan | Status |
|---|---|---|---|---|---|
| D1 | Tokoh yang pura-pura sakit berdiri menembus kasur | Mesin tidak punya pose berbaring; titik `on_top_of` kasur diam-diam jadi titik berdiri di lantai | pasti | Titik dan aksi `lie`; duduk di tepi kasur; titik berdiri di atas benda ditolak dengan saran | selesai, ada tesnya |
| D2 | 15 dari 40 langkah habis untuk mengejar satu serah terima uang | Agen diminta mengatur jarak: jalan dulu, di baris sebelumnya, tanpa menabrak. Itu urusan mesin | pasti | Sebelum `take`, `put`, dan `give`, tokoh berjalan sendiri bila waktunya cukup | selesai, ada tesnya |
| D3 | 24 kali `search` dan 5 kali `guide` sebelum menulis | Bahan diambil sepotong-sepotong, padahal selalu dibutuhkan | pasti | Panduan dan daftar bahan diberikan sekali di awal | selesai |
| D4 | `create` set dipanggil 5 kali berturut-turut, sekitar Rp105 | Alat kembali tiap 50 detik; menanya ulang lewat LLM mengirim seluruh percakapan | pasti | Agen menunggu sampai set jadi | selesai |
| D5 | `voice` lalu `check` selalu dua langkah | Dua alat untuk satu kebiasaan | pasti | Hasil `check` ikut di jawaban `voice` | selesai |
| D6 | Naskahnya hanya orang berdiri dan bicara; Raka `nervous` di hampir semua kalimat; berkata "uangnya saya ambilkan" tanpa mengambil | Catatan cerita tidak menghitung perbuatan dan emosi | pasti | Catatan baru: perbuatan per kalimat, emosi yang diam, janji tanpa perbuatan, gerak berulang. Panduan cerita ditambah | selesai, ada tesnya |
| D7 | Celemek Bu Sari terlihat seperti kertas menempel | Digambar sebagai kotak polos | pasti | Diberi tali, pinggang, dan saku | selesai |
| D8 | Bidikan `"medium"` tanpa nama ditolak | Nama tokoh wajib | pasti | Ukuran saja berarti pembicara | selesai, ada tesnya |
| D9 | Mata mempersoalkan tangan yang sesaat keluar bingkai, agen bolak-balik memperbaikinya | Prompt mata tidak membedakan gerak dan benda terpotong | pasti | Dikecualikan, kecuali tangan memegang benda | selesai |
| D11 | `check` menyebut puncak suara 2,5 dB dan menyuruh merekam ulang; hasilnya akan sama terus | Penyandi AAC ffmpeg kadang menulis bunyi klik keras yang tidak ada di sumber (1 dari 14 rekaman) | pasti (sumber -1,3 dB, hasil 2,5 dB; tanpa TNS -1,3 dB) | TNS dimatikan, 256 kbps; sarannya diubah | selesai |
| D12 | Cerita kantor: serah terima piring dibuang agen karena "selalu terlalu jauh" | Jalan ke tokoh berhenti di garis lurus, walau di tengah meja | pasti | Tokoh memutari perabot sampai cukup dekat | selesai, ada tesnya |
| D13 | `prop_kotak` memperlihatkan punggung tokoh dari jarak sangat dekat | Bidikan benda selalu dari depan, tanpa melihat siapa yang menghalangi | pasti | Mencari sudut yang bebas dari tokoh dan perabot | selesai, dilihat di gambar |
| D14 | Kotak, piring, dan ponsel bertumpuk dan saling menembus | Semua benda di satu titik digambar di koordinat yang sama | pasti | Dijejerkan di atas meja; piring tetap di bawah makanannya | selesai, ada tesnya |
| D15 | Cerita kue tanpa kue; sakit gigi memakai pose berpikir | Benda dan gerak belum ada | pasti | Benda `kue`, aksi `hold` (pipi, dahi, perut, dada) | selesai |
| D16 | Agen menulis `bahu_dimas_raka` dan ditolak | Saran pemeriksa masih memakai nama bidikan dan kunci sebelum diganti ke bahasa Inggris | pasti | Semua saran memakai nama yang berlaku | selesai, ada tesnya |
| D17 | `take` lalu `give` di baris yang sama terjadi pada detik yang sama | Perbuatan tanpa waktu semuanya jatuh di awal baris | pasti | Perbuatan satu orang berurutan, tangan keluar sedikit setelah kalimat mulai | selesai, ada tesnya |
| D18 | Bidikan dua orang separuhnya langit-langit dan lantai | Jarak tepi terlalu longgar untuk gambar tegak | pasti | Dirapatkan; tes kamera semua set lulus | selesai |
| D19 | Biaya per langkah naik dari Rp12 ke Rp37 | Panduan dan jawaban lama dikirim ulang di setiap langkah | pasti | Panduan dilepas setelah draf bersuara, jawaban lama dipotong | selesai, ada tesnya; hematnya belum diukur di episode utuh |
| D20 | `render` melaporkan gagal tanpa sebab, padahal belum mulai | Catatan pekerjaan yang mati di versi video sebelumnya dianggap jawaban untuk versi sekarang | pasti | Pekerjaan yang lebih tua dari rencana sekarang diabaikan | selesai, ada tesnya |
| D21 | Tangan yang memegang perut melayang di depan badan bila dilihat dari samping | Jarak tangan ke depan hanya dilihat dari arah depan | pasti | Tangan menempel di badan, bungkuknya dikurangi | selesai, ada tesnya, dilihat dari dua arah |
| D22 | Tangan Dimas terlipat dari kalimat keempat sampai akhir sambil memegang ponsel yang hampir tidak dipakai cerita | Pose seperti `fold_arms` bertahan sampai ada gerak tangan lain, dan penulis tidak diingatkan | pasti | Pose dilepas sendiri setelah beberapa kalimat, atau catatan cerita menyebut pose yang tertinggal | **belum** |
| D10 | Tidak ada sentuhan: pegang dahi, tepuk bahu, salaman | Aksinya belum ada | pasti | Aksi `touch` antartokoh | **belum** |
