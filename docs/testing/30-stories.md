# 30 cerita uji
Dikunci 2027-01-01, sebelum dipakai. Jangan diubah; tambahan ditulis sebagai daftar baru (SPEC-013). Cerita ini tidak boleh dipakai untuk menyetel harness.

| # | Jenis | Ide |
|---|---|---|
| 1 | kantor | Seluruh kantor pura-pura sibuk saat bos lewat, ternyata bosnya juga |
| 2 | kantor | Wawancara kerja, pelamarnya lebih tahu perusahaan daripada pewawancara |
| 3 | kantor | Printer hanya mau bekerja bila dipuji |
| 4 | pasar | Penjual jujur sampai dagangannya tidak laku |
| 5 | pasar | Dua penjual perang harga sampai saling membeli dagangan |
| 6 | pasar | Anak mencari uang kembalian seribu yang jatuh ke selokan |
| 7 | keluarga | Anak pulang membawa rapor dan menyiapkan pidato pembelaan |
| 8 | keluarga | Nenek memakai bahasa gaul dari cucunya di arisan |
| 9 | keluarga | Adik dan kakak berebut kamar dengan surat perjanjian |
| 10 | sekolah | Guru pengganti yang ternyata salah kelas |
| 11 | sekolah | Murid menyontek dari orang yang juga menyontek darinya |
| 12 | sekolah | Jam istirahat lima menit dipakai lima menit untuk membuka bekal |
| 13 | horor ringan | Ketukan pintu tengah malam, tidak ada orang, ada paket |
| 14 | horor ringan | Lampu taman berkedip membentuk pesan |
| 15 | horor ringan | Penjaga malam mendengar langkahnya sendiri terlambat satu detik |
| 16 | kejar-kejaran | Mengejar angkot yang ternyata berhenti menunggunya |
| 17 | kejar-kejaran | Ayam kabur dari gerobak, seluruh gang ikut mengejar |
| 18 | sejarah | Juru ketik proklamasi salah ketik satu huruf (tokoh rekaan) |
| 19 | sejarah | Penjaga candi menjelaskan relief yang isinya mirip gosip zaman sekarang |
| 20 | fiksi ilmiah | Robot pembersih kapal menolak membersihkan satu noda |
| 21 | fiksi ilmiah | Pesan dari masa depan hanya berisi daftar belanja |
| 22 | fiksi ilmiah | Awak kapal menemukan planet yang penuh antrean |
| 23 | penjelasan data | Ke mana uang jajan seminggu habis, digambar sebagai batang yang tumbuh |
| 24 | penjelasan data | Mengapa antrean sebelah selalu tampak lebih cepat |
| 25 | dongeng | Kancil modern mencoba menipu buaya lewat pesan singkat, diceritakan oleh nenek |
| 26 | dongeng | Putri yang hanya tertidur bila ceritanya membosankan |
| 27 | iklan | Warung kopi kecil, tanpa klaim berlebihan, 20 detik |
| 28 | iklan | Payung lipat, seluruh cerita di tengah hujan |
| 29 | tanpa dialog | Dua orang berebut satu bangku taman tanpa bicara |
| 30 | ramai tokoh | Foto kelas yang tidak pernah siap, minimal 6 tokoh |

## Aturan menang (dikunci)
1. Model, versi harness, dan batas langkah sama untuk semua cerita. Setiap cerita dijalankan **sekali** dengan `tools/agent.py`; gagal dihitung gagal.
2. Jadi MP4 tanpa bantuan: minimal 27 dari 30.
3. Layak tayang menurut pemilik: minimal 24 dari 30, dinilai lewat `tools/rate.py single` tanpa mengetahui jumlah percobaan dan biaya.
4. Tokoh dikenali sebagai orang yang sama: 30 dari 30.
5. Dialog berubah dari naskah: 0. Ide 1 sampai 5 diberikan sebagai naskah lengkap dari pemilik.
6. Biaya dan waktu setiap cerita dilaporkan, termasuk yang gagal.
