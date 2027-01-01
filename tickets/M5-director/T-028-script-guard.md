---
id: T-028
judul: Penjaga naskah pemilik
milestone: M5
spec: SPEC-008
butuh: T-027
status: tinjau
---
# T-028: Penjaga naskah pemilik

Spec: [SPEC-008 Bahasa arahan](../../specs/M5-director/SPEC-008-direction.md)

## Kriteria selesai
- [x] Perubahan satu kata pun terdeteksi, tetapi perbedaan tanda baca yang sah tidak
- [x] Tugas yang dulu gagal di dalang diulang dan hasilnya dicatat

## Bukti
- `test_owner_script` dan `test_owner_script_is_locked`.
- Tugas wifi kantin diulang penuh oleh DeepSeek (`docs/research/model-trials/agent-wifi-kantin.jsonl`): kedelapan baris naskah utuh sampai MP4.
