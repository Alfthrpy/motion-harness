# Suara

- Bawaan: `dalang`, gratis, berjalan di PC. `voice("suggest", character="raka@1")` memberi tiga usulan dan contoh.
- ElevenLabs: pemilik mengisi `ELEVENLABS_API_KEY` di file `.env`. Kamu tidak perlu tahu nilainya dan jangan memintanya di percakapan. Periksa dengan `voice("check")`.
- Kenari (Gemini TTS atau ElevenLabs): memakai kunci LLM yang sama, tetapi memotong saldo, bukan paket. Model diatur lewat `KENARI_TTS_MODEL`.
- Pindah penyedia: tulis `"voice": {"provider": "elevenlabs", "character_limit": 2000}` di arahan. Bagian lain tidak berubah.
- Sebelum memakai penyedia berbayar, jalankan `voice("cost", id)`. Jangan menaikkan `character_limit` tanpa izin pemilik.
- Suara dalang dikirim polos: `emotion` mengatur wajah, bukan nada, dan `stress` tidak mengolah suara. Intonasi datang dari kalimat yang utuh dan tanda bacanya, jadi tulis "Soalnya utang kopi kamu belum dibayar.", bukan "Utang. Belum lunas."
- Kata yang salah ucap: `"spelling": {"WiFi": "waifai"}`. Subtitle tetap memakai tulisan asli.
