# Uji di PC pemilik (NVIDIA GTX)
Yang di bawah ini tidak bisa dibuktikan di cloud karena tidak ada GPU dan Blender dengan jendela. Kirim keluarannya ke agen untuk mengisi Bukti tiket.

## 1. Kelengkapan (T-001)
```bash
uv run panggung lengkap
```
Kirim seluruh keluarannya. Isinya juga menjadi catatan spesifikasi PC.

## 2. Kecepatan render (T-008)
Tutup program berat dulu (K-006).
```bash
uv run panggung mulai coba
uv run panggung arahan coba contoh/kopi-utang.json
uv run panggung suara buat coba
uv run panggung render coba --mode final
```
Angka yang dicari: `fps_render`. Di cloud tanpa GPU, mode draf sekitar 3,8 frame per detik. Bila angka di PC tidak jauh di atas itu, Chromium mungkin tidak memakai GPU.

## 3. Set dengan kualitas penuh (T-020)
```bash
uv run panggung set pustaka/denah/warkop.json
```
Di PC ber-GPU ini memakai 256 sampel dan peta 2048; yang di repo baru 20 sampel dan peta 1280. Yang dilihat: bercak pada benda kecil seperti kursi merah harus berkurang. Bila Blender tidak ditemukan, isi `BLENDER=` di `.env` dengan jalur blender.exe.

## 4. Adu Three.js dan Blender (T-003)
```bash
node alat/adu_ekspor.mjs video/coba out/adu 7 12 30
```
```bash
blender -b -P alat/adu_blender.py -- out/adu --mesin EEVEE --sampel 64
```
Shot, tokoh, set, arah cahaya, dan gerak kameranya sama. Catat `detik_per_frame`. Gabungkan PNG-nya menjadi MP4, render potongan yang sama dengan `panggung render coba --mode final --dari 7 --sampai 12`, lalu nilai tanpa tahu asalnya:
```bash
uv run python alat/nilai.py pasang three.mp4:blender.mp4
```

## 5. ElevenLabs (T-023, bila punya kunci)
Isi `ELEVENLABS_API_KEY` di `.env`, lalu:
```bash
uv run panggung suara periksa --penyedia elevenlabs
```

## 6. Penilaian pemilik
```bash
uv run python alat/nilai.py satu video/kopi-utang/draf.mp4
```
Lembar tokoh: `uv run panggung lembar raka@1`. Bila setuju: `uv run panggung setujui raka@1`. Gaya: pilih satu dari tiga di [gaya.md](../riset/003-gaya.md).

## 7. Aplikasi (T-046)
```bash
uv run panggung app
```
Isi kunci LLM di Kelengkapan, buat satu video dari ide, beri minimal satu catatan pada draf, lalu setujui sampai final. Yang dicatat: bagian yang membingungkan dan apakah videonya bisa digeser dengan lancar.
