---
id: T-053
judul: Kunci JSON dan nama berkas berbahasa Inggris
milestone: M5
spec: SPEC-008
butuh: T-027
status: tinjau
---
# T-053: Kunci JSON dan nama berkas berbahasa Inggris

Spec: [SPEC-008 Arahan](../../specs/M5-director/SPEC-008-direction.md)

Yang tetap Indonesia: teks untuk pemilik, naskah, id tokoh dan tempat, nama benda, nama lagu, nama bunyi, dan kata status.

## Kriteria selesai
- [x] Semua kunci, aksi, emosi, bidikan, dan nama berkas kerja memakai bahasa Inggris
- [x] Video lama bisa diubah dengan satu perintah, dan yang belum diubah memberi pesan yang jelas
- [x] Gambar dan suara video lama tidak berubah
- [x] Aplikasi tetap menampilkan kata Indonesia

## Bukti
- Pengubah: `python tools/migrate_json.py` (aman diulang, berkas asli disimpan sebagai `.old`).
- Empat video dibandingkan sebelum dan sesudah: 40 dari 40 frame sama persis, dan audionya sama persis bila benih acak lama dipakai. Tanpa itu, yang berbeda hanya goyangan kecil waktu ketukan instrumen; lagunya sama (`PICK_SEEDS`).
- Tes: `tests/py/test_migrate.py`.
