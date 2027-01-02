---
id: SPEC-007
judul: Suara dan waktu
milestone: M4
status: draf
---
# SPEC-007: Suara dan waktu

Audio adalah jam untuk semua gerak. Penyedia suara bisa diganti tanpa mengubah bagian lain (ADR-003).

## Kontrak penyedia
Masukan: daftar baris (`text`, `characters`, `emotion`, `tempo`, `gap`, `spelling`). Keluaran:

```json
{"provider": "dalang",
 "lines": [{"indeks": 0, "wav": "out/a1.wav", "durasi_ms": 1840,
            "words": [{"text": "Lho", "mulai_ms": 30, "selesai_ms": 260}],
            "sumber_waktu": "penyedia", "warnings": []}]}
```

- Setiap penyedia menyatakan kemampuannya: waktu kata, emosi, bahasa, batas karakter, lokal atau awan, berbayar atau gratis.
- Arahan yang tidak didukung diabaikan dengan peringatan, bukan galat.
- Kata yang dikembalikan selalu kata **naskah asli**, bukan hasil dengar Whisper.

## Penyedia
| Nama | Jenis | Waktu kata |
|---|---|---|
| `dalang` (bawaan) | Lokal, gratis | Dari Whisper di dalang |
| `elevenlabs` | Awan, berbayar | Dirakit dari waktu per karakter |
| lainnya | Menyusul | Dari penyedia, atau dicari dengan Whisper |

## Pemasangan untuk pengguna
1. Salin `.env.example` menjadi `.env`, lalu isi satu baris, misalnya `ELEVENLABS_API_KEY=`.
2. Agen menjalankan `voice check`. Hasilnya: penyedia siap, kunci salah, kuota kurang, atau belum terpasang, beserta langkah memperbaikinya.
3. Agen mengambil daftar suara, mengusulkan suara tiap tokoh, membuat contoh pendek, dan menyimpan pilihan pemilik di kartu tokoh.

## Aturan kunci dan biaya
- Nilai kunci tidak pernah dicetak, dicatat, dikirim ke LLM, atau diminta lewat percakapan.
- Penyedia dipilih per video. Kunci yang terpasang saja tidak membuat layanan berbayar dipakai.
- Sebelum panggilan awan: tampilkan jumlah karakter yang belum ada di cache. Batas karakter per video bisa diatur; bila terlampaui, berhenti dan bertanya.
- Gagal di tengah: coba ulang untuk gangguan sementara, lalu berhenti. Tidak pindah penyedia diam-diam.
- Cache memakai sidik dari penyedia, model, suara, teks, dan pengaturan.

## Turunan waktu
- **Mulut:** bentuk dasar mengikuti bunyi dan tenaga suara, tertutup pada bunyi m, b, p.
- **Subtitle:** 1-3 kata, tidak menutupi wajah atau benda penting.
- **Campuran:** suara ruangan, langkah, benda, musik yang turun saat ada dialog, dan hening yang disengaja. Target awal -14 LUFS.
