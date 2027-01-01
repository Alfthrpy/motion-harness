---
id: SPEC-003
judul: Kitab gaya
milestone: M1
status: draf
---
# SPEC-003: Kitab gaya

Satu sumber kebenaran untuk tampilan. Semua aset dan shader membacanya.

## Isi
| Bagian | Yang diatur |
|---|---|
| Warna | Palet inti, warna kulit, aksen, pasangan terlarang |
| Garis | Tebal relatif terhadap tokoh, variasi tebal, warna, kapan dipakai di set |
| Bentuk | Proporsi, sudut bulat atau tajam, tingkat detail |
| Bahan | Kertas, kayu, kain, kaca; tekstur dan kilapnya |
| Cahaya | Arah utama, rasio terang gelap, warna bayangan, bayangan kontak di kaki |
| Kamera | Panjang lensa, kedalaman fokus, blur |
| Akhir | Warna akhir, grain, bloom, vinyet, beserta batas maksimumnya |
| Huruf | Subtitle, papan nama, layar |
| Larangan | Contoh visual generik yang tidak boleh muncul |

## Aturan
- **Suasana** (pagi, sore, tegang, malam) adalah variasi dari gaya yang sama. Agen memilih suasana, bukan membuat gaya.
- Garis tokoh tetap terbaca saat kamera jauh dan tidak berkedip saat bergerak.
- Tokoh 2D menerima cahaya dan warna ruangan, supaya tidak tampak seperti tempelan.
- Setiap efek akhir dibandingkan dengan versi tanpa efek (K-005).
- Proyek bisa memiliki beberapa kitab gaya, tetapi satu video memakai satu.
