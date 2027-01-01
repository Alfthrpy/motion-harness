# ADR-002: tech stack
Status: sementara. Renderer dikunci setelah T-003.

| Bagian | Pilihan | Alasan |
|---|---|---|
| Animasi dan render | JavaScript (modul ES biasa, tanpa langkah build), Three.js, Chromium headless | Frame bisa dihitung dari waktu; dugaan: model murah lebih lancar menulis kode web daripada API Blender |
| Pabrik set | Blender lewat Python, ekspor GLB | Cahaya dipanggang sekali, dipakai berkali-kali |
| Wajah dan tubuh tokoh | Vektor 2D yang dihitung dari sudut pandang | Nengok mulus tanpa berganti gambar |
| Suara | dalang atau penyedia awan (ADR-003) | Gratis sebagai bawaan, kualitas lebih tinggi bila ada kunci |
| Orkestrasi dan alat agen | Python dengan uv, MCP dan CLI | Sama dengan dalang |
| Gabung akhir | ffmpeg | Standar |
| Batas antar bahasa | File JSON berskema | Tiap bagian bisa diuji sendiri |

Catatan 2027-01-01: rencana awal memakai TypeScript. Diganti JavaScript biasa supaya modul buatan agen langsung berjalan di peramban tanpa kompilasi.

## Yang diadu di T-003
Shot yang sama dibuat dua kali: Three.js dengan cahaya panggang, dan Blender EEVEE langsung. Pemilik memilih secara buta. Dicatat juga waktu render dan berapa kali model murah berhasil mengubah shotnya.

Blender menang bila gambarnya jelas lebih disukai dan kecepatannya masih masuk target. Bila setara, pilih Three.js.

## Ditolak untuk sekarang
- **Model video generatif:** sulit mengunci tokoh, teks, dan revisi per baris.
- **HyperFrames atau Remotion sebagai inti:** prinsipnya dipakai, ketergantungannya tidak. Bisa ditinjau lagi sebagai pembungkus.
