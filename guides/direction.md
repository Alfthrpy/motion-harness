# Menulis arahan

Arahan adalah satu JSON. Kamu menulis siapa, apa, dan pada kata apa. Detik dihitung mesin dari suara.

```json
{"judul": "Bayar Besok", "set": "warkop@1", "suasana": "sore", "musik": "lucu",
 "tokoh": ["raka@1", "bu_sari@1"],
 "adegan": [{
   "niat": "Raka mau kopi gratis lagi, Bu Sari sudah hafal",
   "posisi": {"raka": "pintu_masuk", "bu_sari": "kasir"},
   "emosi": {"raka": "senang", "bu_sari": "datar"},
   "benda": {"kopi": {"jenis": "gelas", "di": "atas_etalase"}},
   "baris": [
     {"diam": 1.5, "kamera": "lebar", "aksi": [{"siapa": "raka", "lakukan": "jalan", "ke": "depan_etalase"}]},
     {"tokoh": "raka", "teks": "Bu Sari, kopi satu.", "emosi": "senang", "kamera": "sedang_raka", "aksi": [{"lakukan": "lambai", "pada_kata": "Bu"}]},
     {"tokoh": "bu_sari", "teks": "Kopi, atau utang?", "emosi": "curiga", "kamera": "dekat_bu_sari", "tekan": ["utang"],
      "aksi": [{"siapa": "raka", "lakukan": "emosi", "jadi": "gugup", "sesudah_kata": "utang"}]}
   ]}]}
```

## Urutan kerja
1. `search("set")`, `search("tokoh")`, `search("aksi")`, `search("kamera")`. Pakai nama persis dari jawabannya.
2. Tulis arahan, kirim dengan `write_direction`. Perbaiki semua galat sekaligus.
3. Memperbaiki satu baris: `write_direction(id, {baris baru}, line="0.2")`. Arahan yang tersimpan terlihat lewat `start(id)`.
4. `voice("create")`, lalu `preview`, lalu `render("draf")`, lalu `check`.
5. Pemilik meninjau di tengah jalan. Ikuti `langkah_berikutnya`: `submit(id, stage)` lalu berhenti. Bila `start(id)` memuat `catatan_pemilik`, ubah hanya baris itu, lalu `answer_note(id, no, answer)` untuk tiap nomor.

## Isi satu baris
| Kunci | Isi |
|---|---|
| `tokoh`, `teks` | siapa bicara dan kalimatnya |
| `diam` | detik tanpa kata; pengganti `teks` |
| `emosi`, `tempo`, `kepada` | berlaku mulai baris ini |
| `tekan` | kata yang ditekan dalam kalimat ini |
| `kamera`, `gerak_kamera` | misalnya `dekat_raka`, `dorong` |
| `aksi` | daftar; `siapa` kosong berarti pembicara |
| `bunyi` | daftar objek: `[{"nama": "jeng", "tunda": 0.5}]`, bukan daftar nama |
| `musik` | daftar perintah: `[{"lakukan": "henti", "sebelum_kata": "utang"}]` |
| `kartu` | layar ponsel atau kartu penutup, lihat di bawah |
| `jeda` | detik hening setelah baris |

Waktu aksi: `pada_kata`, `sebelum_kata`, `sesudah_kata`, atau `tunda` (detik dari awal baris). Kata kedua yang sama ditulis `"pulang#2"`.

## Musik
- `"musik"` di atas berlaku untuk seluruh video; di dalam satu adegan berlaku mulai adegan itu. Isinya suasana (`lucu`, `santai`, `riang`, `tegang`, `sedih`, `haru`, `misteri`), nama lagu dari `search("musik")`, atau `tanpa`.
- Di satu baris: `henti`, `masuk` (boleh ditambah `"lagu": "haru"`), `naik`, `turun`. Waktunya sama dengan aksi.
- Pakai `henti` tepat sebelum kalimat paling lucu atau paling penting, lalu `masuk` sesudahnya. Cukup satu kali per video.

## Kartu: menunjukkan produk
```json
"kartu": [{"jenis": "ponsel", "pada_kata": "webnya", "merek": "...", "logo": "assets/brands/.../logo.svg", "alamat": "...", "label": "Judul", "ketik": "...", "tombol": "Buat"}]
```
- `ponsel`: layar naik dari bawah dan `ketik` terketik. Di baris berikutnya tulis `{"jenis": "ponsel", "hasil": ["BAB I", "..."]}` untuk menampilkan hasilnya; kartu yang bersambung menjadi satu.
- `penutup`: layar penuh dengan `merek`, `teks` (daftar baris; `*kata*` diberi stabilo), `gambar`, `alamat`, `catatan`.
- Warna: `warna`, `sorot`. Tampil sampai baris selesai, atau selama `lama` detik.
- Promosi: pakai hanya klaim yang ada di situs atau dokumen produknya. Jangan mengarang harga, angka, atau testimoni.

## Yang sering salah
- `suasana` hanya `pagi`, `sore`, `tegang`, `malam`. Siang memakai `pagi`. Untuk emosi santai pakai `netral` atau `tenang`.
- Menoleh ke lawan bicara, berkedip, mulut, dan langkah kaki sudah otomatis. Jangan ditulis.
- `"jam": "08:40"` di arahan atau di satu adegan mengatur jam dinding. Isi bila waktu penting bagi cerita.
- Gerak satu tangan dan benda yang diterima otomatis memakai tangan yang kosong. Tokoh tidak bisa memegang tiga benda: `taruh` dulu.
- Aksi `jalan`, `ambil`, `taruh`, dan `beri` tidak boleh hilang saat memperbaiki temuan. Perbaiki posisinya. Bila terpaksa dibuang, sertakan `"buang_aksi": "alasan"`.
- Makanan: taruh `{"jenis": "gorengan"}` dan `{"jenis": "piring_kosong"}` di titik yang sama, lalu `ambil` dan `makan` gorengannya dengan jeda sekitar 2,2 detik. Piringnya otomatis tinggal kosong.
- `ambil` dulu baru `beri` atau `taruh`. Tokoh hanya meraih benda dalam jarak sekitar 1 m; bila jauh, `{"lakukan": "jalan", "ke": "gelas"}` atau `"ke": "atas_meja"` di baris sebelumnya. Benda yang sudah dibawa sejak awal ditulis `"ponsel": {"jenis": "ponsel", "dipegang": "raka"}`.
- Dua tokoh tidak boleh berdiri di titik yang sama, termasuk tujuan `jalan`.
- Tokoh harus punya `posisi` sebelum bicara.
- Naskah pemilik tidak boleh diubah satu kata pun. Jangan menyalinnya: tulis `{"naskah": 12, "emosi": "...", "kamera": "..."}` dan kalimat nomor 12 diisi sendiri.
