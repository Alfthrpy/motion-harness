# INDEX: panggung

Harness pembuat video motion: tokoh 2D hidup di ruang 3D, dijalankan agen bermodel murah. Agen baru membaca [AGENTS.md](AGENTS.md) dulu.

## Status
<!-- otomatis: mulai -->
| Milestone | Isi | Spec | Selesai | Ditinjau |
|---|---|---|---|---|
| [M0](milestones/M0-gate.md) | Gerbang: jawab risiko terbesar | [SPEC-001](specs/M0-gate/SPEC-001-gate-tests.md) | 0/6 | 6 |
| [M1](milestones/M1-style-render.md) | Kitab gaya dan render | [SPEC-002](specs/M1-style-render/SPEC-002-render-contract.md), [SPEC-003](specs/M1-style-render/SPEC-003-style-bible.md) | 0/5 | 5 |
| [M10](milestones/M10-worlds.md) | Dunia milik sendiri | [SPEC-021](specs/M10-worlds/SPEC-021-character-shapes.md), [SPEC-022](specs/M10-worlds/SPEC-022-worlds.md), [SPEC-023](specs/M10-worlds/SPEC-023-open-forms.md), [SPEC-024](specs/M10-worlds/SPEC-024-eyes.md) | 0/5 | 5 |
| [M2](milestones/M2-characters.md) | Tokoh dan akting | [SPEC-004](specs/M2-characters/SPEC-004-character-cards.md), [SPEC-005](specs/M2-characters/SPEC-005-motion-engine.md) | 0/6 | 6 |
| [M3](milestones/M3-sets.md) | Pabrik set | [SPEC-006](specs/M3-sets/SPEC-006-set-factory.md) | 0/4 | 4 |
| [M4](milestones/M4-voice.md) | Suara dan waktu | [SPEC-007](specs/M4-voice/SPEC-007-voice-and-timing.md), [SPEC-015](specs/M4-voice/SPEC-015-music.md) | 0/8 | 5 |
| [M5](milestones/M5-director.md) | Sutradara | [SPEC-008](specs/M5-director/SPEC-008-direction.md), [SPEC-009](specs/M5-director/SPEC-009-story-and-camera.md), [SPEC-010](specs/M5-director/SPEC-010-agent-tools.md), [SPEC-014](specs/M5-director/SPEC-014-owner-review.md), [SPEC-016](specs/M5-director/SPEC-016-local-app.md), [SPEC-017](specs/M5-director/SPEC-017-cards.md), [SPEC-025](specs/M5-director/SPEC-025-director.md) | 0/17 | 16 |
| [M6](milestones/M6-freedom.md) | Kebebasan dan pustaka | [SPEC-011](specs/M6-freedom/SPEC-011-freedom-and-library.md) | 0/2 | 2 |
| [M7](milestones/M7-quality.md) | Juri dan mutu | [SPEC-012](specs/M7-quality/SPEC-012-quality-checks.md) | 0/4 | 3 |
| [M8](milestones/M8-release.md) | Uji matang dan rilis | [SPEC-013](specs/M8-release/SPEC-013-release-test.md), [SPEC-026](specs/M8-release/SPEC-026-windows-installer.md) | 0/3 | 1 |
| [M9](milestones/M9-studio.md) | Studio aset dan studio seri | [SPEC-018](specs/M9-studio/SPEC-018-asset-studio.md), [SPEC-019](specs/M9-studio/SPEC-019-series-studio.md), [SPEC-020](specs/M9-studio/SPEC-020-style-studio.md) | 0/3 | 3 |

Log terakhir: [2027-01-02-13-windows-installer](logs/2027-01-02-13-windows-installer.md)
<!-- otomatis: akhir -->

## Peta folder
| Folder | Isi | Dibuka saat |
|---|---|---|
| [tickets/](tickets/README.md) | Papan dan tiket per milestone | Memilih atau mengerjakan tugas |
| `specs/` | Perilaku yang harus dipenuhi, per milestone | Mengerjakan tiketnya |
| `milestones/` | Tujuan, syarat selesai, dan risiko | Merencanakan atau menutup tahap |
| [logs/](logs/README.md) | Satu catatan per sesi | Melanjutkan pekerjaan |
| [mistakes/](mistakes/README.md) | Bug dan salah langkah yang pernah terjadi | Sebelum mulai dan saat buntu |
| [docs/defects/](docs/defects/README.md) | Cacat gambar dan cerita per video yang belum diperbaiki, lengkap dengan penyebabnya | Memperbaiki mesin gerak, kamera, atau pemeriksa |
| `docs/adr/` | Keputusan besar dan alasannya | Hendak mengubah arah |
| `docs/research/` | Temuan dan hasil ukur | Butuh fakta |
| `tools/` | Pelacak proyek, render, uji model, uji buta, adu Blender | Menguji atau mengukur |
| `stage/` | Python: arahan, suara, bunyi, pemeriksa, pabrik set, CLI, MCP, tinjauan, agen bawaan, server aplikasi | Mengubah alur atau alat agen |
| `app/` | Halaman web lokal (`stage app`) | Mengubah antarmuka |
| `engine/` | JavaScript: tokoh, gerak, kamera, cahaya, warna akhir | Mengubah gambar |
| `worlds/` | Dunia buatan pemilik: pemeran, tempat, gaya, dan cara bercerita satu kanal | Menelusuri kenapa agen hanya melihat sebagian tokoh |
| `styles/`, `characters/`, `set/`, `library/` | Kitab gaya, pemeran, ruangan, aksi dan emosi | Menambah isi |
| `guides/` | Panduan pendek yang dibaca agen pembuat video | Mengubah cara agen bekerja |
| `tests/` | `tests/js` (node --test) dan `tests/py` (pytest) | Sebelum dan sesudah mengubah kode |
| [docs/testing/local.md](docs/testing/local.md) | Langkah uji di PC ber-GPU | Menutup kriteria [lokal] |
| [docs/licenses.md](docs/licenses.md) | Asal dan izin semua aset | Menambah aset atau merilis |

## Alur video
    ide atau naskah -> cerita -> arahan JSON -> suara dan waktu kata
      -> gerak, wajah, kamera -> render per frame -> campuran audio -> periksa -> MP4
    pemilik berhenti di dua titik: sesudah cerita dan sesudah draf (SPEC-014)

    pabrik (sekali, disetujui pemilik): kitab gaya, kartu tokoh, set, properti, modul

## Keputusan
- [ADR-001: pabrik dan produksi dipisah](docs/adr/001-factory-and-production.md)
- [ADR-002: tech stack](docs/adr/002-tech-stack.md), sementara sampai T-003
- [ADR-003: banyak penyedia suara](docs/adr/003-voice-providers.md)
- [ADR-004: model per peran](docs/adr/004-model-per-role.md)
- [ADR-005: sumber musik](docs/adr/005-music-source.md)

## Riset
- [001: bedah video referensi](docs/research/001-reference-videos.md)
- [002: model dan alat](docs/research/002-models-and-tools.md)
- [003: tiga gaya](docs/research/003-styles.md)
