# 004: Supaya hasil tiap pengguna berbeda

Tanggal: 2027-01-02. Pertanyaan: kalau dirilis ke publik, bagaimana supaya video antar pengguna tidak kembar?

## Uji sendiri
Permintaan yang sama ("ide video komedi 30 detik tentang utang teman") dikirim 10 kali untuk tiap cara, `muse-ember-1-1`, total Rp199,4.

| Cara | Pasangan tokoh berbeda | Tempat berbeda | Kata yang sama antar premis |
|---|---|---|---|
| Seperti sekarang: pilih dari pustaka | 3 dari 10 | 2 | 0,25 |
| Ditambah arah per akun, pustaka tetap | 9 dari 10 | 4 | 0,13 |
| Ditambah arah per akun, tokoh dan tempat baru | 10 dari 10 | 10 | 0,13 |

- Cara sekarang: 8 dari 10 memilih Raka dan Ayu, 8 dari 10 memilih kantor.
- Arah per akun: nada, latar, sudut pandang, dan permintaan memilih ide berpeluang kecil.
- Di cara kedua, 6 dari 10 memakai `kapal@1` karena hanya itu yang mendekati latar nelayan. Pustakanya yang membatasi.
- Batas uji: satu permintaan, 10 contoh per cara, hanya ide dan belum video. Daftar arahnya ditulis tangan. Lucu atau tidaknya belum dinilai pemilik.

## Bukti dari luar
- Ide AI menaikkan nilai tiap cerita tetapi membuat cerita antar penulis makin mirip ([Doshi dan Hauser](https://pmc.ncbi.nlm.nih.gov/articles/PMC11244532)).
- Ide dari 10 persona berbeda mengembalikan keragaman setara penulis tanpa AI ([Wan dan Kalman](https://arxiv.org/abs/2504.13868)).
- Meminta beberapa jawaban beserta peluangnya menaikkan keragaman tulisan kreatif 1,6 sampai 2,1 kali menurut penulisnya ([Verbalized Sampling](https://arxiv.org/abs/2510.01171)).
- Pengguna Vyond mengeluhkan hasil yang gampang dikenali dan tokoh yang itu-itu saja ([Capterra](https://www.capterra.com/p/182240/Vyond/reviews/?page=9)).
- YouTube tidak memonetisasi kanal yang videonya tampak dibuat dari templat atau terasa bisa ditukar satu sama lain ([kebijakan resmi](https://support.google.com/youtube/answer/1311392?hl=en)).

## Alat yang mungkin dipakai
Lisensi dibaca dari repo atau kartu modelnya pada tanggal di atas, kecuali disebut lain.

| Alat | Guna | Lisensi | Catatan |
|---|---|---|---|
| [See-through](https://github.com/shitagaki-lab/see-through) | Satu gambar tokoh menjadi lapisan | Kode Apache-2.0, model openrail++ | Sekitar 8 GB VRAM dengan kuantisasi. Khusus gaya anime. Tidak membuat rangka. |
| [Qwen-Image-Layered](https://huggingface.co/Qwen/Qwen-Image-Layered) | Gambar berlapis | Apache-2.0 | VRAM belum diperiksa |
| [FLUX.2 klein 4B](https://huggingface.co/black-forest-labs/FLUX.2-klein-4B), [Z-Image-Turbo](https://huggingface.co/Tongyi-MAI/Z-Image-Turbo) | Membuat gambar | Apache-2.0 | VRAM belum diperiksa |
| [TripoSG](https://github.com/VAST-AI-Research/TripoSG) | Gambar menjadi benda 3D | MIT | Minimal 8 GB. Tanpa warna. Penghapus latar bawaannya nonkomersial, harus diganti. |
| [Kimodo](https://github.com/nv-tlabs/kimodo) | Kalimat menjadi gerak 3D | Kode Apache-2.0, model NVIDIA Open Model | Harus diubah ke rangka 2D. Belum dicoba. |
| [100STYLE](https://zenodo.org/records/8127870) | Cara berjalan berbagai watak | CC BY 4.0 (dari hasil pencarian) | Wajib mencantumkan nama |
| Kenney, Quaternius, KayKit | Benda 3D low poly | CC0 (dari situs pihak ketiga) | Periksa lagi sebelum dipasang |
