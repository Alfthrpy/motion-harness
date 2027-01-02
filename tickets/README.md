# Papan tiket

Dibuat oleh `python3 tools/project.py board`. Jangan disunting; ubah status di file tiket.

## M0: Gerbang: jawab risiko terbesar

| Tiket | Judul | Spec | Butuh | Status |
|---|---|---|---|---|
| [T-001](M0-gate/T-001-environment.md) | Siapkan lingkungan dan pemeriksa kelengkapan | SPEC-001 | - | tinjau |
| [T-002](M0-gate/T-002-head-turn-test.md) | Uji nengok satu tokoh di set 3D | SPEC-001 | T-001 | tinjau |
| [T-003](M0-gate/T-003-renderer-comparison.md) | Adu renderer Three.js dan Blender | SPEC-001 | T-002 | tinjau |
| [T-004](M0-gate/T-004-measure-models.md) | Ukur kemampuan DeepSeek dan Muse Ember per peran | SPEC-001 | T-001 | tinjau |
| [T-005](M0-gate/T-005-style-direction.md) | Tiga arah gaya visual | SPEC-001 | T-002 | tinjau |
| [T-006](M0-gate/T-006-close-gate.md) | Tutup gerbang M0 | SPEC-001 | T-003, T-004, T-005 | tinjau |

## M1: Kitab gaya dan render

| Tiket | Judul | Spec | Butuh | Status |
|---|---|---|---|---|
| [T-007](M1-style-render/T-007-render-core.md) | Inti render per frame | SPEC-002 | T-006 | tinjau |
| [T-008](M1-style-render/T-008-parallel-render.md) | Render paralel, lanjut, dan sebagian | SPEC-002 | T-007 | tinjau |
| [T-009](M1-style-render/T-009-style-bible.md) | Kitab gaya versi 1 | SPEC-003 | T-006 | tinjau |
| [T-010](M1-style-render/T-010-shader.md) | Garis, bahan, dan cahaya tokoh | SPEC-003 | T-007, T-009 | tinjau |
| [T-011](M1-style-render/T-011-lens-color.md) | Lensa dan warna akhir | SPEC-003 | T-010 | tinjau |

## M10: Dunia milik sendiri

| Tiket | Judul | Spec | Butuh | Status |
|---|---|---|---|---|
| [T-055](M10-worlds/T-055-character-shapes.md) | Bentuk tokoh dan perakitnya | SPEC-021 | T-051 | tinjau |
| [T-056](M10-worlds/T-056-worlds.md) | Dunia milik sendiri | SPEC-022 | T-055 | tinjau |
| [T-057](M10-worlds/T-057-open-forms.md) | Bentuk bebas | SPEC-023 | T-056 | tinjau |
| [T-058](M10-worlds/T-058-eyes.md) | Mata agen | SPEC-024 | T-057 | tinjau |
| [T-059](M10-worlds/T-059-drama-first.md) | Drama sebagai bawaan | SPEC-023 | T-058 | tinjau |

## M2: Tokoh dan akting

| Tiket | Judul | Spec | Butuh | Status |
|---|---|---|---|---|
| [T-012](M2-characters/T-012-character-cards.md) | Format kartu tokoh dan lembar tokoh | SPEC-004 | T-010 | tinjau |
| [T-013](M2-characters/T-013-expressions.md) | Wajah dan ekspresi | SPEC-004 | T-012 | tinjau |
| [T-014](M2-characters/T-014-motion-engine.md) | Mesin gerak dasar | SPEC-005 | T-012 | tinjau |
| [T-015](M2-characters/T-015-contact.md) | Jalan, duduk, dan memegang benda | SPEC-005 | T-014 | tinjau |
| [T-016](M2-characters/T-016-sequences.md) | Bahasa rangkaian gerak | SPEC-005 | T-014 | tinjau |
| [T-017](M2-characters/T-017-cast.md) | Pemeran awal | SPEC-004 | T-013, T-015 | tinjau |

## M3: Pabrik set

| Tiket | Judul | Spec | Butuh | Status |
|---|---|---|---|---|
| [T-018](M3-sets/T-018-layout-builder.md) | Penyusun denah dari hubungan | SPEC-006 | T-006 | tinjau |
| [T-019](M3-sets/T-019-set-modules.md) | Modul, bahan, dan properti dasar | SPEC-006 | T-009 | tinjau |
| [T-020](M3-sets/T-020-assemble-bake.md) | Perakitan dan pemanggangan di Blender | SPEC-006 | T-018, T-019 | tinjau |
| [T-021](M3-sets/T-021-first-sets.md) | Lima set awal, termasuk non-ruangan | SPEC-006 | T-020 | tinjau |

## M4: Suara dan waktu

| Tiket | Judul | Spec | Butuh | Status |
|---|---|---|---|---|
| [T-022](M4-voice/T-022-dalang-contract.md) | Kontrak penyedia dan dalang | SPEC-007 | T-001 | tinjau |
| [T-023](M4-voice/T-023-elevenlabs.md) | Penyedia ElevenLabs cukup dengan API key | SPEC-007 | T-022 | tinjau |
| [T-024](M4-voice/T-024-choose-voice.md) | Pemilihan suara tokoh oleh agen | SPEC-007 | T-023, T-012 | tinjau |
| [T-025](M4-voice/T-025-mouth-subtitles.md) | Mulut dan subtitle | SPEC-007 | T-022, T-013 | tinjau |
| [T-026](M4-voice/T-026-mix.md) | Efek suara, ruangan, musik, dan campuran | SPEC-007 | T-022 | tinjau |
| [T-043](M4-voice/T-043-music-comparison.md) | Uji buta sumber musik | SPEC-015 | T-026 | doing |
| [T-044](M4-voice/T-044-music-follows-story.md) | Musik per adegan yang mengikuti kata | SPEC-015 | T-043 | blocked |
| [T-045](M4-voice/T-045-music-mix-library.md) | Pustaka musik dan campuran baru | SPEC-015 | T-044 | blocked |

## M5: Sutradara

| Tiket | Judul | Spec | Butuh | Status |
|---|---|---|---|---|
| [T-027](M5-director/T-027-direction-checker.md) | Skema dan pemeriksa arahan | SPEC-008 | T-014, T-022 | tinjau |
| [T-028](M5-director/T-028-script-guard.md) | Penjaga naskah pemilik | SPEC-008 | T-027 | tinjau |
| [T-029](M5-director/T-029-camera.md) | Kamera dan komposisi | SPEC-009 | T-027, T-021 | tinjau |
| [T-030](M5-director/T-030-story.md) | Cerita, reaksi, dan ingatan pola | SPEC-009 | T-027 | tinjau |
| [T-031](M5-director/T-031-agent-tools.md) | Alat agen lewat MCP dan CLI | SPEC-010 | T-027, T-008 | tinjau |
| [T-032](M5-director/T-032-first-video.md) | Video utuh pertama | SPEC-010 | T-017, T-024, T-025, T-026, T-029, T-030, T-031 | tinjau |
| [T-040](M5-director/T-040-draft-review.md) | Halaman tinjauan dan catatan per baris | SPEC-014 | T-031 | tinjau |
| [T-041](M5-director/T-041-approval-gate.md) | Titik berhenti dan kunci persetujuan | SPEC-014 | T-040 | tinjau |
| [T-042](M5-director/T-042-report-and-taste.md) | Antrean cacat mesin dan ingatan selera | SPEC-014 | T-041 | todo |
| [T-046](M5-director/T-046-local-app.md) | Aplikasi web lokal | SPEC-016 | T-041 | tinjau |
| [T-047](M5-director/T-047-cards.md) | Kartu produk dan video promo MALAS | SPEC-017 | T-027 | tinjau |
| [T-048](M5-director/T-048-writers-room.md) | Cerita berlapis yang ditulis model murah | SPEC-009 | T-027 | tinjau |
| [T-050](M5-director/T-050-cheap-model-crew.md) | Kru model murah dengan peran terpisah | SPEC-009 | T-048 | tinjau |
| [T-053](M5-director/T-053-english-keys.md) | Kunci JSON dan nama berkas berbahasa Inggris | SPEC-008 | T-027 | tinjau |
| [T-060](M5-director/T-060-writing-skill.md) | Keterampilan menulis untuk agen naskah | SPEC-009 | T-059 | tinjau |
| [T-061](M5-director/T-061-first-guided-episode.md) | Episode komedi pertama dengan panduan menulis | SPEC-009 | T-060 | tinjau |
| [T-062](M5-director/T-062-staged-director.md) | Sutradara bertahap yang selalu selesai | SPEC-025 | T-061 | tinjau |

## M6: Kebebasan dan pustaka

| Tiket | Judul | Spec | Butuh | Status |
|---|---|---|---|---|
| [T-033](M6-freedom/T-033-agent-modules.md) | Modul buatan agen dan kotak pasir | SPEC-011 | T-031 | tinjau |
| [T-034](M6-freedom/T-034-library.md) | Pustaka, pencarian, dan versi | SPEC-011 | T-033 | tinjau |

## M7: Juri dan mutu

| Tiket | Judul | Spec | Butuh | Status |
|---|---|---|---|---|
| [T-035](M7-quality/T-035-technical-checks.md) | Pemeriksaan teknis dan frame acuan | SPEC-012 | T-032 | tinjau |
| [T-036](M7-quality/T-036-taste-benchmark.md) | Patokan selera pemilik | SPEC-012 | T-032 | tinjau |
| [T-037](M7-quality/T-037-viewer.md) | Model sebagai penonton | SPEC-012 | T-036 | tinjau |
| [T-049](M7-quality/T-049-ember-episode-defects.md) | Perbaiki cacat yang lolos dari pemeriksa | SPEC-012 | T-035 | todo |

## M8: Uji matang dan rilis

| Tiket | Judul | Spec | Butuh | Status |
|---|---|---|---|---|
| [T-038](M8-release/T-038-thirty-stories.md) | Jalankan 30 cerita uji | SPEC-013 | T-034, T-035, T-037 | todo |
| [T-039](M8-release/T-039-release.md) | Siap dipasang orang lain | SPEC-013 | T-038 | todo |
| [T-063](M8-release/T-063-windows-installer.md) | Pemasang Windows dan rilis pertama | SPEC-026 | T-062 | tinjau |

## M9: Studio aset dan studio seri

| Tiket | Judul | Spec | Butuh | Status |
|---|---|---|---|---|
| [T-051](M9-studio/T-051-asset-studio.md) | Studio aset | SPEC-018 | T-046 | tinjau |
| [T-052](M9-studio/T-052-series-studio.md) | Studio seri | SPEC-019 | T-046 | tinjau |
| [T-054](M9-studio/T-054-style-studio.md) | Studio gaya | SPEC-020 | T-051 | tinjau |
