"""Indonesian words the app shows for the English names used in files."""
EMOTIONS = {"neutral": "netral", "calm": "tenang", "happy": "senang", "laughing": "tawa", "sad": "sedih", "angry": "marah", "annoyed": "kesal", "surprised": "kaget", "scared": "takut",
    "panicked": "panik", "nervous": "gugup", "suspicious": "curiga", "embarrassed": "malu", "proud": "bangga", "confused": "bingung", "sarcastic": "sinis", "tired": "lelah", "asleep":
    "tidur", "flat": "datar"}
ACTIONS = {"look": "nengok", "glance": "lirik", "face": "hadap", "walk": "jalan", "sit": "duduk", "lie": "berbaring", "stand": "berdiri", "take": "ambil", "put": "taruh", "eat": "makan", "give": "beri",
    "point": "tunjuk", "wave": "lambai", "nod": "angguk", "shake_head": "geleng", "startle": "kaget", "jump": "lompat", "shrug": "angkat bahu", "fold_arms": "lipat tangan", "hands_on_hips":
    "tangan pinggang", "think": "pikir", "hold": "pegang bagian badan", "facepalm": "tepuk jidat", "scratch_head": "garuk kepala", "raise_hands": "angkat tangan", "lean": "condong", "type": "ketik", "tremble": "gemetar",
    "relax": "santai", "emotion": "emosi", "show_prop": "tunjukkan", "use_prop": "pakai", "hide_prop": "sembunyikan"}
POINTS = {"on_rock": "atas batu", "on_display_case": "atas etalase", "on_cart": "atas gerobak", "on_console": "atas konsol", "on_stall": "atas lapak", "on_table": "atas meja",
    "on_teacher_desk": "atas meja guru", "on_table_right": "atas meja kanan", "on_desk": "atas meja kerja", "on_table_left": "atas meja kiri", "on_counter": "atas meja masak",
    "on_low_table": "atas meja rendah", "bench_right": "bangku kanan", "bench_left": "bangku kiri", "under_tree": "bawah pohon", "behind_table": "belakang meja", "near_rock": "dekat batu",
    "near_window": "dekat jendela", "near_table": "dekat meja", "near_tube": "dekat tabung", "front_of_display_case": "depan etalase", "front_of_stove": "depan kompor", "front_of_console":
    "depan konsol", "front_of_fridge": "depan kulkas", "front_of_table": "depan meja", "front_of_board": "depan papan", "water_dispenser": "dispenser air", "bench_seat": "duduk bangku",
    "seat_right": "duduk kanan", "seat_left": "duduk kiri", "chair_seat": "duduk kursi", "footpath": "jalan setapak", "clock": "jam", "front_right": "kanan depan", "far_right": "kanan jauh",
    "cashier": "kasir", "front_left": "kiri depan", "far_left": "kiri jauh", "chair": "kursi", "boss_chair": "kursi bos", "teacher_chair": "kursi guru", "desk_chair": "kursi kerja",
    "pilot_seat": "kursi pilot", "see_photo": "lihat foto", "see_schedule": "lihat jadwal", "see_clock": "lihat jam", "see_window": "lihat jendela", "see_lamp": "lihat lampu", "see_screen":
    "lihat layar", "see_monitor": "lihat monitor", "see_onair": "lihat onair", "see_board": "lihat papan", "see_door": "lihat pintu", "see_tree": "lihat pohon", "see_house": "lihat rumah",
    "table": "meja", "operator_seat": "operator duduk", "vendor": "pedagang", "buyer": "pembeli", "entrance": "pintu masuk", "right_side": "samping kanan", "beside_table": "samping meja",
    "beside_teacher_desk": "samping meja guru", "beside_desk": "samping meja kerja", "beside_table_left": "samping meja kiri", "across_table": "seberang meja", "sofa_right": "sofa kanan",
    "sofa_left": "sofa kiri", "guest": "tamu", "middle": "tengah", "satay_vendor": "tukang sate", "screen:layar": "layar:layar", "screen:layar2": "layar:layar2"}
MOODS = {"funny": "lucu", "relaxed": "santai", "cheerful": "riang", "tense": "tegang", "sad": "sedih", "touching": "haru", "mystery": "misteri"}


def show(name: str) -> str:
    """The word for one name; unknown names are only tidied."""
    return next((d[name] for d in (EMOTIONS, ACTIONS, POINTS, MOODS) if name in d), str(name).replace("_", " "))
