# panggung

Harness agar agen AI, termasuk yang bermodel murah, bisa membuat video motion dari cerita sampai MP4: tokoh 2D yang hidup di ruang 3D, dengan suara, subtitle, kamera, musik, dan efek.

Agen menulis **siapa, apa, dan pada kata apa**. Detik, gerak mata dan kepala, mulut, langkah, kamera yang tidak terhalang, dan campuran suara dihitung kode.

## Pasang
Butuh [uv](https://docs.astral.sh/uv/), Node 22, dan ffmpeg. Blender hanya untuk membuat set baru.

```bash
git clone https://github.com/Alfthrpy/motion-harness
cd motion-harness
uv sync
npm install
npx playwright install chromium
uv run panggung lengkap
uv run panggung unduh-model
```
`lengkap` menyebut apa yang kurang dan cara memasangnya. `unduh-model` mengambil model suara gratis, sekitar 0,9 GB.

## Coba
```bash
uv run panggung mulai coba
uv run panggung arahan coba contoh/kopi-utang.json
uv run panggung suara buat coba
uv run panggung render coba
uv run panggung periksa coba
```
Hasilnya di `video/coba/draf.mp4`. Untuk 1080 x 1920 dengan blur gerak: `uv run panggung render coba --mode final`.

## Dipakai agen
Server MCP lewat stdio, dijalankan dari folder ini:
```json
{"mcpServers": {"panggung": {"command": "uv", "args": ["run", "--directory", "/jalur/motion-harness", "panggung", "mcp"]}}}
```
Agen memulai dengan `mulai(id)`. Bila ingatannya hilang, ia memanggil `mulai` dengan id yang sama dan melanjutkan dari file.

Tanpa aplikasi agen, model dari penyedia yang cocok dengan format OpenAI bisa dijalankan langsung. Isi `LLM_BASE_URL` dan `LLM_API_KEY` di `.env`:
```bash
uv run python alat/agen.py video-saya "Dua tetangga rebutan kursi taman, lucu, 40 detik"
```

## Suara ElevenLabs
Salin `.env.example` menjadi `.env`, isi `ELEVENLABS_API_KEY`, lalu minta agen memakai `"suara": {"penyedia": "elevenlabs"}`. Bawaannya tetap dalang yang gratis. Jumlah karakter ditampilkan sebelum dikirim.

## Peta
Aturan kerja ada di [AGENTS.md](AGENTS.md), peta proyek di [INDEX.md](INDEX.md), langkah uji di PC di [docs/uji/lokal.md](docs/uji/lokal.md), lisensi di [docs/lisensi.md](docs/lisensi.md).
