---
id: T-044
judul: Musik per adegan yang mengikuti kata
milestone: M4
spec: SPEC-015
butuh: T-043
status: blocked
---
# T-044: Musik per adegan yang mengikuti kata

Spec: [SPEC-015 Musik latar](../../specs/M4-suara/SPEC-015-musik.md)

## Kriteria selesai
- [x] `musik` di tingkat adegan benar-benar dipakai
- [x] `masuk`, `henti`, `naik`, dan `turun` tepat pada katanya
- [x] Pergantian jatuh di ketukan dan lagu punya penutup
- [ ] Model murah memakainya dengan sah pada 10 cerita

## Bukti
- `pytest tes/py/test_musik.py`: waktu perintah cocok dengan katanya, henti benar-benar hening, lagu meredup sebelum video habis.
- `contoh/kopi-utang.json` memakai `henti` sebelum kalimat terakhir, lalu `masuk`.
- Uji model murah pada 10 cerita belum dijalankan: batas biaya uji LLM sudah habis.
