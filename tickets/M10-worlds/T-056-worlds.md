---
id: T-056
judul: Dunia milik sendiri
milestone: M10
spec: SPEC-022
butuh: T-055
status: tinjau
---
# T-056: Dunia milik sendiri

Spec: [SPEC-022 Dunia](../../specs/M10-worlds/SPEC-022-worlds.md)

## Kriteria selesai
- [x] Pemilik membuat dunia dari empat pertanyaan yang boleh kosong, memilih satu dari tiga arah
- [x] Tokoh, suara, gaya, dan cara bercerita dibuat; tempat dipanggang bila ada Blender
- [x] Rupa dan kepribadian tokoh bisa diubah; yang sudah tampil di video mendapat versi baru
- [x] Video dan seri memakai dunianya sendiri walau pemilik berganti dunia
- [x] Uji delapan pemilik dengan jawaban sama: tidak ada dunia, tempat, atau nama yang kembar
- [x] Satu video nyata dibuat penuh oleh model di dunia baru
- [ ] **[lokal]** Membuat dunia dan memanggang tempat di Windows
- [ ] **[pemilik]** Duniaku terasa milikku, bukan bawaan alat

## Bukti
- `tests/py/test_world.py`, 15 tes. Seluruh tes: 289 Python, 76 JS. Empat video lama tetap sama persis.
- Lewat browser dengan Muse Ember 1.1: tiga arah dalam 9 detik, empat tokoh dalam 18 detik, biaya sekitar Rp50. Lebar 390 px tanpa luapan.
- Satu kamar dipanggang dalam 4 menit di 4 inti tanpa GPU, warnanya mengikuti dunia.
- Delapan pemilik dengan jawaban sama: 8 dunia, 8 jenis tempat, 32 nama tanpa kembar. Pasangan tokoh termirip antar pemilik berjarak 0,97; rata-rata 1,62 (di atas 1,2 mudah dibedakan).
- Permintaan "utang teman yang nggak dibayar-bayar", mode bebas: video 34 detik dengan tokoh, kamar, dan gaya dunia itu, tanpa campur tangan.

## Belum
- Impor gambar sendiri, benda dan gerak baru per dunia ([riset 004](../../docs/research/004-diversity.md), langkah 3 dan 4).
- Suara tetap sepuluh, jadi dua pemilik bisa berbagi suara.
- Pembeli tanpa Blender hanya punya tempat contoh yang dicat ulang.
