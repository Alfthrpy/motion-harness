# Menulis arahan

Arahan adalah satu JSON. Contoh di bawah hanya satu bentuk, yaitu dialog; tanpa tokoh, dengan narator, atau tanpa ruangan ada di `guide("free")`. Kamu menulis siapa, apa, dan pada kata apa. Detik dihitung mesin dari suara.

```json
{"title": "Bayar Besok", "set": "warkop@1", "mood": "evening", "music": "funny",
 "characters": ["raka@1", "bu_sari@1"],
 "scenes": [{
   "intent": "Raka mau kopi gratis lagi, Bu Sari sudah hafal",
   "positions": {"raka": "entrance", "bu_sari": "cashier"},
   "emotion": {"raka": "happy", "bu_sari": "flat"},
   "props": {"kopi": {"kind": "gelas", "at": "on_display_case"}},
   "lines": [
     {"pause": 1.5, "camera": "wide", "actions": [{"who": "raka", "do": "walk", "to": "front_of_display_case"}]},
     {"character": "raka", "text": "Bu Sari, kopi satu.", "emotion": "happy", "camera": "medium_raka", "actions": [{"do": "wave", "on_word": "Bu"}]},
     {"character": "bu_sari", "text": "Kopi, atau utang?", "emotion": "suspicious", "camera": "close_bu_sari", "stress": ["utang"],
      "actions": [{"who": "raka", "do": "emotion", "become": "nervous", "after_word": "utang"}]}
   ]}]}
```

## Urutan kerja
1. `search("set")`, `search("characters")`, `search("actions")`, `search("camera")`. Pakai nama persis dari jawabannya.
2. Tulis arahan, kirim dengan `write_direction`. Perbaiki semua galat sekaligus.
3. Memperbaiki satu baris: `write_direction(id, {baris baru}, line="0.2")`. Arahan yang tersimpan terlihat lewat `start(id)`.
4. `voice("create")`, `check` sampai bersih, lihat hasilnya (`look` atau `preview`, bila ada), lalu `render("draft")`.
5. Pemilik meninjau di tengah jalan. Ikuti `next_step`: `submit(id, stage)` lalu berhenti. Bila `start(id)` memuat `owner_notes`, ubah hanya baris itu, lalu `answer_note(id, no, answer)` untuk tiap nomor.

## Isi satu baris
| Kunci | Isi |
|---|---|
| `character`, `text` | siapa bicara dan kalimatnya |
| `pause` | detik tanpa kata; pengganti `text` |
| `emotion`, `tempo`, `addressee` | berlaku mulai baris ini |
| `stress` | kata yang ditekan dalam kalimat ini |
| `camera`, `camera_move` | misalnya `close_raka`, `push_in` |
| `actions` | daftar; `who` kosong berarti pembicara |
| `sounds` | daftar objek: `[{"name": "jeng", "delay": 0.5}]`, bukan daftar nama |
| `music` | daftar perintah: `[{"do": "stop", "before_word": "utang"}]` |
| `card` | layar ponsel atau kartu penutup, lihat di bawah |
| `gap` | detik hening setelah baris |

Waktu aksi: `on_word`, `before_word`, `after_word`, atau `delay` (detik dari awal baris). Kata kedua yang sama ditulis `"pulang#2"`.

## Musik
- `"music"` di atas berlaku untuk seluruh video; di dalam satu adegan berlaku mulai adegan itu. Isinya suasana (`funny`, `relaxed`, `cheerful`, `tense`, `sad`, `touching`, `mystery`), nama lagu dari `search("music")`, atau `none`.
- Di satu baris: `stop`, `in` (boleh ditambah `"song": "touching"`), `up`, `down`. Waktunya sama dengan aksi.
- Pakai `stop` tepat sebelum kalimat paling lucu atau paling penting, lalu `in` sesudahnya. Cukup satu kali per video.

## Kartu: menunjukkan produk
```json
"card": [{"kind": "ponsel", "on_word": "webnya", "brand": "...", "logo": "assets/brands/.../logo.svg", "address": "...", "label": "Judul", "typed": "...", "button": "Buat"}]
```
- `ponsel`: layar naik dari bawah dan `typed` terketik. Di baris berikutnya tulis `{"kind": "ponsel", "result": ["BAB I", "..."]}` untuk menampilkan hasilnya; kartu yang bersambung menjadi satu.
- `outro`: layar penuh dengan `brand`, `text` (daftar baris; `*kata*` diberi stabilo), `image`, `address`, `notes`.
- Warna: `color`, `highlight`. Tampil sampai baris selesai, atau selama `duration` detik.
- Promosi: pakai hanya klaim yang ada di situs atau dokumen produknya. Jangan mengarang harga, angka, atau testimoni.

## Yang sering salah
- `mood` hanya `morning`, `evening`, `tense`, `night`. Siang memakai `morning`. Untuk emosi santai pakai `neutral` atau `calm`.
- Menoleh ke lawan bicara, berkedip, mulut, dan langkah kaki sudah otomatis. Jangan ditulis.
- `"time": "08:40"` di arahan atau di satu adegan mengatur jam dinding. Isi bila waktu penting bagi cerita.
- Gerak satu tangan dan benda yang diterima otomatis memakai tangan yang kosong. Tokoh tidak bisa memegang tiga benda: `put` dulu.
- Aksi `walk`, `take`, `put`, dan `give` tidak boleh hilang saat memperbaiki temuan. Perbaiki posisinya. Bila terpaksa dibuang, sertakan `"drop_actions": "alasan"`.
- Makanan: taruh `{"kind": "gorengan"}` dan `{"kind": "piring_kosong"}` di titik yang sama, lalu `take` dan `eat` gorengannya dengan jeda sekitar 2,2 detik. Piringnya otomatis tinggal kosong.
- `take` dulu baru `give` atau `put`. Tokoh berjalan sendiri ke benda atau penerimanya bila jauh; cukup beri waktu: jangan menaruhnya di detik pertama adegan atau tepat setelah aksi lain. Benda yang sudah dibawa sejak awal ditulis `"ponsel": {"kind": "ponsel", "held_by": "raka"}`.
- Dua tokoh tidak boleh berdiri di titik yang sama, termasuk tujuan `walk`.
- Tokoh harus punya `positions` sebelum bicara. Titik `sit` dan `lie` membuatnya mulai dalam keadaan duduk atau berbaring; `sit` dan `lie` juga aksi, `stand` untuk bangkit.
- Naskah pemilik tidak boleh diubah satu kata pun. Jangan menyalinnya: tulis `{"script": 12, "emotion": "...", "camera": "..."}` dan kalimat nomor 12 diisi sendiri.
