---
id: T-031
judul: Alat agen lewat MCP dan CLI
milestone: M5
spec: SPEC-010
butuh: T-027, T-008
status: tinjau
---
# T-031: Alat agen lewat MCP dan CLI

Spec: [SPEC-010 Alat agen](../../specs/M5-director/SPEC-010-agent-tools.md)

## Kriteria selesai
- [x] Semua alat di SPEC-010 berjalan dengan perilaku sama di MCP dan CLI
- [x] Agen yang konteksnya dihapus di tengah jalan bisa menyelesaikan video
- [x] Ukuran jawaban tiap alat dibatasi dan diuji

## Bukti
- `tests/py/test_mcp.py` dan `test_search_answers_are_limited`.
- Ingatan Ember dihapus setelah langkah 6; ia melanjutkan sampai MP4 (`docs/research/model-trials/agent-janji-tetangga.jsonl`). Awalnya ia menulis ulang arahan karena tidak bisa membacanya kembali; kini `start(id)` mengembalikannya.
