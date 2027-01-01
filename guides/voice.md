# Suara

- Bawaan: `dalang`, gratis, berjalan di PC. `voice("suggest", character="raka@1")` memberi tiga usulan dan contoh.
- ElevenLabs: pemilik mengisi `ELEVENLABS_API_KEY` di file `.env`. Kamu tidak perlu tahu nilainya dan jangan memintanya di percakapan. Periksa dengan `voice("check")`.
- Kenari (Gemini TTS atau ElevenLabs): memakai kunci LLM yang sama, tetapi memotong saldo, bukan paket. Model diatur lewat `KENARI_TTS_MODEL`.
- Pindah penyedia: tulis `"suara": {"penyedia": "elevenlabs", "batas_karakter": 2000}` di arahan. Bagian lain tidak berubah.
- Sebelum memakai penyedia berbayar, jalankan `voice("cost", id)`. Jangan menaikkan `batas_karakter` tanpa izin pemilik.
- Suara dalang dikirim polos: `emosi` mengatur wajah, bukan nada, dan `tekan` tidak mengolah suara. Intonasi datang dari kalimat yang utuh dan tanda bacanya, jadi tulis "Soalnya utang kopi kamu belum dibayar.", bukan "Utang. Belum lunas."
- Kata yang salah ucap: `"ejaan": {"WiFi": "waifai"}`. Subtitle tetap memakai tulisan asli.
