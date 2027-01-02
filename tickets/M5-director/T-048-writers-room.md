---
id: T-048
judul: Cerita berlapis yang ditulis model murah
milestone: M5
spec: SPEC-009
butuh: T-027
status: tinjau
---
# T-048: Cerita berlapis yang ditulis model murah

Spec: [SPEC-009 Cerita dan kamera](../../specs/M5-director/SPEC-009-story-and-camera.md)

## Kriteria selesai
- [x] `tools/script.py` menulis beberapa versi, dibaca pembaca tanpa konteks, lalu direvisi dan diberi komedi
- [x] Naskah panjang sampai utuh ke agen sutradara dan tidak bisa berubah kata
- [x] Satu episode 150 detik, 5 adegan, 5 tokoh, ditulis dan disutradarai Muse Ember 1.1 sampai draf MP4
- [x] `tools/premise.py` mengadu banyak ide sebelum menulis, dan cerita pendek (`--seconds` di bawah 90) tidak diberi aturan cerita panjang
- [ ] **[pemilik]** Ceritanya bisa diikuti dan lucu

## Bukti
- `video/episode-ember/script.txt` dan `direction.json`; jejak di `docs/research/model-trials/`.
- Tes: `test_script_by_number`, `test_long_script_reaches_agent_whole`.
- Tes: `test_premise_with_one_broken_leg_drops`, `test_short_story_does_not_get_long_story_shape`.
- Cacat yang masih ada: [docs/defects/episode-ember.md](../../docs/defects/episode-ember.md).
