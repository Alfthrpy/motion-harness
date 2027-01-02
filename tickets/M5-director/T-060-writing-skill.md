---
id: T-060
judul: Keterampilan menulis untuk agen naskah
milestone: M5
spec: SPEC-009
butuh: T-059
status: tinjau
---
# T-060: Keterampilan menulis untuk agen naskah

Spec: [SPEC-009 Cerita dan kamera](../../specs/M5-director/SPEC-009-story-and-camera.md)

## Kriteria selesai
- [x] Paper StoryScope dibaca penuh, dengan batas berlakunya untuk drama pendek
- [x] `guides/writing.md` dipakai agen bawaan, MCP, dan `tools/script.py`
- [x] Dibandingkan buta dengan dan tanpa panduan, pada ide yang tidak dipakai menyetel
- [x] Pelajaran yang diucapkan di akhir mendapat catatan otomatis
- [ ] **[pemilik]** Naskahnya lebih enak ditonton

## Bukti
- Analisis dan angka: `docs/research/005-ai-fiction-habits.md`
- Jejak: `docs/research/model-trials/writing-v1.jsonl`, `writing-v2.jsonl`
- Tes: `test_spoken_lesson_at_the_end_is_noted`, `test_writing_guide_replaces_the_old_plan_and_can_be_left_out`, `test_reader_must_quote_the_script`
