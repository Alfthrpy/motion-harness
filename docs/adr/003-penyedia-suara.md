# ADR-003: suara bisa memakai banyak penyedia
Status: diterima (permintaan pemilik, 2027-01-01)

## Konteks
Pemilik ingin dalang sebagai opsi gratis dan layanan lain, misalnya ElevenLabs, sebagai pilihan. Pengguna cukup mengisi API key; agen mengerjakan sisanya.

## Keputusan
- Semua penyedia memenuhi satu kontrak: teks dan suara masuk; WAV dan waktu tiap kata keluar (SPEC-007). Bagian lain tidak tahu penyedia mana yang dipakai.
- Bawaan: `dalang`. Penyedia awan pertama: `elevenlabs`.
- Pengguna mengisi `.env`, misalnya `ELEVENLABS_API_KEY=...`. Agen hanya melihat status "terpasang" atau "belum", tidak pernah nilainya.
- **Kunci yang terpasang tidak otomatis dipakai.** Penyedia dipilih per proyek video, karena layanan awan menghabiskan kuota dan mengirim naskah ke luar.
- Satu video memakai satu penyedia. Bila gagal di tengah, berhenti dan lapor; jangan diam-diam pindah, karena suara tokoh akan berubah.
- Audio disimpan di cache berdasarkan teks, suara, dan pengaturan, sehingga merender ulang tidak membayar lagi.

## Akibat
- Kartu tokoh menyimpan pasangan suara untuk tiap penyedia, misalnya dalang `M2` dan satu `voice_id` ElevenLabs.
- Penyedia tanpa waktu kata tetap bisa dipakai: waktunya dicari dengan Whisper.
- Perlu perkiraan jumlah karakter dan batas biaya sebelum panggilan berbayar.
