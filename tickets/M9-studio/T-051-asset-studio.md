---
id: T-051
judul: Studio aset
milestone: M9
spec: SPEC-018
butuh: T-046
status: tinjau
---
# T-051: Studio aset

Spec: [SPEC-018 Studio aset](../../specs/M9-studio/SPEC-018-asset-studio.md)

## Kriteria selesai
- [x] Semua aset tampil dengan gambar asli, bisa disaring menurut jenis, kategori, status, dan kata
- [x] Kategori, favorit, sembunyi, nama, dan catatan tersimpan di satu berkas tanpa mengubah aset
- [x] Halaman aset: gambar besar, suasana dan denah tempat, pemakaian, persetujuan, variasi
- [x] Membuat tokoh, tempat, gerak, efek, dan figuran dari satu kalimat, dengan batas biaya dan tombol henti
- [x] Pekerjaan tetap jalan saat halaman dimuat ulang atau aplikasi dinyalakan ulang
- [x] Membuang hanya untuk aset studio yang belum dipakai, dan bisa dikembalikan
- [x] Jalur berkas di luar tempat yang dikenal ditolak
- [x] Nyaman di layar 390 px
- [ ] **[pemilik]** Hasil buatan studio cukup bagus untuk dipakai di video

## Bukti
- `tests/py/test_studio.py`: LLM, Blender, dan gambar ditiru; semuanya di folder sementara.
- Uji sungguhan dengan muse-ember-1-1, semuanya lolos pemeriksa di putaran pertama:

| Permintaan | Hasil | Biaya |
|---|---|---|
| Variasi Ayu: rambut pendek, kacamata bulat | `ayu@4` | Rp11,03 |
| Gerak kepleset lalu seimbang | `kepleset_seimbang` | Rp11,55 |
| Bengkel motor | `bengkel_motor_kecil@1`, dibangun di CPU sekitar 4,5 menit | Rp25,61 |
| Bengkel motor, kedua kali | dihentikan saat dibangun, tidak ada proses tersisa | Rp39,00 |
| Variasi warkop: dinding biru, kipas | rancangannya saja, lalu dihentikan | Rp17,75 |
| Asap dari gelas kopi | `asap_tipis_gelas_kopi` | Rp27,41 |
| Tukang bakso, dua kali | `bang_jali@1`, `bang_slamet@1` | Rp33,76 |

- Satu pekerjaan gerak lagi dihentikan di tengah panggilan LLM, jadi biayanya tidak tercatat.
- Aset percobaan sudah dihapus. Aplikasi dinyalakan ulang saat bengkel dibangun, dan pekerjaannya selesai.
- Bengkel pertama memperlihatkan jam dan jendela menimpa papan nama. Sejak itu benda dinding yang bertumpuk ditolak pemeriksa studio.
- Tokoh bakso pertama mengaku berhanduk padahal handuk tidak bisa digambar. Sejak itu LLM diminta mengakui bagian yang belum bisa, dan percobaan kedua melakukannya.
