"""Converts JSON files written before the keys became English (SPEC-027). Safe to run twice.

    python tools/migrate_json.py            # video/, characters/, set/, styles/, library/
    python tools/migrate_json.py <file or folder> ...

Only keys and closed vocabulary change. Names, dialogue, and descriptions stay as written. The original is kept next to it as *.old once.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_table = lambda text: dict(p.split("=") for p in text.split())
KEYS = _table("""
adegan=scenes baris=lines aksi=actions teks=text kamera=camera gerak_kamera=camera_move lakukan=do siapa=who ke=to dari=from di=at kepada=addressee
emosi=emotion jadi=become diam=pause tunda=delay lama=duration pada_kata=on_word sebelum_kata=before_word sesudah_kata=after_word sejauh=distance
niat=intent posisi=positions judul=title suara=voice musik=music bunyi=sounds tekan=stress ejaan=spelling kartu=card dipegang=held_by suasana=mood
gaya=style jenis=kind nama=name jeda=gap kali=times cerita=story ruang=rooms durasi=total_duration ukuran=size mulai=start sampai=until selesai=end
bidik=shot gerak=motion ucapan=speech tekanan=stresses kejadian=events buka=open bulat=round kunci=keys klip=clips lagu=song kuat=strength
peringatan=warnings modul=modules layar=screen galat=error menapak=grounded tapak=feet tutup=covered bagian=fraction oleh=by letak=position
hadap=facing pintu=door muncul=appears hilang=vanishes saran=suggestion kepala=head badan=body tangan=hand kaki=legs samping=side atas=top
bawah=bottom depan=front belakang=back miring=tilt condong=lean putar=turn angguk=nod geser=shift naik=rise jongkok=crouch gepeng=squash tatap=gaze
langkah=steps lentur=bounce ancang=windup cepat=speed berat=weight gelisah=restless bungkuk=stoop kualitas=quality rambut=hair kulit=skin
garisKulit=skin_line wajah=face mata=eyes alis=brows mulut=mouth hidung=nose telinga=ears pakaian=clothes bawaan=accessories sepatu=shoes warna=color
warna2=color2 warna3=color3 warna_tokoh=character_color garis=line tebal=thickness tipis=thin lebar=width tinggi=height panjang=length jari=radius
lintang=latitude bujur=longitude titik=points dinding=walls lantai=floor halang=obstacles batas=bounds kisi=light_grid langit=sky
langit_langit=ceiling matahari=sun akhir=finish huruf=type cara_bicara=speaking_style kata_khas=catchphrases peran=role sifat=traits anting=earrings
topi=hat gumpal=clumps kerudung=headscarf kilap=shine bentuk=shape kacamata=glasses kumis=mustache rona=blush bulu=lashes jarak=distance_apart
lengkung=curve maju=forward bahu=shoulder lengan=arm pinggul=hips tebalKaki=leg_thickness tebalLengan=arm_thickness hiasan=decorations sabuk=belt
dalam=inner kerah=collar pola=pattern mekar=flare pinggang=waist lidah=brim ujung=tip alamat=address catatan=notes gambar=image hasil=result
ketik=typed merek=brand sorot=highlight tiap=each tidur=asleep tombol=button guna=purpose isi=content wajib=required kelopak=eyelids senyum=smile
pipi=cheeks sipit=squint tubuh=posture alis_miring=brow_tilt alis_beda=brow_split mulut_miring=mouth_tilt belalak=wide_eyes gelombang=waver
keringat=sweat miring_kepala=head_tilt miring_badan=body_tilt tatap_x=gaze_x tatap_y=gaze_y petak=patches atap=roof besar=scale bingkai=frame_style
hias=decor menghadap=look_at pukul=clock taplak=tablecloth tinta=ink hub=relation pada=of bahan=material tinggi_bawah=lower_height lis=trim
bayangan=shadow kode=code skala_cahaya=light_scale arah=direction aksen=accent kertas=paper larangan=forbidden bayang=shade cahaya=light
tekstur=texture tepi=edge terang=brightness angkat=lift jenuh=saturation latar=backdrop cetak=print fokus=focus serat=fiber vinyet=vignette
curang=cheat goyang=sway sesudah=after butir=speckle jatuh=falloff fitur=feature jam=time penyedia=provider bertemu=crossing disembunyikan=hidden_fact
jalur_a=thread_a jalur_b=thread_b tanam_petik=setups_payoffs titik_balik=turning_point kiri=left kanan=right tangan_kanan=hand_right
tangan_kiri=hand_left kaki_kanan=leg_right kaki_kiri=leg_left pegang=hold pegang_kanan=hold_right pegang_kiri=hold_left tunjuk_kanan=point_right
tunjuk_kiri=point_left tangan_kanan_atas=hand_right_top tangan_kanan_depan=hand_right_front tangan_kanan_samping=hand_right_side
tangan_kiri_atas=hand_left_top tangan_kiri_depan=hand_left_front tangan_kiri_samping=hand_left_side putar_badan=body_turn putar_kepala=head_turn
kedip=blink napas=breath tinggi_duduk=seat_height susul=follow_through tahan=hold_time kembali=return_after jalur=path sisi=side_of penuh=full
habis=finished terima=receive rasa=feeling hp=phone sudut=angled tetap=fixed bicara=speaking hasil_t=result_t waktu_baris=line_times lubang=holes
rata=align maks=max tebalM=thickness_m alas=footprint mati=off pita=ribbon penutup=outro naskah=script versi=version batas_karakter=character_limit
batas_rupiah=rupiah_limit kebutuhan=request naskah_pemilik=owner_script sudah_ada=existing langkah_berikutnya=next_step buang_aksi=drop_actions
aksi_dibuang=dropped_actions alasan=reason timpa=overwrite catatan_cerita=story_notes catatan_pemilik=owner_notes baris_berubah=changed_lines
isi_baris_sekarang=current_line lanjutan=follow_ups riwayat=history putaran=round_no berubah=changed diubah=modified tahap=stage setuju=approve
balasan=reply kerja=working sebut=activity biaya=cost sisa=remaining percobaan=attempts kemajuan=progress ada=has diminta=requested jawaban=answer
kata=words pilihan=options milik_naskah=owns_script urutan=order dijawab=answered tempat=place sendiri=own model_bawaan=default_model nilai=value
pesan=message panggilan=calls siap=ready paket=plan_tier nomor=number pembuat=author lisensi=license lolos=passed sidik=fingerprint temuan=findings
jumlah=count dirender=rendered detik=seconds fps_render=render_fps puncak_db=peak_db musik_saat_dialog_db=music_under_dialogue_db efek=effects
birama=bars ketukan=beats ketuk=beat ayun=swing alat=instrument alat_B=instrument_b redam=damping detik_per_frame=seconds_per_frame
berubah_persen_piksel=changed_pixel_percent rapat=density rapat_piksel_per_meter=pixels_per_meter ukuran_mb=size_mb kena=lit tembus=see_through
lampu=lamps baris_baru=new_lines karakter_baru=new_characters sisa_karakter=characters_left waktu_kata=word_timing bahasa=languages ditempel=replaced
contoh=example ciri=traits_list lisan=spoken rata_kata=mean_words bagian_pendek=short_share pendek=short cocok=match skor=score tidak_jelas=unclear
datar=flat lucu=funny masuk_akal=makes_sense jelas=clear kejutan=surprise logis=logical pukulan=punch tebakan=guesses masalah=problems apa=what
kenapa=why kutipan=quote membingungkan=confusing terpaksa=forced pertama_menang=first_wins kedua_menang=second_wins rinci=details seri=tie
revisi=revision pembaca=reader rencana=plan kalimat_akhir=last_line tanjakan=escalation premis=premise pembuka=opener tampil=shown lokal=local
batal=cancel lembar=sheet waktu=at_times usulan=suggestions laporan=report perintah_di_baris=line_commands tersimpan=saved sah=valid acuan=reference
pas=fits lengkap=complete lanjut=next_hint ganti=replace_it palet=palette dihapus=removed_lines diserahkan=submitted emosi_cocok=emotion_fits aneh=odd
penonton=viewer soal=question putaran_1=round_1 putaran_2=round_2 putaran_3=round_3 butuh=needs cara=how ulang=repeat isyarat=gestures ekor=tail
sela=interrupt terbuka=open_notes pemilik=owner agen=agent hitung=counts layak=watchable tema=theme garis_teks=text_line arahan=direction draf=draft
papan=board iring=backing figuran=extra disetujui=approved_at dulu=before_change mesin=machine program=programs baru=new awal=opening terlihat=visible
dudukan=seat permukaan=surface ubah=change pertama=first pilih=pick ketikan=typing keluar=exit jauh=far tambah=raise_limit dipakai=used menit=minutes
dialog=dialogue cacat=defects berbayar=paid foto=photo buang=discard dibaca=cached pakai=usage petunjuk=hint tugas=task tinjauan=review
henti=stop_reason masuk=tokens_in lambat=slow""")
ACTIONS = _table("""
nengok=look lirik=glance hadap=face jalan=walk duduk=sit berdiri=stand ambil=take taruh=put makan=eat beri=give tunjuk=point lambai=wave angguk=nod
geleng=shake_head kaget=startle lompat=jump angkat_bahu=shrug lipat_tangan=fold_arms tangan_pinggang=hands_on_hips pikir=think tepuk_jidat=facepalm
garuk_kepala=scratch_head angkat_tangan=raise_hands condong=lean ketik=type gemetar=tremble santai=relax emosi=emotion _simak=_listen _terima=_receive""")
EMOTIONS = _table("""
netral=neutral tenang=calm senang=happy tawa=laughing sedih=sad marah=angry kesal=annoyed kaget=surprised takut=scared panik=panicked gugup=nervous
curiga=suspicious malu=embarrassed bangga=proud bingung=confused sinis=sarcastic lelah=tired tidur=asleep datar=flat""")
MOODS = _table("""
pagi=morning sore=evening tegang=tense malam=night""")
SHOTS = _table("""
sangat_dekat=extreme_close dekat=close sedang=medium penuh=full dua=two bahu=shoulder lebar=wide benda=prop bebas=free""")
MOVES = _table("""
potong=cut geser=pan lembut=smooth dorong=push_in tarik=pull_out diam=hold""")
POINT_KINDS = _table("""
berdiri=stand duduk=sit taruh=surface pandang=look layar=screen""")
TEMPO = _table("""
lambat=slow cepat=fast""")
PLACES = _table("""
kiri=left kanan=right tanpa=none atas=top bawah=bottom depan=front belakang=back kamera=camera tengah=center luar=outside""")
QUALITIES = _table("""
biasa=plain lembut=soft berat=heavy ragu=hesitant tersentak=jerky pegas=springy""")
RELATIONS = _table("""
menempel=against di_dinding=on_wall di_atas=on_top_of di_bawah_atap=hanging di_depan=in_front_of di_belakang=behind di_kiri=left_of di_kanan=right_of
dekat=near dinding_belakang=back_wall dinding_kiri=left_wall dinding_kanan=right_wall dinding_depan=front_wall""")
INSTRUMENTS = _table("""
petik=guitar petik_selo=cello_pluck bas=bass fagot=bassoon fagot_panjang=bassoon_long klarinet=clarinet klarinet_panjang=clarinet_long suling=flute
suling_panjang=flute_long vibra=vibraphone lonceng=glockenspiel harpa=harp dawai=strings gesek=violin gesek_viola=viola gesek_selo=cello getar=tremolo
goyang_naik=shake_up goyang_turun=shake_down kabasa=cabasa kajon_rendah=cajon_low kajon_tinggi=cajon_high kerincing=tambourine klaves=claves
segitiga=triangle simbal_tutup=hihat_closed snar=snare snar_pinggir=snare_rim tepuk=clap""")
POINTS = _table("""
atas_batu=on_rock atas_etalase=on_display_case atas_gerobak=on_cart atas_konsol=on_console atas_lapak=on_stall atas_meja=on_table
atas_meja_guru=on_teacher_desk atas_meja_kanan=on_table_right atas_meja_kerja=on_desk atas_meja_kiri=on_table_left atas_meja_masak=on_counter
atas_meja_rendah=on_low_table bangku_kanan=bench_right bangku_kiri=bench_left bawah_pohon=under_tree belakang_meja=behind_table dekat_batu=near_rock
dekat_jendela=near_window dekat_meja=near_table dekat_tabung=near_tube depan_etalase=front_of_display_case depan_kompor=front_of_stove
depan_konsol=front_of_console depan_kulkas=front_of_fridge depan_meja=front_of_table depan_papan=front_of_board dispenser_air=water_dispenser
duduk_bangku=bench_seat duduk_kanan=seat_right duduk_kiri=seat_left duduk_kursi=chair_seat jalan_setapak=footpath jam=clock kanan_depan=front_right
kanan_jauh=far_right kasir=cashier kiri_depan=front_left kiri_jauh=far_left kursi=chair kursi_bos=boss_chair kursi_guru=teacher_chair
kursi_kerja=desk_chair kursi_pilot=pilot_seat lihat_foto=see_photo lihat_jadwal=see_schedule lihat_jam=see_clock lihat_jendela=see_window
lihat_lampu=see_lamp lihat_layar=see_screen lihat_monitor=see_monitor lihat_onair=see_onair lihat_papan=see_board lihat_pintu=see_door
lihat_pohon=see_tree lihat_rumah=see_house meja=table operator_duduk=operator_seat pedagang=vendor pembeli=buyer pintu_masuk=entrance
samping_kanan=right_side samping_meja=beside_table samping_meja_guru=beside_teacher_desk samping_meja_kerja=beside_desk
samping_meja_kiri=beside_table_left seberang_meja=across_table sofa_kanan=sofa_right sofa_kiri=sofa_left tamu=guest tengah=middle
tukang_sate=satay_vendor layar:layar=screen:layar layar:layar2=screen:layar2""")
SONG_MOODS = _table("""
lucu=funny santai=relaxed riang=cheerful tegang=tense sedih=sad haru=touching misteri=mystery""")
MODES = _table("""
penuh=full ringkas=brief bebas=free draf=draft lihat=preview""")
STAGES = _table("""
cerita=story papan=board draf=draft""")
MUSIC_COMMANDS = _table("""
masuk=in henti=stop naik=up turun=down tanpa=none""")
FILES = {'arahan.json': 'direction.json', 'rencana.json': 'plan.json', 'laporan.json': 'report.json', 'temuan.json': 'findings.json', 'tinjauan.json': 'review.json', 'catatan.json': 'notes.json', 'naskah.txt': 'script.txt', 'lembar.jpg': 'sheet.jpg', 'draf.mp4': 'draft.mp4', 'frame-draf': 'frame-draft', 'agen.jsonl': 'agent.jsonl'}

VALUES = {"lakukan": [ACTIONS, MUSIC_COMMANDS], "emosi": [EMOTIONS], "jadi": [EMOTIONS], "suasana": [MOODS, SONG_MOODS], "bidik": [SHOTS], "gerak": [MOVES], "gerak_kamera": [MOVES], "tangan": [PLACES], "sisi": [PLACES],
          "kualitas": [QUALITIES], "tempo": [TEMPO], "ke": [POINTS, PLACES, RELATIONS], "di": [POINTS], "hub": [RELATIONS], "menghadap": [PLACES], "pintu": [POINTS], "musik": [SONG_MOODS, MUSIC_COMMANDS],
          "lagu": [SONG_MOODS, MUSIC_COMMANDS], "mode": [MODES], "tahap": [STAGES], "kepada": [PLACES], "rasa": [EMOTIONS], "jenis": [{"penutup": "outro", "mulai": "start", "selesai": "end", "alat": "tool", "galat": "error", "biaya": "cost", "pikir": "think"}], "hasil": [{"diserahkan": "submitted"}], "wajib": [KEYS, {"benda": "prop", "tokoh": "character"}]}
PLURAL = {"tokoh": ("character", "characters"), "benda": ("prop", "props"), "baris": ("line", "lines"), "adegan": ("scene", "scenes"), "versi": ("version", "versions"), "tahap": ("stage", "stages"), "lagu": ("song", "songs")}
NAMED = {"posisi": [POINTS, PLACES], "emosi": [EMOTIONS], "hadap": [POINTS, PLACES], "ejaan": [], "benda": [], "suasana_awal": []}  # keys are names: characters, props, or spoken words
VOCABULARY = {"titik": POINTS, "suasana": MOODS, "kisi": MOODS, "skala_cahaya": MOODS}  # keys are closed vocabulary


def _shot(s: str) -> str:
    return next((SHOTS[k] + s[len(k):] for k in sorted(SHOTS, key=len, reverse=True) if s == k or s.startswith(k + "_")), s)


def _word(key: str, value: str, names: set) -> str:
    if value in names and key != "jenis":
        return value
    if key == "kamera":
        return _shot(value)
    if key in ("ke", "di", "asal") and value.startswith("layar:"):
        return "screen:" + value[6:]
    found = next((t[value] for t in VALUES.get(key, []) if value in t), value)
    return found if found != value else re.sub(r"\bbaris\[", "lines[", re.sub(r"\badegan\[", "scenes[", value)) if key in ("di", "baris") else value


def _convert(x, key: str, names: set, kind: str):
    if isinstance(x, list):
        return [_convert(v, "" if key in VOCABULARY and v and isinstance(v, dict) else key, names, kind) for v in x]
    if isinstance(x, str):
        return _word(key, x, names)
    if not isinstance(x, dict):
        return x
    if key in NAMED and (key != "benda" or all(isinstance(v, dict) for v in x.values())):
        inner = NAMED[key]
        return {k: _convert(v, "", names, kind) if isinstance(v, (dict, list)) else next((t[v] for t in inner if isinstance(v, str) and v in t), v) for k, v in x.items()}
    result = {}
    for k, v in x.items():
        if key in VOCABULARY:
            n = "screen:" + k[6:] if k.startswith("layar:") else VOCABULARY[key].get(k, k)
        elif k in PLURAL:
            n = PLURAL[k][isinstance(v, (list, dict))]
        elif k == "pada" and isinstance(v, (int, float)):
            n = "at"
        elif key == "kamera" and k == "lebar":
            n = "wide"
        else:
            n = KEYS.get(k, k)
        if n in result:
            raise ValueError(f'two keys become "{n}"')
        result[n] = _convert(v, k, names, kind)
    return result


def _names(x) -> set:
    """Prop and character names of a video or layout; they may look like a place name."""
    found = set()
    if isinstance(x, dict):
        for k, v in x.items():
            if k in ("benda", "posisi") and isinstance(v, dict):
                found |= set(v)
            found |= _names(v)
        if "letak" in x or "jenis" in x:
            found |= {x[k] for k in ("nama", "jenis") if isinstance(x.get(k), str)}
    elif isinstance(x, list):
        for v in x:
            found |= _names(v)
    return found


def convert(data, file: str = ""):
    if file == "actions.json":
        return {ACTIONS.get(k, k): _convert(v, "", set(), file) for k, v in data.items()}
    if file == "emotions.json":
        return {EMOTIONS.get(k, k): _convert(v, "", set(), file) for k, v in data.items()}
    if file == "index.json":
        return {INSTRUMENTS.get(k, k): v for k, v in data.items()}
    names = _names(data)
    result = _convert(data, "", names, file)
    if isinstance(data, dict) and isinstance(data.get("titik"), (list, dict)):  # set or layout: these words mean something else here
        if data.get("jenis") in ("dalam", "luar"):
            result["kind"] = {"dalam": "indoor", "luar": "outdoor"}[data["jenis"]]
        for p in result["points"] if isinstance(data["titik"], list) else result["points"].values():
            if "name" in p:
                p["name"] = POINTS.get(p["name"], p["name"])
            if "kind" in p:
                p["kind"] = POINT_KINDS.get(p["kind"], p["kind"])
    return result


def is_old(data) -> bool:
    text = json.dumps(data, ensure_ascii=False)
    return any(f'"{k}":' in text for k in ("adegan", "baris", "nama", "tokoh", "judul", "guna", "durasi", "titik", "warna", "ruang", "catatan", "kebutuhan", "temuan", "jenis", "langkah", "pakaian", "petik", "nengok", "netral"))


def migrate(path: Path) -> bool:
    """One file: content, then its name. Returns True when something changed."""
    changed = False
    if path.suffix in (".json", ".jsonl"):
        text = path.read_text("utf8")
        rows = [json.loads(line) for line in text.splitlines() if line.strip()] if path.suffix == ".jsonl" else [json.loads(text)]
        if any(map(is_old, rows)):
            new = [convert(r, path.name) for r in rows]
            old = path.with_name(path.name + ".old")
            if not old.exists() and path.is_relative_to(ROOT / "video"):
                old.write_text(text, "utf8")
            path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in new) if path.suffix == ".jsonl" else json.dumps(new[0], ensure_ascii=False, indent=1) + "\n", "utf8")
            changed = True
    name = FILES.get(path.name, path.name)
    if name != path.name and not path.with_name(name).exists():
        path.rename(path.with_name(name))
        changed = True
    return changed


def main(arguments: list[str]) -> int:
    targets = [Path(a).resolve() for a in arguments] or [ROOT / n for n in ("video", "characters", "set", "styles", "library")]
    files = [f for t in targets for f in (sorted(f for p in ("*", "*/*", "*/*/*") for f in t.glob(p)) if t.is_dir() else [t]) if f.is_file() and (f.suffix in (".json", ".jsonl") or f.name in FILES)]
    n = 0
    for f in files:
        try:
            n += migrate(f)
        except ValueError as e:
            print(f"DILEWATI {f}: {e}")
    print(f"{n} file diubah dari {len(files)} yang diperiksa")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
