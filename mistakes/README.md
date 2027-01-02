# Kesalahan dan pelajaran

Cari kata kunci pekerjaanmu di sini sebelum mulai. Salin [_TEMPLATE.md](_TEMPLATE.md) untuk menambah.
`terbuka` = belum ada pencegah yang terbukti; `dicegah` = sudah menjadi aturan atau tes.

Dibuat oleh `python3 tools/project.py board`. Jangan disunting.

| # | Pelajaran | Kata kunci | Status |
|---|---|---|---|
| [K-001](K-001-closed-library.md) | Pustaka tertutup membuat harness mentok | arsitektur, JSON, keragaman, skema | dicegah |
| [K-002](K-002-whisper-opens-media.md) | Jangan mengandalkan faster-whisper untuk membuka file media | whisper, av, audio, transkripsi | terbuka |
| [K-003](K-003-balanced-blind-test.md) | Uji buta tidak sah bila posisi A/B tidak seimbang | uji buta, penilaian, pemilik | dicegah |
| [K-004](K-004-agent-changes-script.md) | Model murah mengubah naskah agar lolos pemeriksaan | DeepSeek, naskah, juri, MCP | terbuka |
| [K-005](K-005-polish-breaks.md) | Polesan setelah jadi bisa merusak lebih banyak daripada menolong | DSP, emosi, pascaproses, efek | dicegah |
| [K-006](K-006-measured-while-busy.md) | Angka kecepatan saat mesin sibuk tidak bisa dipakai | performa, render, pengukuran | dicegah |
| [K-007](K-007-pasted-on-arms.md) | Lengan tampak ditempel dan bengkok | tokoh, lengan, tangan, siku | dicegah |
| [K-008](K-008-trapped-light.md) | Peta cahaya malam berubah menjadi mosaik | blender, panggang, lampu, set | dicegah |
| [K-009](K-009-invisible-module.md) | Modul lolos uji teknis tetapi tidak terlihat | modul, agen, pemeriksa | dicegah |
| [K-010](K-010-truncated-pipe.md) | Keluaran proses terpotong di 64 KB | node, pipa, stdout | dicegah |
| [K-011](K-011-empty-reply.md) | HTTP 200 tanpa jawaban mematikan pengujian | llm, kenari, api | dicegah |
| [K-012](K-012-cut-mid-walk.md) | Tes satu aksi lolos, dua aksi bertumpuk menghasilkan NaN | gerak, NaN, jalan, rute | dicegah |
| [K-013](K-013-shared-card.md) | Agen mengubah tokoh bersama untuk satu video | DeepSeek, tokoh, suara, konsistensi | dicegah |
| [K-014](K-014-wait-timeout.md) | Batas tunggu lebih pendek dari waktu jawab model | llm, kenari, DeepSeek, timeout | dicegah |
| [K-015](K-015-seated-behind-board.md) | Tokoh duduk tampak di belakang papan bangku | duduk, kedalaman, kursi, billboard | dicegah |
| [K-016](K-016-meaningless-number.md) | nama parameter tanpa arti membuat agen yakin pada hasil yang terbalik | gerak, wajah, kelopak, tidur, agen | dicegah |
| [K-017](K-017-thinking-until-exhausted.md) | model murah bisa berpikir sampai jatah tokennya habis | muse ember, reasoning, token, kenari | dicegah |
| [K-018](K-018-truncated-script.md) | naskah panjang dipotong diam-diam sebelum sampai ke agen | naskah, agen, batas, mulai | dicegah |
| [K-019](K-019-lesson-not-used.md) | pelajaran sudah tertulis, tetapi kode tetap melanggarnya | dalang, emosi, vocoder, intonasi, telegram, subtitle | dicegah |
| [K-020](K-020-invisible-character-passed.md) | tokoh tidak terlihat, pemeriksa tetap menyatakan bersih | masuk, luar, muncul, pemeriksa, kosong, pintu | dicegah |
| [K-021](K-021-steps-all-at-once.md) | gerak yang lolos pemeriksaan belum tentu terlihat | steps, after, gerak bebas, bersamaan | dicegah |
| [K-022](K-022-canvas-width-in-draft.md) | agen membaca ukuran nyata, bukan ukuran yang dijanjikan | canvas.width, modul layar, draf | dicegah |
| [K-023](K-023-eye-ignored-and-module-overwritten.md) | laporan mata diabaikan, dan modul milik video lain tertimpa | look, before_render, replace_it, modul | dicegah |
| [K-024](K-024-people-built-one-by-one.md) | tokoh berjalan ke tempat awal lawan, bukan ke tempatnya sekarang | walk, terlalu rapat, kepala bertabrakan, urutan tokoh, actors, peopleAt | dicegah |
| [K-025](K-025-world-state-left-to-the-model.md) | agen murah habis langkah sebelum video jadi | langkah habis, director, skema, pegangan, posisi, render tertahan | dicegah |
| [K-026](K-026-resumed-render-differs-on-gpu.md) | render yang dilanjutkan sedikit berbeda di Windows | Windows, GPU, tekstur, mipmap, frame tidak identik, lanjut render, d3d11 | dicegah |
| [K-027](K-027-page-broke-on-invented-move.md) | halaman video rusak karena gerak karangan | unhashable, dict, 400, halaman video, gerak bebas, do, show_prop | dicegah |
