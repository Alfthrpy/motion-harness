"""Background songs, hand-written as data. music.py plays them.

Melody: "pitch:beats", r means a rest. Chords: one per bar. Accompaniment pattern: one letter per half beat;
digit = n-th note of the chord, x = the whole chord, - = held, . = silent. Bass pattern: 1 root, 3 third, 5 fifth, 8 octave. Drum pattern: x loud, o soft.
Accompaniment: (instrument, kind, pattern, strength, sections it plays in; "" means all, "i" the intro).
"""
MOODS = {"lucu": "konyol, salah paham, akal-akalan", "santai": "obrolan ringan, sehari-hari", "riang": "semangat, pamer, kabar baik", "tegang": "ancaman, hitungan mundur, hampir ketahuan",
           "sedih": "kehilangan, menyesal", "haru": "berdamai, pulang, perhatian kecil", "misteri": "mengendap-endap, curiga, mencari tahu"}

SONGS = {
    "akal_bulus": {"suasana": "lucu", "rasa": "tuba dan klarinet, seperti sulap gagal", "tempo": 112, "alat": "klarinet", "bagian": {
        "A": ("C C G7 G7 G7 G7 C C", "g4:.5 a4:.5 g4:.5 e4:.5 c5:1 r:1 | g4:.5 a4:.5 g4:.5 e4:.5 c4:1 r:1 | f4:.5 g4:.5 f4:.5 d4:.5 b4:1 r:1 | f4:.5 g4:.5 a4:.5 b4:.5 g4:1 r:1 | f4:.5 g4:.5 f4:.5 d4:.5 b4:1 r:.5 b4:.5 | d5:.5 c5:.5 b4:.5 a4:.5 g4:1 r:1 | e5:.5 d#5:.5 e5:.5 c5:.5 g4:1 a4:.5 b4:.5 | c5:1 g4:1 c5:1 r:1"),
        "B": ("F F C C D7 D7 G7 G7", "a4:1 c5:1 f5:1.5 e5:.5 | d5:.5 c5:.5 a4:1 r:2 | g4:1 c5:1 e5:1.5 d5:.5 | c5:.5 a4:.5 g4:1 r:2 | f#4:.5 a4:.5 d5:1 c5:.5 a4:.5 f#4:1 | a4:.5 c5:.5 a4:.5 f#4:.5 d4:1 r:1 | g4:.5 g#4:.5 a4:.5 a#4:.5 b4:1 d5:1 | g5:1 r:1 g4:1 r:1"),
        "akhir": ("G7 C", "b4:.5 d5:.5 c5:.5 b4:.5 g4:1 b4:1 | c5:.5 r:.5 g4:.5 r:.5 c5:2")},
        "iring": [("tuba", "bas", "1...5...", 0.9, ""), ("petik", "akor", "..x...x.", 0.55, ""), ("klaves", "pukul", "......x.", 0.44, "AB"), ("snar", "pukul", "..o...oo", 0.84, "B"), ("lonceng", "akor", "2.....1.", 0.16, "B")]},
    "kucing_oren": {"suasana": "lucu", "rasa": "fagot berjinjit, seperti kucing mencuri ikan", "tempo": 102, "ayun": 0.15, "alat": "fagot", "alat_B": "klarinet", "bagian": {
        "A": ("Gm Gm D7 D7 Gm Gm D7 Gm", "g3:1 a#3:.5 g3:.5 d4:1 r:1 | c#4:.5 d4:.5 a#3:.5 g3:.5 d3:1 r:1 | f#3:1 a3:.5 f#3:.5 c4:1 r:1 | b3:.5 c4:.5 a3:.5 f#3:.5 d3:1 r:1 | g3:1 a#3:.5 g3:.5 d4:1 r:.5 d4:.5 | f4:.5 e4:.5 d#4:.5 d4:.5 a#3:1 r:1 | c4:.5 a3:.5 f#3:.5 a3:.5 d3:1 f#3:1 | g3:1 r:1 g3:.5 r:1.5"),
        "B": ("Cm Cm Gm Gm A7 A7 D7 D7", "g4:1 d#4:1 c4:1.5 d4:.5 | d#4:.5 f4:.5 g4:1 r:2 | d4:1 a#3:1 g3:1.5 a3:.5 | a#3:.5 c4:.5 d4:1 r:2 | c#4:.5 e4:.5 g4:1 e4:.5 c#4:.5 a3:1 | a3:.5 c#4:.5 e4:1 g4:1 r:1 | f#4:.5 g4:.5 f#4:.5 d#4:.5 d4:1 c4:1 | a3:1 r:1 d4:1 r:1"),
        "akhir": ("D7 Gm", "d4:.5 c4:.5 a3:.5 f#3:.5 d3:1 f#3:1 | g3:.5 r:.5 d4:.5 r:.5 g3:2")},
        "iring": [("bas", "bas", "1...5...", 0.85, ""), ("petik", "akor", "..x...x.", 0.5, ""), ("marimba", "akor", "0.2.1.2.", 0.25, "B"), ("klaves", "pukul", "x.......", 0.3, "AB"), ("lonceng", "akor", ".......2", 0.15, "A")]},
    "sore_di_teras": {"suasana": "santai", "rasa": "petikan senar kecil dan vibrafon, duduk di teras", "tempo": 92, "ayun": 0.17, "alat": "vibra", "bagian": {
        "A": ("Fmaj7 Dm7 Gm7 C7 Fmaj7 Dm7 Gm7 C7", "a4:1.5 c5:.5 e5:1 c5:1 | d5:2 a4:1 r:1 | a#4:1.5 a4:.5 g4:1 d4:1 | e4:2 r:1 g4:.5 a#4:.5 | a4:1.5 c5:.5 e5:1 f5:1 | d5:1.5 c5:.5 a4:1 r:1 | a#4:1 d5:1 f5:1 d5:1 | c5:2 r:2"),
        "B": ("A#maj7 Am7 Gm7 C7 A#maj7 Am7 Gm7 C7", "d5:1 f5:1 a5:1.5 f5:.5 | e5:2 c5:1 r:1 | d5:1 a#4:1 g4:1.5 a#4:.5 | a#4:.5 g4:.5 e4:1 r:2 | d5:1 f5:1 a5:1 f5:1 | e5:1.5 c5:.5 a4:1 r:1 | g4:1 a#4:1 d5:1 f5:1 | e5:1 g5:1 c5:1 r:1"),
        "akhir": ("C7 Fmaj7", "a#4:1 g4:1 e4:1 g4:1 | a4:1 c5:1 f5:2")},
        "iring": [("dawai", "akor", "x..xx.x.", 0.55, ""), ("bas", "bas", "1--.5-5.", 0.8, ""), ("goyang_turun", "pukul", "x...x...", 0.4, "AB"), ("goyang_naik", "pukul", "..o...o.", 0.6, "AB"), ("snar_pinggir", "pukul", "..x...x.", 0.29, "B")]},
    "warung_pagi": {"suasana": "santai", "rasa": "piano dan suling, irama bossa", "tempo": 108, "alat": "suling_panjang", "bagian": {
        "A": ("Cmaj7 Cmaj7 Dm7 G7 Em7 A7 Dm7 G7", "e5:1.5 g5:.5 r:.5 e5:.5 d5:1 | e5:2 r:2 | f5:1.5 e5:.5 r:.5 d5:.5 a4:1 | b4:2 r:1 d5:1 | g5:1.5 f#5:.5 g5:1 b5:1 | a5:1.5 g5:.5 e5:1 c#5:1 | d5:1 f5:1 a5:1 f5:1 | d5:2 r:2"),
        "B": ("Fmaj7 Fm Em7 A7 Dm7 G7 Cmaj7 G7", "c5:1 e5:1 a5:1.5 g5:.5 | g#5:1.5 f5:.5 c5:2 | g5:1 e5:1 b4:1.5 d5:.5 | c#5:2 e5:1 r:1 | f5:.5 e5:.5 d5:1 a4:2 | b4:1 d5:1 f5:1 d5:1 | e5:3 r:1 | r:2 g4:1 b4:1"),
        "akhir": ("G7 Cmaj7", "d5:1 f5:1 d5:1 b4:1 | c5:1 e5:1 g5:2")},
        "iring": [("piano", "akor", "x-.x-.x-", 0.5, ""), ("bas", "bas", "1--55--5", 0.62, ""), ("simbal_tutup", "pukul", "oxoxoxox", 0.2, "AB"), ("snar_pinggir", "pukul", "x..x..x.", 0.38, ""), ("goyang_naik", "pukul", "oooooooo", 0.3, "B")]},
    "jalan_kaki": {"suasana": "riang", "rasa": "tepuk tangan, senar, dan suling, jalan pagi", "tempo": 126, "alat": "suling", "tebal": "lonceng", "bagian": {
        "A": ("G G C G Em C D D", "b4:1 d5:.5 b4:.5 g4:1 d5:1 | e5:.5 d5:.5 b4:1 r:2 | c5:1 e5:.5 c5:.5 g4:1 e5:1 | d5:.5 c5:.5 b4:1 r:2 | g5:1 f#5:.5 e5:.5 b4:1 e5:1 | e5:.5 d5:.5 c5:1 g4:1 c5:1 | a4:1 d5:1 f#5:1 e5:.5 f#5:.5 | d5:2 r:2"),
        "B": ("C D G Em C D G G", "e5:1.5 e5:.5 g5:1 e5:1 | f#5:1.5 d5:.5 a4:2 | b4:1 d5:1 g5:1 d5:1 | e5:1.5 g5:.5 b5:2 | c6:1 b5:.5 a5:.5 g5:1 e5:1 | f#5:1 a5:1 d5:1 f#5:1 | g5:2 d5:1 b4:1 | g4:2 r:2"),
        "akhir": ("D G", "d5:.5 e5:.5 f#5:.5 a5:.5 d5:1 f#5:1 | g5:.5 r:.5 d5:.5 r:.5 g5:2")},
        "iring": [("dawai", "akor", "x.xxx.xx", 0.5, ""), ("bas", "bas", "1...5.1.", 0.68, "AB"), ("tepuk", "pukul", "..x...x.", 0.4, ""), ("kajon_rendah", "pukul", "x...x.x.", 0.52, "AB"), ("kerincing", "pukul", "..o...o.", 0.16, "B")]},
    "pasar_minggu": {"suasana": "riang", "rasa": "marimba dan petikan selo, pasar ramai", "tempo": 116, "alat": "marimba", "bagian": {
        "A": ("D A Bm G D A G A", "f#5:.5 a5:.5 f#5:.5 d5:.5 a4:1 d5:1 | e5:.5 c#5:.5 e5:.5 a5:.5 e5:1 r:1 | d5:.5 f#5:.5 d5:.5 b4:.5 f#4:1 b4:1 | d5:.5 b4:.5 d5:.5 g5:.5 d5:1 r:1 | f#5:.5 a5:.5 f#5:.5 d5:.5 a5:1 f#5:1 | e5:.5 c#5:.5 a4:.5 c#5:.5 e5:1 r:1 | g5:.5 f#5:.5 e5:.5 d5:.5 b4:1 d5:1 | c#5:1 e5:1 a4:1 r:1"),
        "B": ("G A D Bm Em A D D", "b4:1 d5:1 g5:1.5 f#5:.5 | e5:1 c#5:1 a4:2 | f#5:1 d5:1 a5:1.5 g5:.5 | f#5:.5 e5:.5 d5:1 b4:2 | e5:.5 f#5:.5 g5:1 b5:1 g5:1 | a5:.5 g5:.5 e5:1 c#5:1 e5:1 | d5:1 f#5:1 a5:1 f#5:1 | d5:2 r:2"),
        "akhir": ("A D", "e5:.5 f#5:.5 g5:.5 e5:.5 c#5:1 e5:1 | d5:.5 r:.5 a4:.5 r:.5 d5:2")},
        "iring": [("petik_selo", "bas", "1..15.3.", 0.8, ""), ("petik", "akor", "..x..xx.", 0.45, ""), ("kajon_rendah", "pukul", "x..x..x.", 0.52, "AB"), ("kajon_tinggi", "pukul", "..x...x.", 0.4, "AB"), ("kabasa", "pukul", "oxoxoxox", 0.29, ""), ("suling", "akor", "2...1...", 0.18, "B")]},
    "jam_dinding": {"suasana": "tegang", "rasa": "detak jam dan petikan, waktu hampir habis", "tempo": 100, "alat": "klarinet_panjang", "bagian": {
        "A": ("Dm Dm A# A Dm Dm Gm A", "r:4 | a4:2 g#4:1 a4:1 | d5:3 a#4:1 | c#5:3 r:1 | r:4 | f5:2 e5:1 d5:1 | a#4:2 g4:2 | a4:3 r:1"),
        "B": ("Gm Gm Dm Dm D# D# A A", "d5:2 a#4:2 | a4:1 g4:3 | f4:2 a4:2 | d5:3 r:1 | d#5:2 g4:2 | a#4:2 d#5:2 | e5:2 c#5:2 | a4:3 r:1"),
        "akhir": ("A Dm", "c#5:2 e5:2 | d5:4")},
        "iring": [("klaves", "pukul", "x.o.x.o.", 0.4, ""), ("petik", "akor", "0.1.2.1.", 0.4, ""), ("gesek_selo", "bas", "1-------", 0.42, "AB"), ("petik_selo", "bas", "1.....1.", 0.6, ""), ("getar", "akor", "x-------", 0.22, "B")]},
    "lorong": {"suasana": "tegang", "rasa": "biola bergetar dan timpani, lorong gelap", "tempo": 76, "alat": "vibra", "bagian": {
        "A": ("Cm Cm G# G# Fm Fm G G", "g5:1.5 d#5:.5 r:2 | r:4 | g#5:1.5 d#5:.5 r:2 | r:4 | f5:1 g#5:1 c5:2 | r:4 | b4:2 d5:2 | g5:2 r:2"),
        "B": ("Cm Bdim Cm Bdim G# Fm G G", "c5:2 d#5:2 | d5:2 b4:2 | d#5:2 g5:2 | f5:2 d5:2 | c5:2 d#5:2 | g#5:2 f5:2 | g5:3 d5:1 | d5:2 b4:2"),
        "akhir": ("G Cm", "b4:2 d5:2 | c5:4")},
        "iring": [("getar", "akor", "x-------", 0.4, ""), ("gesek_selo", "bas", "1-------", 0.3, ""), ("timpani", "pukul", "x.....oo", 0.3, "AB"), ("petik_selo", "bas", "1...1...", 0.45, "B"), ("bedug", "pukul", "x.......", 0.25, "")]},
    "hujan_sore": {"suasana": "sedih", "rasa": "piano pelan dan selo, hujan di jendela", "tempo": 68, "alat": "gesek_selo", "bagian": {
        "A": ("Am F C G Am F E7 Am", "e4:3 d4:1 | c4:2 a3:2 | g3:2 c4:1 e4:1 | d4:3 r:1 | e4:2 a4:2 | g4:1 f4:1 c4:2 | b3:2 g#3:2 | a3:3 r:1"),
        "B": ("F G C Am Dm Am E7 E7", "a4:2 c5:2 | b4:2 g4:2 | g4:1 e4:3 | c4:2 e4:2 | f4:2 d4:2 | e4:2 c4:2 | b3:2 d4:2 | e4:3 r:1"),
        "akhir": ("E7 Am", "g#3:2 b3:2 | a3:4")},
        "iring": [("piano", "akor", "0-1-2-1-", 0.85, ""), ("piano", "bas", "1---5---", 0.8, ""), ("gesek_viola", "akor", "x-------", 0.2, "B"), ("vibra", "akor", "......2-", 0.12, "A")]},
    "surat_lama": {"suasana": "sedih", "rasa": "harpa dan klarinet tiga ketukan, surat yang tak terkirim", "tempo": 84, "ketuk": 3, "alat": "klarinet_panjang", "bagian": {
        "A": ("Dm A# F C Gm Dm A7 Dm", "a4:2 d5:1 | f5:2 d5:1 | c5:2 a4:1 | g4:3 | a#4:2 g4:1 | f4:2 a4:1 | g4:1 e4:1 c#4:1 | d4:3"),
        "B": ("A# C Am Dm Gm C A7 A7", "d5:2 f5:1 | e5:2 c5:1 | c5:1 e5:1 a4:1 | f5:3 | d5:2 a#4:1 | c5:1 g4:1 e4:1 | g4:1 a4:1 c#5:1 | e5:3"),
        "akhir": ("A7 Dm", "e4:1 g4:1 c#4:1 | d4:3")},
        "iring": [("harpa", "akor", "0-1-2-", 0.55, ""), ("harpa", "bas", "1-----", 0.5, ""), ("gesek_viola", "akor", "x-----", 0.2, "AB"), ("gesek_selo", "bas", "1-----", 0.3, "B")]},
    "pulang": {"suasana": "haru", "rasa": "piano hangat lalu gesek, sampai di rumah", "tempo": 76, "alat": "piano", "alat_B": "gesek", "bagian": {
        "A": ("D A Bm G D A G A", "f#5:2 e5:1 d5:1 | e5:2 c#5:1 a4:1 | d5:2 f#5:2 | b4:2 d5:2 | a5:2 f#5:1 d5:1 | e5:2 c#5:2 | b4:1 d5:1 g5:2 | e5:3 r:1"),
        "B": ("G A F#m Bm Em A D D", "b4:1 d5:1 g5:2 | a5:2 e5:2 | f#5:2 c#5:1 a4:1 | d5:3 r:1 | g5:2 f#5:1 e5:1 | e5:1 c#5:1 a4:2 | d5:2 f#5:2 | d5:3 r:1"),
        "akhir": ("A D", "c#5:1 e5:1 a5:2 | d5:4")},
        "iring": [("piano", "akor", "0-1-2-1-", 0.4, ""), ("piano", "bas", "1---5---", 0.4, ""), ("gesek_viola", "akor", "x-------", 0.22, "AB"), ("gesek_selo", "bas", "1-------", 0.35, "B"), ("lonceng", "akor", "2.......", 0.08, "B")]},
    "pelukan": {"suasana": "haru", "rasa": "suling dan harpa tiga ketukan, minta maaf", "tempo": 92, "ketuk": 3, "alat": "suling_panjang", "bagian": {
        "A": ("A# F Gm D# A# F D# F", "d5:2 f5:1 | c5:2 a4:1 | a#4:2 d5:1 | g5:3 | f5:2 d5:1 | c5:1 d5:1 f5:1 | d#5:2 g5:1 | f5:3"),
        "B": ("D# F Dm Gm Cm F A# A#", "g5:2 a#5:1 | a5:2 f5:1 | f5:1 d5:1 a4:1 | a#4:3 | c5:1 d#5:1 g5:1 | f5:2 a4:1 | d5:2 f5:1 | a#4:3"),
        "akhir": ("F A#", "a4:1 c5:1 f5:1 | a#4:3")},
        "iring": [("harpa", "akor", "0-1-2-", 0.5, ""), ("harpa", "bas", "1-----", 0.5, ""), ("gesek_viola", "akor", "x-----", 0.25, "AB"), ("gesek_selo", "bas", "1-----", 0.35, "B"), ("lonceng", "akor", "..2...", 0.08, "A")]},
    "jejak_kaki": {"suasana": "misteri", "rasa": "bas berjalan dan vibrafon, detektif gadungan", "tempo": 92, "ayun": 0.16, "alat": "vibra", "bagian": {
        "A": ("Em Em Am B7 Em Em C B7", "e4:.5 r:.5 g4:.5 r:.5 a#4:1 a4:1 | g4:.5 e4:.5 r:3 | a4:.5 r:.5 c5:.5 r:.5 d#5:1 e5:1 | d#5:.5 b4:.5 r:3 | e4:.5 r:.5 g4:.5 r:.5 b4:1 a#4:1 | a4:.5 g4:.5 e4:1 r:2 | c5:.5 r:.5 e5:.5 r:.5 g4:1 e4:1 | f#4:.5 d#4:.5 b3:1 r:2"),
        "B": ("Am Am Em Em F#7 F#7 B7 B7", "c5:1 a4:1 e5:2 | d5:.5 c5:.5 a4:1 r:2 | b4:1 g4:1 e5:2 | d5:.5 b4:.5 g4:1 r:2 | a#4:1 c#5:1 e5:1 c#5:1 | a#4:1 f#4:1 r:2 | d#5:1 f#5:1 a4:1 b4:1 | d#4:1 r:3"),
        "akhir": ("B7 Em", "f#4:.5 a4:.5 d#5:1 b4:1 d#4:1 | e4:.5 r:.5 b4:.5 r:.5 e4:2")},
        "iring": [("bas", "bas", "1.3.5.3.", 0.85, ""), ("petik", "akor", "...x....", 0.35, "AB"), ("snar_pinggir", "pukul", "..x...x.", 0.36, ""), ("simbal_tutup", "pukul", "x..xx..x", 0.2, "AB"), ("fagot", "akor", "....0.1.", 0.22, "B")]},
    "lampu_padam": {"suasana": "misteri", "rasa": "suling rendah dan harpa, ada suara di dapur", "tempo": 84, "alat": "suling_panjang", "bagian": {
        "A": ("Cm Cm Fm Fm G# G# G7 G7", "g5:3 f#5:1 | g5:2 r:2 | g#5:3 g5:1 | f5:2 r:2 | d#5:2 c5:2 | g#4:2 c5:2 | b4:3 c5:1 | d5:3 r:1"),
        "B": ("Fm Cm Fm Cm G# Ddim G7 G7", "c5:2 f5:2 | d#5:3 r:1 | g#5:2 f5:2 | g5:3 r:1 | c6:2 g#5:2 | f5:2 d5:2 | b4:2 f5:2 | g5:3 r:1"),
        "akhir": ("G7 Cm", "d5:2 b4:2 | c5:4")},
        "iring": [("harpa", "akor", "0.1.2.3.", 0.4, ""), ("petik_selo", "bas", "1.....5.", 0.6, ""), ("getar", "akor", "x-------", 0.2, "AB"), ("segitiga", "pukul", "......o.", 0.14, "A"), ("klaves", "pukul", "x.......", 0.2, "B")]},
}
