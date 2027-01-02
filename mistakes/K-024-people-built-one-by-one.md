# K-024: tokoh berjalan ke tempat awal lawan, bukan ke tempatnya sekarang
Status: dicegah
Kata kunci: walk, terlalu rapat, kepala bertabrakan, urutan tokoh, actors, peopleAt

## Gejala
Tokoh berhenti menempel di badan orang yang dituju, atau berhenti terlalu jauh untuk memberi benda. Agen memindahkan titik berulang kali dan tetap salah.

## Penyebab
Mesin menerapkan semua kejadian satu tokoh sebelum tokoh berikutnya dibuat. Tokoh yang ditulis lebih dulu hanya melihat tempat awal tokoh sesudahnya. Hasilnya bergantung pada urutan daftar tokoh.

## Pencegahan
Kejadian semua tokoh dan benda diterapkan menurut satu urutan waktu (`engine/scene.js`). Berhenti di depan orang juga menghindari orang ketiga dan mengikuti panjang lengan. Tes: `whoever walks to a person finds them where they are by then` di `tests/js/render.test.js`.

## Asal
T-062
