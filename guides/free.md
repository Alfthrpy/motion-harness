# Bentuk bebas

Dialog di ruangan hanya satu bentuk. Panggung ini alat motion: pilih bentuk yang paling pas dengan permintaan, lalu pakai bagian yang perlu saja. Permintaan pemilik selalu menang atas contoh di semua panduan.

| Bentuk | Bahannya |
|---|---|
| Penjelasan, data, tips | narator, set `blank@1`, modul layar yang mengikuti kata |
| Teks bergerak, puisi, lirik | modul layar, `"subtitle": false` |
| Dongeng, dokumenter, kenangan | narator di atas adegan tanpa dialog |
| Tanpa kata | baris `pause` dengan aksi, bunyi, musik |
| Monolog, wawancara, kesaksian | satu tokoh, `addressee: "camera"` |
| Promosi produk | kartu, atau modul layar buatan sendiri |
| Campuran | tiap adegan boleh beda bentuk, set, dan latar |

Tokoh tidak wajib. Ruangan tidak wajib. Dialog tidak wajib.

## Narator dan panggung kosong
```json
{"title": "Kenapa Langit Biru", "narrator": {"voice": "M3"}, "subtitle": false, "scenes": [
  {"intent": "satu pertanyaan, satu gambar", "set": "blank@1", "backdrop": ["#12343b", "#2f7f86"],
   "modules": [{"name": "langit_biru", "content": {"warna": "#ffd166"}}],
   "lines": [{"character": "narrator", "text": "Cahaya matahari itu campuran semua warna."}]}]}
```
- `narrator` boleh bicara di adegan mana pun, juga di ruangan berisi tokoh. Suaranya: kode suara, sama seperti milik tokoh.
- `backdrop`: satu warna, atau 2 sampai 5 warna dari atas ke bawah. Berlaku di `blank@1`; tokoh dan benda tetap bisa masuk.
- Kamera bebas: `{"shot": "free", "from": [0, 2, 5], "to": [0, 1, 0], "fov": 35}`.

## Modul layar: gambar apa pun, ikut suaranya
Modul (`guide("create")`) bisa melukis langsung di atas gambar. Kanvasnya selalu selebar 1080 dan setinggi `api.height` (1920 untuk video tegak), dan dikosongkan sebelum tiap frame.
```js
export function build(api, data) {
  const c = api.screen(), L = api.lines;
  return { draw(t) {
    const b = L.find((x) => t >= x.t && t < x.until + 0.4); if (!b) return;
    c.font = '800 130px Bricolage';
    api.wrap(c, b.words, { x: 80, y: 500, width: 920 }).forEach((w) => {
      const u = api.clamp((t - w.t) / 0.25); if (!u) return;
      c.globalAlpha = u; c.fillStyle = w.row % 2 ? data.warna : '#ffffff';
      c.fillText(w.text, w.x, w.y + (1 - u) * 60);
    });
  } };
}
```
- `api.screen()` di atas tokoh. `api.screen({behind: true})` di belakang tokoh, hanya di `blank@1`; saat mengirim modulnya tambahkan `"set": "blank@1"`.
- `api.lines`: `[{t, until, who, text, words: [{text, t, until}]}]`, detiknya sudah sejajar dengan `t` di `draw`. Pakai ini, jangan menebak detik.
- `api.wrap(c, kata, {x, y, width, line, align})` memecah kalimat menjadi baris sesuai huruf yang sedang dipasang dan mengembalikan letak tiap kata (`x`, `y`, `w`, `row`). Pakai ini supaya kata tidak bertumpuk; gaya dan geraknya tetap bebas.
- `api.duration` panjang adegan. Huruf yang tersedia: `Bricolage`, `Baloo 2`. `api.group` dan `api.THREE` tetap ada untuk benda 3D.
- `check()` melaporkan tulisan yang terpotong, bertumpuk, terlalu kecil, atau layar yang kosong, lengkap dengan letaknya.
- Sisakan pinggir 80. Teks terkecil 44. Jangan menaruh hal penting di 250 terbawah.
- Buat satu modul per gagasan, dengan isi lewat `data`, supaya bisa dipakai lagi dengan angka dan warna lain.

## Memeriksa gambar buatan sendiri
`check()` mengukur tulisan, bukan bentuk. Siapa yang melihat ditentukan pemilik dan disebut di `start()`:
- `eyes: "model"`: `look(question="apakah gagang cangkirnya menempel?")` melaporkan isi tiap panel. `look(line="0.2")` mengirim enam gambar sepanjang satu baris, untuk gerak. Tanyakan hal yang spesifik, perbaiki, lalu lihat lagi baris itu saja.
- `eyes: "owner"`: `submit(stage="board", ask=[{"line": "0.2", "question": "Gagang cangkirnya menempel?"}])`. Dua atau tiga pertanyaan cukup.

## Tokoh dengan bagian buatan sendiri
Sayap, tanduk, jubah, apa pun: `drawn` di `guide("character")`.

## Benda yang belum ada
Benda di `props` boleh digambar sendiri, lalu dipegang, diberikan, atau diletakkan seperti benda lain. Ukurannya meter, (0, 0) di tengah alas, y ke atas, bentuk pertama paling belakang.
```json
"props": {"kue": {"at": "waist_center", "size": [0.5, 0.45], "shapes": [
  {"color": "#8a4f35", "points": [[-0.2, 0], [0.2, 0], [0.2, 0.16], [-0.2, 0.16]]},
  {"color": "#ffe3ec", "curved": true, "points": [[-0.21, 0.12], [0, 0.09], [0.21, 0.12], [0.2, 0.2], [-0.2, 0.2]]},
  {"color": "#5bc0de", "open": true, "width": 0.03, "points": [[0, 0.2], [0, 0.34]]}]}}
```
Di `blank@1`, `waist_left`, `waist_center`, dan `waist_right` adalah titik melayang setinggi pinggang; gambar mejanya sekalian atau biarkan melayang.

## Seberapa jauh
Mulai dari gagasan, bukan dari daftar alat. Bila yang ada cukup, pakai. Bila gagasannya butuh yang belum ada, rangkai gerak, gambar bagian tokoh, atau tulis modul. Lebih baik satu hal baru yang jadi daripada lima yang setengah jadi: bila sebuah modul gagal tiga kali, sederhanakan gambarnya, bukan gagasannya.
