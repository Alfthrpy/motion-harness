---
id: SPEC-022
judul: Dunia
milestone: M10
status: draf
---
# SPEC-022: Dunia

Satu dunia = satu kanal: tokoh, tempat, gaya, dan cara bercerita. Disimpan di `worlds/<id>.json`; yang sedang dipakai di `worlds/active.json` (tidak di-commit).

## Alur pemilik
1. Halaman depan menawarkan "Buat duniamu sendiri" selama belum ada dunia.
2. Lima isian bebas, semuanya boleh kosong ([SPEC-023](SPEC-023-open-forms.md)). Kode mengundi bahan, model menyusun tiga arah, pemilik memilih satu.
3. Model menulis suara kanal dan orang-orangnya, 0 sampai 6; kode merakit rupanya, memilih suara yang berbeda, dan membuat gaya.
4. Dengan Blender, tiga tempat dipanggang. Tanpa Blender, tempat contoh dicat dengan warna dunia, dan halaman mengatakannya.
5. Pemilik mengacak, mengubah, menambah, atau mengeluarkan, lalu menekan "Pakai dunia ini".

## Kenapa bahannya diundi kode
Model yang ditanya "apa ide bagus" menjawab hal yang sama kepada semua orang ([riset 004](../../docs/research/004-diversity.md)). Undian tempat, hubungan, sumber masalah, sudut cerita, dan nada dilakukan kode; keinginan pemilik selalu menang.

## Lingkup
- `world.limited` menyaring tokoh dan tempat yang dilihat agen. Dunia tanpa tempat memakai tempat contoh.
- Video dan seri menyimpan dunianya sendiri dan prosesnya membawa `PANGGUNG_WORLD`, jadi mengganti dunia di tengah jalan tidak mengubah pekerjaan yang sedang berlangsung. Video lama tetap memakai tokoh contoh.
- Permintaan video mendapat suara dunia, dua belas judul terakhir agar tidak diulang, dan satu bumbu yang diundi dari id video.
- Naskah pemilik tidak diberi bumbu atau suara dunia.
- Aset baru dari studio masuk ke dunia yang dipakai.

## Aturan
- Mengubah rupa tokoh menimpa kartunya selama belum tampil di video atau seri; sesudahnya dibuat versi baru.
- Menghapus dunia tidak menghapus tokoh, tempat, gaya, atau video.

## Syarat rilis
`test_twenty_owners_who_ask_for_the_same_cast_get_different_people`, ditambah uji nyata: beberapa pemilik meminta video yang sama dan hasilnya tidak berbagi tokoh maupun tempat.
