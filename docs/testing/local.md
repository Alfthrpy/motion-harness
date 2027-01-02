# Uji di PC pemilik (NVIDIA GTX)
Yang di bawah ini tidak bisa dibuktikan di cloud karena tidak ada GPU dan Blender dengan jendela. Kirim keluarannya ke agen untuk mengisi Bukti tiket.

## 1. Kelengkapan (T-001)
```bash
uv run stage doctor
```
Kirim seluruh keluarannya. Isinya juga menjadi catatan spesifikasi PC.

## 2. Kecepatan render (T-008)
Tutup program berat dulu (K-006).
```bash
uv run stage start coba
uv run stage direction coba examples/kopi-utang.json
uv run stage voice create coba
uv run stage render coba --mode final
```
Angka yang dicari: `render_fps`. Di cloud tanpa GPU, mode draf sekitar 3,8 frame per detik. Bila angka di PC tidak jauh di atas itu, Chromium mungkin tidak memakai GPU.

## 3. Set dengan kualitas penuh (T-020)
```bash
uv run stage set library/layouts/warkop.json
```
Di PC ber-GPU ini memakai 256 sampel dan peta 2048; yang di repo baru 20 sampel dan peta 1280. Yang dilihat: bercak pada benda kecil seperti kursi merah harus berkurang. Bila Blender tidak ditemukan, isi `BLENDER=` di `.env` dengan jalur blender.exe.

## 4. Adu Three.js dan Blender (T-003)
```bash
node tools/export_shot.mjs video/coba out/adu 7 12 30
```
```bash
blender -b -P tools/blender_compare.py -- out/adu --engine EEVEE --samples 64
```
Shot, tokoh, set, arah cahaya, dan gerak kameranya sama. Catat `seconds_per_frame`. Gabungkan PNG-nya menjadi MP4, render potongan yang sama dengan `stage render coba --mode final --from 7 --to 12`, lalu nilai tanpa tahu asalnya:
```bash
uv run python tools/rate.py pair three.mp4:blender.mp4
```

## 5. ElevenLabs (T-023, bila punya kunci)
Isi `ELEVENLABS_API_KEY` di `.env`, lalu:
```bash
uv run stage voice check --provider elevenlabs
```

## 6. Penilaian pemilik
```bash
uv run python tools/rate.py single video/kopi-utang/draft.mp4
```
Lembar tokoh: `uv run stage sheet raka@1`. Bila setuju: `uv run stage approve raka@1`. Gaya: pilih satu dari tiga di [003-styles.md](../research/003-styles.md).

## 7. Aplikasi (T-046)
```bash
uv run stage app
```
Isi kunci LLM di Kelengkapan, buat satu video dari ide, beri minimal satu catatan pada draf, lalu setujui sampai final. Yang dicatat: bagian yang membingungkan dan apakah videonya bisa digeser dengan lancar.
