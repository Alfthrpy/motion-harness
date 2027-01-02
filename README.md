# panggung

Harness agar agen AI, termasuk yang bermodel murah, bisa membuat video motion dari cerita sampai MP4: tokoh 2D yang hidup di ruang 3D, narasi, penjelasan bergambar, teks bergerak, atau campurannya, lengkap dengan suara, kamera, musik, dan efek. Yang belum ada di daftar digambar sendiri oleh agennya.

Agen menulis **siapa, apa, dan pada kata apa**. Detik, gerak mata dan kepala, mulut, langkah, kamera yang tidak terhalang, dan campuran suara dihitung kode.

## Pasang di Windows
Unduh `Panggung-Setup-….exe` dari [halaman rilis](https://github.com/Alfthrpy/motion-harness/releases), jalankan, lalu isi kunci LLM di Pengaturan. Python, Node, dan ffmpeg sudah di dalamnya; model suara (sekitar 540 MB) diunduh saat pertama dibuka. Berkasnya belum ditandatangani, jadi Windows mungkin memperingatkan: pilih **More info**, lalu **Run anyway**.

## Pasang dari kode
Butuh [uv](https://docs.astral.sh/uv/), Node 22, dan ffmpeg. Blender hanya untuk membuat set baru.

```bash
git clone https://github.com/Alfthrpy/motion-harness
cd motion-harness
uv sync
npm install
npx playwright install chromium
uv run stage doctor
uv run stage download-models
```
`doctor` menyebut apa yang kurang dan cara memasangnya. `download-models` mengambil model suara gratis, sekitar 0,9 GB.

## Aplikasi
```bash
uv run stage app
```
Terbuka di `http://localhost:4173`. Isi kunci LLM di Pengaturan, tulis idenya di halaman depan, lalu agen bekerja dan berhenti dua kali: saat cerita jadi dan saat draf jadi. Catatan ditempel ke baris atau detiknya. Setelah draf disetujui, MP4 final dibuat otomatis.

### Duniamu sendiri
Buka **Dunia**, jawab empat pertanyaan (boleh kosong), lalu pilih satu dari tiga arah. Kamu mendapat empat tokoh, warna, dan cara bercerita yang hanya dipakai videomu; semuanya bisa diacak ulang atau diubah. Dengan Blender, tempatnya ikut dibangun. Satu pemasangan bisa punya banyak dunia, satu untuk tiap kanal.

Tampilan awalnya mode mudah. Sakelar **Mode lengkap** membuka judul, panjang, gaya, musik, suara, titik berhenti, dan rincian tiap gerak.

Tanpa kunci LLM, aplikasinya tetap bisa dipakai untuk meninjau pekerjaan agen yang tersambung lewat MCP.

## Coba lewat terminal
```bash
uv run stage start coba
uv run stage direction coba examples/kopi-utang.json
uv run stage voice create coba
uv run stage render coba
uv run stage check coba
```
Hasilnya di `video/coba/draft.mp4`. Untuk 1080 x 1920 dengan blur gerak: `uv run stage render coba --mode final`.

## Dipakai agen
Server MCP lewat stdio, dijalankan dari folder ini:
```json
{"mcpServers": {"stage": {"command": "uv", "args": ["run", "--directory", "/jalur/motion-harness", "stage", "mcp"]}}}
```
Agen memulai dengan `start(id)`. Bila ingatannya hilang, ia memanggil `start` dengan id yang sama dan melanjutkan dari file.

Agen berhenti di titik tinjauan dan menunggu persetujuanmu di aplikasi. Ia tidak bisa menyetujui pekerjaannya sendiri lewat MCP.

## Suara ElevenLabs
Nyalakan Mode lengkap, isi kuncinya di Pengaturan atau di `.env`, lalu pilih ElevenLabs saat membuat video. Bawaannya tetap dalang yang gratis. Jumlah karakter ditampilkan sebelum dikirim.

## Musik
Ada 14 lagu bawaan. Ganti lewat tombol **Ganti musik** saat meninjau. Musikmu sendiri (MP3, WAV, OGG, FLAC, M4A) ditaruh di folder `music/`; pastikan kamu boleh memakainya.

## Peta
Aturan kerja ada di [AGENTS.md](AGENTS.md), peta proyek di [INDEX.md](INDEX.md), langkah uji di PC di [docs/testing/local.md](docs/testing/local.md), lisensi di [docs/licenses.md](docs/licenses.md).

## Dari versi sebelum kunci bahasa Inggris
Kalau di PC-mu masih ada video lama (`arahan.json`), jalankan sekali setelah menarik versi baru. Berkas aslinya disimpan sebagai `.old`.
```bash
uv run python tools/migrate_json.py
```

## Studio aset dan studio seri
- **Aset**: buat tokoh, tempat 3D, gerak, atau efek dari satu kalimat, lalu setujui sebelum dipakai agen. Aset bisa diberi kategori, difavoritkan, disembunyikan, atau dijadikan awal variasi baru.
- **Seri**: satu dunia cerita dengan tokoh tetap, tempat, aturan, dan daftar episode. Antrean membuat episode satu per satu dan berhenti di titik persetujuanmu atau di batas biaya.
