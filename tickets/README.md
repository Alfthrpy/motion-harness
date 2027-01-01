# Papan tiket

Dibuat oleh `python3 alat/proyek.py papan`. Jangan disunting; ubah status di file tiket.

## M0: Gerbang: jawab risiko terbesar

| Tiket | Judul | Spec | Butuh | Status |
|---|---|---|---|---|
| [T-001](M0-gerbang/T-001-lingkungan.md) | Siapkan lingkungan dan pemeriksa kelengkapan | SPEC-001 | - | tinjau |
| [T-002](M0-gerbang/T-002-uji-nengok.md) | Uji nengok satu tokoh di set 3D | SPEC-001 | T-001 | tinjau |
| [T-003](M0-gerbang/T-003-adu-renderer.md) | Adu renderer Three.js dan Blender | SPEC-001 | T-002 | tinjau |
| [T-004](M0-gerbang/T-004-ukur-model.md) | Ukur kemampuan DeepSeek dan Muse Ember per peran | SPEC-001 | T-001 | tinjau |
| [T-005](M0-gerbang/T-005-arah-gaya.md) | Tiga arah gaya visual | SPEC-001 | T-002 | tinjau |
| [T-006](M0-gerbang/T-006-tutup-gerbang.md) | Tutup gerbang M0 | SPEC-001 | T-003, T-004, T-005 | tinjau |

## M1: Kitab gaya dan render

| Tiket | Judul | Spec | Butuh | Status |
|---|---|---|---|---|
| [T-007](M1-gaya-render/T-007-inti-render.md) | Inti render per frame | SPEC-002 | T-006 | tinjau |
| [T-008](M1-gaya-render/T-008-render-paralel.md) | Render paralel, lanjut, dan sebagian | SPEC-002 | T-007 | tinjau |
| [T-009](M1-gaya-render/T-009-kitab-gaya.md) | Kitab gaya versi 1 | SPEC-003 | T-006 | tinjau |
| [T-010](M1-gaya-render/T-010-shader.md) | Garis, bahan, dan cahaya tokoh | SPEC-003 | T-007, T-009 | tinjau |
| [T-011](M1-gaya-render/T-011-lensa-warna.md) | Lensa dan warna akhir | SPEC-003 | T-010 | tinjau |

## M2: Tokoh dan akting

| Tiket | Judul | Spec | Butuh | Status |
|---|---|---|---|---|
| [T-012](M2-tokoh/T-012-kartu-tokoh.md) | Format kartu tokoh dan lembar tokoh | SPEC-004 | T-010 | tinjau |
| [T-013](M2-tokoh/T-013-ekspresi.md) | Wajah dan ekspresi | SPEC-004 | T-012 | tinjau |
| [T-014](M2-tokoh/T-014-mesin-gerak.md) | Mesin gerak dasar | SPEC-005 | T-012 | tinjau |
| [T-015](M2-tokoh/T-015-kontak.md) | Jalan, duduk, dan memegang benda | SPEC-005 | T-014 | tinjau |
| [T-016](M2-tokoh/T-016-rangkaian.md) | Bahasa rangkaian gerak | SPEC-005 | T-014 | tinjau |
| [T-017](M2-tokoh/T-017-pemeran.md) | Pemeran awal | SPEC-004 | T-013, T-015 | tinjau |

## M3: Pabrik set

| Tiket | Judul | Spec | Butuh | Status |
|---|---|---|---|---|
| [T-018](M3-set/T-018-penyusun-denah.md) | Penyusun denah dari hubungan | SPEC-006 | T-006 | tinjau |
| [T-019](M3-set/T-019-modul-set.md) | Modul, bahan, dan properti dasar | SPEC-006 | T-009 | tinjau |
| [T-020](M3-set/T-020-rakit-panggang.md) | Perakitan dan pemanggangan di Blender | SPEC-006 | T-018, T-019 | tinjau |
| [T-021](M3-set/T-021-set-awal.md) | Lima set awal, termasuk non-ruangan | SPEC-006 | T-020 | tinjau |

## M4: Suara dan waktu

| Tiket | Judul | Spec | Butuh | Status |
|---|---|---|---|---|
| [T-022](M4-suara/T-022-kontrak-dalang.md) | Kontrak penyedia dan dalang | SPEC-007 | T-001 | tinjau |
| [T-023](M4-suara/T-023-elevenlabs.md) | Penyedia ElevenLabs cukup dengan API key | SPEC-007 | T-022 | tinjau |
| [T-024](M4-suara/T-024-pilih-suara.md) | Pemilihan suara tokoh oleh agen | SPEC-007 | T-023, T-012 | tinjau |
| [T-025](M4-suara/T-025-mulut-subtitle.md) | Mulut dan subtitle | SPEC-007 | T-022, T-013 | tinjau |
| [T-026](M4-suara/T-026-campuran.md) | Efek suara, ruangan, musik, dan campuran | SPEC-007 | T-022 | tinjau |
| [T-043](M4-suara/T-043-adu-musik.md) | Uji buta sumber musik | SPEC-015 | T-026 | doing |
| [T-044](M4-suara/T-044-musik-ikut-cerita.md) | Musik per adegan yang mengikuti kata | SPEC-015 | T-043 | blocked |
| [T-045](M4-suara/T-045-pustaka-campuran-musik.md) | Pustaka musik dan campuran baru | SPEC-015 | T-044 | blocked |

## M5: Sutradara

| Tiket | Judul | Spec | Butuh | Status |
|---|---|---|---|---|
| [T-027](M5-sutradara/T-027-pemeriksa-arahan.md) | Skema dan pemeriksa arahan | SPEC-008 | T-014, T-022 | tinjau |
| [T-028](M5-sutradara/T-028-penjaga-naskah.md) | Penjaga naskah pemilik | SPEC-008 | T-027 | tinjau |
| [T-029](M5-sutradara/T-029-kamera.md) | Kamera dan komposisi | SPEC-009 | T-027, T-021 | tinjau |
| [T-030](M5-sutradara/T-030-cerita.md) | Cerita, reaksi, dan ingatan pola | SPEC-009 | T-027 | tinjau |
| [T-031](M5-sutradara/T-031-alat-agen.md) | Alat agen lewat MCP dan CLI | SPEC-010 | T-027, T-008 | tinjau |
| [T-032](M5-sutradara/T-032-video-pertama.md) | Video utuh pertama | SPEC-010 | T-017, T-024, T-025, T-026, T-029, T-030, T-031 | tinjau |
| [T-040](M5-sutradara/T-040-tinjauan-draf.md) | Halaman tinjauan dan catatan per baris | SPEC-014 | T-031 | tinjau |
| [T-041](M5-sutradara/T-041-gerbang-setuju.md) | Titik berhenti dan kunci persetujuan | SPEC-014 | T-040 | tinjau |
| [T-042](M5-sutradara/T-042-lapor-dan-selera.md) | Antrean cacat mesin dan ingatan selera | SPEC-014 | T-041 | todo |
| [T-046](M5-sutradara/T-046-aplikasi-lokal.md) | Aplikasi web lokal | SPEC-016 | T-041 | tinjau |
| [T-047](M5-sutradara/T-047-kartu.md) | Kartu produk dan video promo MALAS | SPEC-017 | T-027 | tinjau |
| [T-048](M5-sutradara/T-048-ruang-penulis.md) | Cerita berlapis yang ditulis model murah | SPEC-009 | T-027 | tinjau |
| [T-050](M5-sutradara/T-050-kru-model-murah.md) | Kru model murah dengan peran terpisah | SPEC-009 | T-048 | tinjau |

## M6: Kebebasan dan pustaka

| Tiket | Judul | Spec | Butuh | Status |
|---|---|---|---|---|
| [T-033](M6-kebebasan/T-033-modul-agen.md) | Modul buatan agen dan kotak pasir | SPEC-011 | T-031 | tinjau |
| [T-034](M6-kebebasan/T-034-pustaka.md) | Pustaka, pencarian, dan versi | SPEC-011 | T-033 | tinjau |

## M7: Juri dan mutu

| Tiket | Judul | Spec | Butuh | Status |
|---|---|---|---|---|
| [T-035](M7-mutu/T-035-periksa-teknis.md) | Pemeriksaan teknis dan frame acuan | SPEC-012 | T-032 | tinjau |
| [T-036](M7-mutu/T-036-patokan-selera.md) | Patokan selera pemilik | SPEC-012 | T-032 | tinjau |
| [T-037](M7-mutu/T-037-penonton.md) | Model sebagai penonton | SPEC-012 | T-036 | tinjau |
| [T-049](M7-mutu/T-049-cacat-episode-ember.md) | Perbaiki cacat yang lolos dari pemeriksa | SPEC-012 | T-035 | todo |

## M8: Uji matang dan rilis

| Tiket | Judul | Spec | Butuh | Status |
|---|---|---|---|---|
| [T-038](M8-matang/T-038-tiga-puluh-cerita.md) | Jalankan 30 cerita uji | SPEC-013 | T-034, T-035, T-037 | todo |
| [T-039](M8-matang/T-039-rilis.md) | Siap dipasang orang lain | SPEC-013 | T-038 | todo |
