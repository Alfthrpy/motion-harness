---
id: T-050
judul: Kru model murah dengan peran terpisah
milestone: M5
spec: SPEC-009
butuh: T-048
status: tinjau
---
# T-050: Kru model murah dengan peran terpisah

Spec: [SPEC-009 Cerita dan kamera](../../specs/M5-director/SPEC-009-story-and-camera.md)

## Kriteria selesai
- [x] Juri boleh menolak naskah dan membandingkannya dengan naskah yang disukai pemilik
- [x] Posisi, akting, dan kamera dikerjakan peran berbeda yang tidak bisa mengubah bagian lain
- [x] Peran penonton melihat gambar sebelum render
- [x] Tiap tahap tersimpan dan bisa dilanjutkan
- [ ] **[pemilik]** Episode yang dibuat kru layak ditonton

## Bukti
- Tes: `tests/py/test_crew.py`.
- Jejak: `docs/research/model-trials/crew-episode-lima.jsonl`.
- Sebab pembagian peran: [docs/defects/episode-empat.md](../../docs/defects/episode-empat.md).
