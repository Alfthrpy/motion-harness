# Episode tiga: satu menit

## Posisi sekarang
- Tiket: T-048 (ruang penulis)
- Terakhir berhasil: naskah `video/episode-tiga/naskah.txt`, 60 detik dengan suara dalang
- Sedang dicoba: final 1080p selesai dan dikirim, menunggu penilaian pemilik
- Langkah berikutnya: cacat yang tersisa di `docs/defects/episode-ember.md` (K1, K3, H3, B6, C2)

## Catatan
- Permintaan pemilik: Ember membuat lagi, semenit, ceritanya jangan flop.
- Ember membuat 20 premis lewat `tools/premise.py`. Juri Ember paling tinggi memberi 10,5 dari 20; hampir semua akhirnya tertebak.
- Dipilih nomor 2 (pura-pura budek). Agen pengembang mengubah akhirnya: bonusnya jebakan, lalu bos memakai akal yang sama.
- Ember menulis 10 versi. Strukturnya jalan, plesetannya banyak yang tidak mirip bunyinya dan kalimat penutupnya datar. Naskah akhir disunting agen pengembang dari versi-versi itu; penutup mengulang persis kalimat Raka di awal.
- Kesimpulan sementara: Ember cukup untuk ide mentah dan penyutradaraan awal, belum cukup untuk pukulan lucu.
- Ember menyutradarai sampai pemeriksa bersih. Dipoles sesudahnya: bos berdiri di pintu dan mendengar rencana Raka, keluar lewat pintu di akhir, bidikan dan gerak ditambah.
- `characters/ayu@3`: rambut sebahu; `ayu@2` terbaca sebagai laki-laki berambut cepak.
- Rangkaian gerak bebas memakai tangan yang memegang tas sehingga tas menutup wajah. `pindahTangan` di `engine/props.js` mencerminkannya ke tangan kosong; `tangan` di aksi memaksa sisi.
- Temuan yang dibiarkan: wajah Dimas kecil pada 10,5 sampai 12,6 detik, karena ia sedang berjalan masuk.
- Ayu dirombak di `characters/ayu@3`. Penyebab aslinya: mesin wajah tidak punya ciri perempuan, jadi mengganti rambut saja tidak cukup. Ditambah bulu mata, bibir, rona pipi, dan anting (SPEC-004).

## Keputusan pemilik
- Draf: "lumayan lucu lah", tetapi Ayu tidak terlihat perempuan. Ayu baru belum dinilai.
- Ayu pertama: "jangan terlalu menor". Bibir sewarna kulit, rona dan bulu mata dikurangi, anting jadi butir kecil.
