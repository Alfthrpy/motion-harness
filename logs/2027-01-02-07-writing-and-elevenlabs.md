# 2027-01-02-07: keterampilan menulis dan ElevenLabs

## Posisi sekarang
- Tiket: T-060
- Terakhir berhasil: panduan menulis terpasang dan diuji buta; satu episode direkam dengan ElevenLabs `eleven_v3`
- Sedang dicoba: -
- Langkah berikutnya: Muse membuat satu episode utuh memakai `guides/writing.md`

## Catatan
- Kunci ElevenLabs di cloud disuntikkan proxy; jalankan dengan `ELEVENLABS_API_KEY=proxy-injected`.
- Paket gratis menolak semua suara library lewat API (402), termasuk semua suara Indonesia. Suara bawaan bisa.
- `eleven_v3` menerima arahan akting dalam kurung siku. Emosi baris dikirim sebagai arahan dan dibuang dari waktu per kata.
- Kunci yang hanya boleh berbicara dulu dilaporkan "belum siap"; sekarang diterima.
- `cost.json` masih berkunci `panggilan` sisa penggantian nama, sehingga panggilan pertama selalu gagal. Sudah dibetulkan.

## Keputusan pemilik
- Mencoba ElevenLabs.

## Belum / jebakan
- Hasil paket gratis tidak boleh dipakai komersial (`docs/licenses.md`).
- `tools/crew.py` masih memakai resepnya sendiri, belum panduan menulis.
