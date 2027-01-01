# INDEX: panggung

Harness pembuat video motion: tokoh 2D hidup di ruang 3D, dijalankan agen bermodel murah. Agen baru membaca [AGENTS.md](AGENTS.md) dulu.

## Status
<!-- otomatis: mulai -->
| Milestone | Isi | Spec | Selesai | Ditinjau |
|---|---|---|---|---|
| [M0](milestones/M0-gerbang.md) | Gerbang: jawab risiko terbesar | [SPEC-001](specs/M0-gerbang/SPEC-001-uji-gerbang.md) | 0/6 | 6 |
| [M1](milestones/M1-gaya-render.md) | Kitab gaya dan render | [SPEC-002](specs/M1-gaya-render/SPEC-002-kontrak-render.md), [SPEC-003](specs/M1-gaya-render/SPEC-003-kitab-gaya.md) | 0/5 | 5 |
| [M2](milestones/M2-tokoh.md) | Tokoh dan akting | [SPEC-004](specs/M2-tokoh/SPEC-004-kartu-tokoh.md), [SPEC-005](specs/M2-tokoh/SPEC-005-mesin-gerak.md) | 0/6 | 6 |
| [M3](milestones/M3-set.md) | Pabrik set | [SPEC-006](specs/M3-set/SPEC-006-pabrik-set.md) | 0/4 | 4 |
| [M4](milestones/M4-suara.md) | Suara dan waktu | [SPEC-007](specs/M4-suara/SPEC-007-suara-dan-waktu.md), [SPEC-015](specs/M4-suara/SPEC-015-musik.md) | 0/8 | 5 |
| [M5](milestones/M5-sutradara.md) | Sutradara | [SPEC-008](specs/M5-sutradara/SPEC-008-arahan.md), [SPEC-009](specs/M5-sutradara/SPEC-009-cerita-dan-kamera.md), [SPEC-010](specs/M5-sutradara/SPEC-010-alat-agen.md), [SPEC-014](specs/M5-sutradara/SPEC-014-tinjauan-pemilik.md), [SPEC-016](specs/M5-sutradara/SPEC-016-aplikasi-lokal.md), [SPEC-017](specs/M5-sutradara/SPEC-017-kartu.md) | 0/12 | 11 |
| [M6](milestones/M6-kebebasan.md) | Kebebasan dan pustaka | [SPEC-011](specs/M6-kebebasan/SPEC-011-kebebasan-dan-pustaka.md) | 0/2 | 2 |
| [M7](milestones/M7-mutu.md) | Juri dan mutu | [SPEC-012](specs/M7-mutu/SPEC-012-pemeriksaan-mutu.md) | 0/4 | 3 |
| [M8](milestones/M8-matang.md) | Uji matang dan rilis | [SPEC-013](specs/M8-matang/SPEC-013-uji-matang.md) | 0/2 | 0 |

Log terakhir: [2027-01-01-07-suara-dan-naskah](logs/2027-01-01-07-suara-dan-naskah.md)
<!-- otomatis: akhir -->

## Peta folder
| Folder | Isi | Dibuka saat |
|---|---|---|
| [tickets/](tickets/README.md) | Papan dan tiket per milestone | Memilih atau mengerjakan tugas |
| `specs/` | Perilaku yang harus dipenuhi, per milestone | Mengerjakan tiketnya |
| `milestones/` | Tujuan, syarat selesai, dan risiko | Merencanakan atau menutup tahap |
| [logs/](logs/README.md) | Satu catatan per sesi | Melanjutkan pekerjaan |
| [mistakes/](mistakes/README.md) | Bug dan salah langkah yang pernah terjadi | Sebelum mulai dan saat buntu |
| [docs/cacat/](docs/cacat/README.md) | Cacat gambar dan cerita per video yang belum diperbaiki, lengkap dengan penyebabnya | Memperbaiki mesin gerak, kamera, atau pemeriksa |
| `docs/adr/` | Keputusan besar dan alasannya | Hendak mengubah arah |
| `docs/riset/` | Temuan dan hasil ukur | Butuh fakta |
| `alat/` | Pelacak proyek, render, uji model, uji buta, adu Blender | Menguji atau mengukur |
| `panggung/` | Python: arahan, suara, bunyi, pemeriksa, pabrik set, CLI, MCP, tinjauan, agen bawaan, server aplikasi | Mengubah alur atau alat agen |
| `aplikasi/` | Halaman web lokal (`panggung app`) | Mengubah antarmuka |
| `mesin/` | JavaScript: tokoh, gerak, kamera, cahaya, warna akhir | Mengubah gambar |
| `gaya/`, `tokoh/`, `set/`, `pustaka/` | Kitab gaya, pemeran, ruangan, aksi dan emosi | Menambah isi |
| `panduan/` | Panduan pendek yang dibaca agen pembuat video | Mengubah cara agen bekerja |
| `tes/` | `tes/js` (node --test) dan `tes/py` (pytest) | Sebelum dan sesudah mengubah kode |
| [docs/uji/lokal.md](docs/uji/lokal.md) | Langkah uji di PC ber-GPU | Menutup kriteria [lokal] |
| [docs/lisensi.md](docs/lisensi.md) | Asal dan izin semua aset | Menambah aset atau merilis |

## Alur video
    ide atau naskah -> cerita -> arahan JSON -> suara dan waktu kata
      -> gerak, wajah, kamera -> render per frame -> campuran audio -> periksa -> MP4
    pemilik berhenti di dua titik: sesudah cerita dan sesudah draf (SPEC-014)

    pabrik (sekali, disetujui pemilik): kitab gaya, kartu tokoh, set, properti, modul

## Keputusan
- [ADR-001: pabrik dan produksi dipisah](docs/adr/001-pabrik-dan-produksi.md)
- [ADR-002: tech stack](docs/adr/002-tech-stack.md), sementara sampai T-003
- [ADR-003: banyak penyedia suara](docs/adr/003-penyedia-suara.md)
- [ADR-004: model per peran](docs/adr/004-model-per-peran.md)
- [ADR-005: sumber musik](docs/adr/005-sumber-musik.md)

## Riset
- [001: bedah video referensi](docs/riset/001-video-referensi.md)
- [002: model dan alat](docs/riset/002-model-dan-alat.md)
- [003: tiga gaya](docs/riset/003-gaya.md)
