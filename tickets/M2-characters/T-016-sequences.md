---
id: T-016
judul: Bahasa rangkaian gerak
milestone: M2
spec: SPEC-005
butuh: T-014
status: tinjau
---
# T-016: Bahasa rangkaian gerak

Spec: [SPEC-005 Mesin gerak](../../specs/M2-characters/SPEC-005-motion-engine.md)

## Kriteria selesai
- [x] Lima gerakan yang tidak ada di daftar dibuat dari rangkaian saja
- [x] Model murah membuat minimal 3 dari 5 tanpa bantuan

## Bukti
- DeepSeek membuat 10 gerak dari rangkaian saja, 30 dari 30 percobaan sah (`docs/research/model-trials/gesture-deepseek.jsonl`). Sah berarti tidak meloncat dan dalam batas sendi.
