# 2027-01-01, sesi 03: aplikasi lokal dan titik tinjau

## Permintaan pemilik
Ada antarmuka, cukup web di localhost dulu. Titik tinjau manusia ikut di dalamnya.

## Posisi sekarang
- Tiket: T-040, T-041, dan T-046 berstatus `tinjau`.
- **Langkah berikutnya:** pemilik menjalankan `uv run panggung app` di PC-nya ([docs/uji/lokal.md](../docs/uji/lokal.md) bagian 7).
- Sesudah itu musik (T-043), lalu antrean cacat mesin dan `selera.md` (T-042).

## Yang jadi
- `panggung app`: daftar, video baru, tinjau, kelengkapan. Server hanya di 127.0.0.1, tanpa pustaka tambahan.
- Agen bawaan (`panggung kerjakan`) dengan batas biaya per video Rp3.000. MCP mendapat `serahkan` dan `jawab_catatan`, tetapi tidak bisa menyetujui.
- Persetujuan gugur bila arahan, suara, tokoh, set, gaya, atau mesin berubah.

## Hasil ukur
- Ember, video 15 detik dengan dua putaran catatan: Rp482. Rinciannya di T-041.
- Total biaya uji model Rp9.803 dari batas Rp10.000. Uji LLM berikutnya perlu batas baru dari pemilik.
- Final 1080p di cloud tanpa GPU 4,6 sampai 6 detik per frame. Belum diukur di GPU.

## Jebakan
- Agen menjawab "mata merem penuh" padahal melotot (K-016). Jawaban agen adalah pengakuan, bukan bukti.
- `lihat` dan `render` dulu diam-diam memakai rencana lama setelah arahan berubah. Sekarang ditolak.
- Baris 0.0 dan 0.2 pada `tidur-di-warkop` saya betulkan sendiri memakai emosi `tidur` yang baru, bukan oleh Ember.
