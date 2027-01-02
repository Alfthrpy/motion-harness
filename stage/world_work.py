"""Model work for worlds (SPEC-022): three directions to choose from, then the people and the story voice of the chosen one.

The model is never asked "what is a good idea", because it then gives everybody the same one. Code draws a place, a relation, a
source of trouble, and a tone for each direction, and the model has to work with those.
"""
import json
import os
import re
import subprocess
import sys
import time
import uuid
from random import Random

from . import cast, characters, llm, look, tools, video, world
from .environment import ROOT

JOB_LIMIT, ATTEMPTS = 500, 3
TONES = ["datar dan kering", "absurd tapi serius", "hangat", "sinis", "melodrama berlebihan", "polos seperti dongeng anak", "misteri konyol", "cepat dan ribut", "sendu tapi lucu", "seperti liputan berita", "seperti laga murahan", "puitis salah tempat"]
CASTS = {"campur": "manusia dan makhluk lain hidup berdampingan", "manusia": "semuanya manusia", "hewan": "semuanya hewan yang hidup seperti manusia", "benda": "benda, sayur, atau robot yang hidup", "khayalan": "monster, alien, atau robot", "tanpa tokoh": "tidak ada tokoh; narator, grafik, teks, dan ilustrasi"}
FORMS = ["komedi dialog", "dongeng dengan narator", "penjelasan dengan grafik", "cerita tanpa kata", "dokumenter pura-pura", "monolog ke kamera", "teks bergerak dan puisi", "drama serius", "horor ringan", "berita dan laporan"]
PLACES = ["dermaga kecil", "pasar malam", "pabrik kerupuk", "stasiun kereta tua", "kantor kelurahan", "apartemen murah", "sawah", "bengkel", "kapal feri", "sekolah dasar", "pondok di gunung", "toko kelontong", "studio radio", "museum sepi", "terminal bus", "kolam pancing", "rumah sakit hewan", "tempat cuci mobil", "gudang paket", "kebun binatang kecil", "salon", "hotel tua", "kantor pos", "warnet", "pemakaman", "stasiun luar angkasa", "peternakan", "perpustakaan", "dapur katering", "kos-kosan", "tempat fotokopi", "pos pemadam", "lapangan futsal", "kantin pabrik", "toko barang bekas", "mercusuar", "karnaval keliling", "klinik gigi", "kantor pajak", "tambak udang",
          "penggilingan padi", "toko kue", "kapal selam mini", "pangkas rambut", "menara air", "pabrik es batu", "studio foto", "balai desa", "pos ronda", "bioskop tua", "toko cat", "gerbong restorasi", "pelelangan ikan", "panti jompo", "bengkel payung", "toko alat musik", "kebun teh", "rumah kaca", "stasiun cuaca", "toko kunci", "pabrik sandal", "kedai jamu", "kandang ayam", "gedung parkir", "toko mainan", "loket parkir", "kapal bajak laut", "istana kecil", "penjara desa", "pasar terapung", "laboratorium sekolah", "pabrik mercon", "sirkus", "tempat penitipan barang", "penginapan gua", "rumah pohon", "markas pramuka", "toko akuarium", "gudang garam", "bengkel jam"]
RELATIONS = ["dua saingan yang terpaksa berbagi tempat", "atasan yang lebih takut daripada bawahannya", "keluarga yang mengelola usaha yang hampir bangkrut", "pendatang baru yang menganggap semuanya aneh", "guru yang belajar dari muridnya", "tetangga yang saling menyimpan rahasia", "tim yang tidak pernah setuju", "pemilik dan pelanggan yang tidak mau pergi", "penipu amatir dan korban yang terlalu baik", "kakek dan cucu yang bertukar peran", "petugas yang terlalu patuh aturan", "sahabat yang selalu bertaruh", "orang yang dikira orang penting", "mantan musuh yang kini sekamar", "penjaga malam dan tamu tak diundang", "kelompok yang menjaga benda yang tidak jelas gunanya"]
TROUBLES = ["aturan tempat itu yang aneh dan tidak boleh dilanggar", "utang kecil yang terus berpindah tangan", "benda yang selalu hilang dan kembali", "kabar burung yang selalu salah", "lomba yang tidak ada hadiahnya", "pelanggan dengan permintaan mustahil", "mesin yang punya kemauan sendiri", "janji lama yang ditagih", "jadwal yang selalu bentrok", "gengsi soal siapa paling ahli", "warisan yang tidak diinginkan", "surat yang salah alamat", "kebiasaan jujur di waktu yang salah", "ketakutan pada hal sepele", "tamu yang tidak pernah datang", "gelar juara yang diperebutkan tiap minggu"]
POINTS = ["ikuti orang yang salah, bukan orang yang benar", "penonton tahu lebih dulu daripada tokohnya", "orang paling pendiam selalu memegang kuncinya", "mulai dari akibat, baru sebabnya", "semua orang punya alasan yang masuk akal", "masalah besar diperlakukan sepele, masalah sepele diperlakukan besar", "ceritanya dari sisi orang yang dirugikan", "tidak ada yang mengaku salah sampai detik terakhir", "setiap orang mendengar setengah kalimat", "yang kecil mengalahkan yang besar dengan cara tak terduga"]

IDEAS = """Kamu merancang dunia untuk kanal video motion pendek berbahasa Indonesia: bisa cerita bertokoh, narasi, penjelasan, tanpa kata, atau bentuk lain. Susun {count} arah yang sangat berbeda satu sama lain.
Tiap arah punya bahan undian. "place" dan "cast", bila ada, wajib dipakai kecuali berlawanan dengan keinginan pemilik. Dari sisanya, satu saja yang jadi inti; yang lain cukup terasa, jangan disebut satu per satu.
- Keinginan pemilik selalu menang dan dipakai utuh: bentuk, tokoh, nama, tempat, dan suasana yang ia sebut tidak boleh diganti atau diperhalus. Undian hanya mengisi yang tidak ia sebut; buang bahan yang bertentangan. Bila keinginannya sudah lengkap, ketiga arah adalah tiga cara menjalankan ide itu, bukan tiga ide lain.
- "title": nama kanal 2 sampai 4 kata, atau persis seperti yang disebut pemilik; khas, tanpa kata "Dunia", "Cerita", atau "Kisah".
- "pitch": 2 kalimat pendek seperti bercerita ke teman, masing-masing paling banyak 18 kata: siapa saja orangnya (sebut jenis dan pekerjaannya), lalu masalah apa yang terus muncul. Untuk kanal tanpa tokoh: apa yang ditonton, lalu apa yang membuat orang menunggu episode berikutnya; jangan mengarang tokoh. Jangan memakai kata "hidup berdampingan" atau "masalahnya". Jangan menyebut kata nada, gaya, atau sudut pandang.
- "people": tokoh utama, sebanyak yang dibutuhkan (1 sampai 5), masing-masing 3 sampai 7 kata ("bebek penjaga loket yang pelupa"). Untuk kanal tanpa tokoh, isi 3 hal yang selalu tampil di layar.
- "sample": satu contoh kejadian, paling banyak 20 kata, yang hanya bisa terjadi di dunia ini.
- "colors": isi hanya bila keinginan pemilik menyiratkan suasana atau warna tertentu; 6 warna heksadesimal: 4 warna utama, lalu yang paling terang, lalu yang paling gelap. Selain itu kosongkan, mesin yang memilih.
- Jangan memakai tokoh terkenal atau merek. Hindari nama dan tempat yang paling umum, misalnya Budi, Siti, Raka, Ayu, warung kopi, kantor biasa.
{avoid}
Jawab hanya JSON: {{"worlds": [{{"title": "...", "pitch": "...", "people": ["...", "...", "..."], "sample": "...", "colors": []}}]}}"""

BUILD = """Kamu kepala penulis kanal video motion pendek berbahasa Indonesia. Lengkapi dunia di bawah menjadi bahan puluhan episode.

"voice": cara kanal ini bercerita.
- "tone": nada, paling banyak 8 kata. "angle": cara bercerita yang khas dan berlaku untuk cerita apa pun, satu kalimat. "rules": 3 sampai 5 kebiasaan orang atau tempat ini yang terlihat atau terdengar; jangan menetapkan satu masalah atau benda yang sama untuk semua episode, karena tiap episode harus punya masalah baru. "avoid": 2 sampai 4 hal yang tidak pernah dilakukan kanal ini, ditulis sebagai bendanya tanpa kata "tidak" atau "jangan" ("pertengkaran dengan kekerasan").
"cast": {count} Mereka mudah dibedakan dari jauh, dan hubungannya melahirkan cerita.
- "name": ambil dari daftar nama undian, boleh diberi sapaan yang cocok ("Mbah Lurin"); pakai nama lain hanya bila pemilik memintanya. "role": 2 sampai 5 kata. "traits": sifat, paling banyak 10 kata. "speaking_style": cara bicara yang langsung dikenali tanpa melihat gambarnya. "catchphrases": 1 sampai 3 kata atau ucapan pendek khasnya.
- "brief": bentuk tubuhnya, hanya dari pilihan ini: {fields}
  extras boleh kosong, paling banyak 2. Bila bentuk yang dibayangkan tidak ada di pilihan, ambil yang terdekat lalu tambahkan "drawn" di tokohnya, di luar "brief": bagian yang kamu gambar sendiri, paling banyak 6 (sayap, tanduk rusa, jubah, tempurung). {drawn}
  Buat siluetnya beragam: beda build, species, atau outfit. Hewan, robot, dan makhluk tetap berpakaian bila itu menambah watak; Topi, celemek, dan outfit yang sama pada banyak tokoh membuat mereka mirip; ulangi hanya bila itu seragam yang disengaja. outfit "tanpa" berarti tidak berpakaian dan tidak berlaku untuk manusia.
"places": 0 sampai 3 tempat yang dipakai berulang; kosongkan bila kanalnya tidak butuh ruangan, masing-masing satu kalimat berisi jenis tempat, ukuran, dan 4 sampai 6 benda yang harus ada. Tempat harus bisa dibangun sebagai ruangan atau pekarangan kecil.
- Tanpa tokoh terkenal atau merek. Keinginan pemilik di "wish" dipakai apa adanya, lebih kuat daripada semua petunjuk di atas.

Jawab hanya JSON:
{{"voice": {{"tone": "...", "angle": "...", "rules": ["..."], "avoid": ["..."]}}, "cast": [{{"name": "...", "role": "...", "traits": "...", "speaking_style": "...", "catchphrases": ["..."], "brief": {{"species": "...", "build": "...", "outfit": "...", "age": "...", "gender": "...", "hat": "", "extras": []}}}}], "places": [{{"name": "2 sampai 4 kata", "sentence": "..."}}]}}"""


CAST_SOME = "sebanyak yang dibutuhkan kanal ini, 1 sampai 6, biasanya 3 atau 4. Tokoh yang disebut pemilik wajib ada, dengan nama dan rupa yang ia sebut."
CAST_NONE = "kosongkan, []. Kanal ini tidak memakai tokoh. Abaikan petunjuk tokoh di bawah."


def _json(s: str) -> dict:
    from .series_work import parse
    return parse(s)


def _colors(L) -> list[str]:
    return [c.lower() for c in L] if isinstance(L, list) and len(L) == 6 and all(isinstance(c, str) and re.fullmatch(r"#[0-9a-fA-F]{6}", c) for c in L) else []


def _need_llm() -> None:
    if not llm.is_ready():
        raise ValueError("kunci LLM belum diisi. Buka Pengaturan")


def has_blender() -> bool:
    from .asset_jobs import _need_blender
    try:
        _need_blender()
    except ValueError:
        return False
    return True


def _ask(messages: list, accept, on_cost=lambda c: None) -> tuple:
    """Ask, check, and send the mistakes back. Returns what accept() made and the cost."""
    spent, first, problem = 0.0, messages, ""
    for _ in range(ATTEMPTS):
        if spent >= JOB_LIMIT:
            break
        m, u = llm.call(messages, max=14000)
        spent += u.get("rupiah") or 0
        on_cost(spent)
        try:
            if u.get("stop_reason") == "length":
                raise ValueError("jawaban terpotong. Pikirkan lebih singkat, lalu kirim JSON lengkap")
            return accept(_json(m.get("content") or "")), round(spent, 2)
        except ValueError as e:
            problem = str(e)
            messages = [*first, {"role": "assistant", "content": m.get("content") or "(kosong)"}, {"role": "user", "content": f"Belum bisa dipakai:\n{problem[:2500]}\n\nPerbaiki itu saja, lalu kirim ulang seluruh JSON."}]
    raise RuntimeError(f"jawaban modelnya belum bisa dipakai setelah {ATTEMPTS} kali: {problem[:300]}")


# ------------------------------------------------------------- three directions
START = "Ba Be Bo Ca Ce Da De Do Du Fa Ga Ge Gu Ja Je Jo Ka Ke Ku La Le Lo Lu Ma Me Mu Na Ni No Pa Pe Ra Re Ro Ru Sa Se So Su Ta Te To Tu Wa Wi Ya Yu Za A E I O U".split()
MIDDLE = "l r n m d s w y k t b l r n m s nd mb ng rt rm nt".split()
END = "a i o an in ar ir un is ap at em on ut ek as".split()
RUDE = re.compile("asu|tai|babi|anj|kont|memek|peler|pele|jemb|ngent|ngew|ento|tete|toket|bego|tolol|goblo|lont|sundal|perek|mani|bura|jand|maho|nazi|allah|nabi|yesu|setan|mati|bangs|kamp|jancu|pant|bokon|peju|coli|sange|lend")


def draw_names(seed: str, count: int, taken=()) -> list[str]:
    """Names to pick from: every model has a few favourites that it gives to everybody."""
    r, out, taken = Random(f"names/{seed}"), [], {t.lower() for t in taken}
    while len(out) < count:
        n = r.choice(START) + r.choice(MIDDLE) + r.choice(END)
        if n.lower() not in taken and not RUDE.search(n.lower()) and all(n[0] != x[0] or n[-1] != x[-1] for x in out):
            out.append(n)
    return out


RICH = 60  # letters; a wish longer than this is a description, not a topic


def draw_lots(seed: str, count: int, tone: str = "", kind: str = "", form: str = "") -> list[dict]:
    """Raw material per direction. Without a wish there are millions of combinations."""
    r = Random(f"lots/{seed}")
    take = lambda L: r.sample(L, count)  # noqa: E731
    forms = [form or r.choice([FORMS[0], FORMS[0], *FORMS]) for _ in range(count)]
    rows = zip(forms, take(PLACES), take(RELATIONS), take(TROUBLES), take(POINTS), take(TONES))
    return [{"form": f, "place": a, "relation": b, "trouble": c, "angle": d, "tone": tone or e, "cast": CASTS.get(kind) or kind or CASTS[r.choice(["campur", "campur", "manusia", "hewan", "benda", "khayalan"])]} for f, a, b, c, d, e in rows]


def ideas(j: dict) -> dict:
    """Three directions for the owner to choose from. Free text wins over everything that is drawn."""
    _need_llm()
    about, place, tone, kind, form = (world._text(j.get(k), n, what) for k, n, what in (("about", 1500, "tentang apa"), ("place", 120, "tempat"), ("tone", 80, "nada"), ("cast", 80, "pemeran"), ("form", 80, "bentuk")))
    seeds = [uuid.uuid4().hex[:12] for _ in range(3)]
    lots = draw_lots(seeds[0], 3, tone, kind, form)
    if place:
        for x in lots:
            x["place"] = place
    if len(about) >= RICH:  # the owner already has a picture in mind: keep what was asked and one spark, drop the rest
        said = {"place": place, "tone": tone, "cast": kind, "form": form}
        lots = [{"angle": x["angle"], **{k: x[k] for k, v in said.items() if v}} for x in lots]
    known = [W["title"] for k in world.ids() if (W := world.read(k))]
    earlier = [world._text(x, 60, "judul") for x in (j.get("avoid") or [])[:12]] if isinstance(j.get("avoid"), list) else []
    system = IDEAS.format(count=3, avoid=f"- Sudah ada atau sudah ditolak, jangan mirip: {'; '.join([*known, *earlier])}" if known or earlier else "")
    request = f"Keinginan pemilik: {about or '(bebas)'}\n\nBahan undian:\n" + "\n".join(f"{i}. " + json.dumps(x, ensure_ascii=False) for i, x in enumerate(lots, 1))

    def accept(d: dict) -> list[dict]:
        L = d.get("worlds")
        if not isinstance(L, list) or len(L) != 3:
            raise ValueError('"worlds" harus berisi tepat 3 arah')
        out, errors = [], []
        for i, x in enumerate(L):
            if not isinstance(x, dict) or not all(isinstance(x.get(k), str) and x[k].strip() for k in ("title", "pitch", "sample")) or not isinstance(x.get("people"), list) or not x["people"]:
                errors.append(f"worlds[{i}]: isi title, pitch, people, dan sample")
                continue
            out.append({"title": x["title"].strip()[:60], "pitch": x["pitch"].strip()[:400], "people": [str(p)[:80] for p in x["people"][:5]], "sample": x["sample"].strip()[:300], "lot": lots[i], "kind": kind, "seed": seeds[i], **({"colors": c} if (c := _colors(x.get("colors"))) else {}), "palette": cast.dna(seeds[i], c)["palette"]})
        if errors:
            raise ValueError("\n".join(errors))
        return out
    L, cost = _ask([{"role": "system", "content": system}, {"role": "user", "content": request}], accept)
    key = uuid.uuid4().hex[:12]
    world.WORK.mkdir(parents=True, exist_ok=True)
    video.write(world.WORK / "ideas.json", {"key": key, "about": about, "ideas": L})
    return {"key": key, "ideas": L, "cost": cost}


def create(j: dict) -> dict:
    """Turn one of the last three directions into a world and start building it."""
    _need_llm()
    f = world.WORK / "ideas.json"
    last = json.loads(f.read_text("utf8")) if f.is_file() else {}
    n = j.get("pick")
    if j.get("key") != last.get("key") or not isinstance(n, int) or isinstance(n, bool) or not 0 <= n < len(last.get("ideas", [])):
        raise ValueError("pilihan itu sudah kedaluwarsa. Minta arah baru")
    x = last["ideas"][n]
    world.DIR.mkdir(exist_ok=True)
    with world._locked("new"):
        id_ = world.new_id(x["title"])
        video.write(world.file(id_), {"id": id_, "title": x["title"], "about": x["pitch"], "tone": x["lot"].get("tone", ""), "form": x["lot"].get("form", ""), "cast": x["kind"] or ("tanpa tokoh" if x["lot"].get("cast") == CASTS["tanpa tokoh"] else ""), "colors": x.get("colors", []), "angle": x["lot"]["angle"], "rules": [], "avoid": [], "seed": x["seed"], "wish": last.get("about", ""), "sample": x["sample"], "people_ideas": x["people"], "lot": x["lot"], "style": "", "characters": [], "sets": [], "people": {}, "place_ideas": [], "created": round(time.time()), "rev": 1})
    launch(id_)
    return {"id": id_}


def spice(seed: str) -> str:
    """An unusual angle for one video, so the same request does not lead to the same story twice."""
    from .series_work import CONFLICTS
    r = Random(f"spice/{seed}")
    k = r.choice(list(CONFLICTS))
    return f"Pancingan ide, abaikan bila permintaan pemilik sudah punya arahnya sendiri: {k} ({CONFLICTS[k]}); {r.choice(POINTS)}. Pikirkan dulu lima kemungkinan, termasuk bentuk yang bukan dialog, lalu pilih yang paling tidak terduga tetapi masuk akal, bukan yang pertama muncul."


# ------------------------------------------------------------- building
def _file(id_: str):
    return world.WORK / f"{world.file(id_).stem}.job.json"


def state(id_: str) -> dict | None:
    f = _file(id_)
    try:
        J = json.loads(f.read_text("utf8")) if f.is_file() else None
    except ValueError:
        J = None
    if J and J["status"] == "running" and not (J.get("pid") is None and time.time() - J["start"] < 15) and not tools._alive(J.get("pid") or 0):
        J |= {"status": "failed", "error": "Pekerjaannya berhenti di tengah jalan. Tekan Coba lagi; yang sudah jadi dipakai lagi"}
    return J


def _mark(id_: str, run: str, **k) -> bool:
    with world._locked(f"{id_}.job"):
        f = _file(id_)
        J = json.loads(f.read_text("utf8")) if f.is_file() else {}
        if J.get("run") != run:
            return False
        video.write(f, {**J, **k})
    return True


def launch(id_: str) -> dict:
    _need_llm()
    if (J := state(id_)) and J["status"] == "running":
        raise ValueError("dunia ini masih dibangun")
    run = uuid.uuid4().hex[:12]
    with world._locked(f"{id_}.job"):
        video.write(_file(id_), {"run": run, "status": "running", "start": time.time(), "activity": "Memikirkan tokoh dan cara berceritanya", "rupiah": 0})
    with (world.WORK / f"{id_}.log").open("w", encoding="utf8") as f:
        p = subprocess.Popen([sys.executable, "-m", "stage.world_work", id_, run], stdout=f, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, cwd=ROOT, start_new_session=os.name != "nt", env={**os.environ, "PYTHONIOENCODING": "utf8"})
    tools._CHILDREN[p.pid] = p
    _mark(id_, run, pid=p.pid)
    return {"ok": True}


def cancel(id_: str) -> None:
    """A run that lost its number stops at its next step."""
    _file(id_).unlink(missing_ok=True)


def check_build(d: dict, cast_wanted: bool = True) -> dict:
    """The answer of the model, cleaned. All mistakes are raised together, with the choices."""
    from .suggest import choices
    errors, v = [], d.get("voice") if isinstance(d.get("voice"), dict) else {}
    text = lambda x, n: " ".join(str(x or "").split())[:n]  # noqa: E731
    voice = {"tone": text(v.get("tone"), 160), "angle": text(v.get("angle"), 300), **{k: [text(x, 200) for x in (v.get(k) if isinstance(v.get(k), list) else []) if text(x, 200)][:6] for k in ("rules", "avoid")}}
    errors += [f"voice.{k}: belum diisi" for k in ("tone", "angle", "rules") if not voice[k]]
    people, names, shapes = [], set(), set()
    L = d.get("cast") if isinstance(d.get("cast"), list) else []
    if cast_wanted and not 1 <= len(L) <= 6:
        errors.append(f"cast: isi 1 sampai 6 tokoh, sekarang {len(L)}")
    for i, x in enumerate(L[:6] if cast_wanted else []):
        if not isinstance(x, dict):
            errors.append(f"cast[{i}]: harus objek")
            continue
        p = {k: text(x.get(k), n) for k, n in (("name", 30), ("role", 60), ("traits", 120), ("speaking_style", 160))}
        errors += [f"cast[{i}].{k}: belum diisi" for k, t in p.items() if not t]
        if p["name"].lower() in names:
            errors.append(f'cast[{i}].name: "{p["name"]}" dipakai dua kali')
        names.add(p["name"].lower())
        c = x.get("catchphrases")
        p["catchphrases"] = [text(y, 60) for y in c if text(y, 60)][:4] if isinstance(c, list) else []
        b = x.get("brief") if isinstance(x.get("brief"), dict) else {}
        brief = {k: b.get(k) for k in cast.FIELDS}
        brief["hat"], brief["extras"] = brief["hat"] or "", brief["extras"] if isinstance(brief["extras"], list) else []
        for k, options in cast.FIELDS.items():
            for y in brief[k] if k == "extras" else [brief[k]]:
                if y not in options:
                    errors.append(f'cast[{i}].brief.{k}: "{text(y, 40)}" tidak ada. {choices(text(y, 40), [o for o in options if o])}')
        shape = (brief["species"], brief["build"], brief["hat"])
        if shape in shapes:
            errors.append(f"cast[{i}].brief: species, build, dan hat sama dengan tokoh lain; bedakan salah satunya")
        shapes.add(shape)
        if x.get("drawn"):
            from .characters import check_drawn
            errors += [f"cast[{i}].{e}" for e in check_drawn(x["drawn"])]
            p["drawn"] = x["drawn"]
        people.append({**p, "brief": brief})
    places = [{"name": text(x.get("name"), 60), "sentence": text(x.get("sentence"), 500)} for x in (d.get("places") if isinstance(d.get("places"), list) else []) if isinstance(x, dict) and text(x.get("sentence"), 500)][:4]
    if errors:
        raise ValueError("\n".join(errors[:12]))
    return {"voice": voice, "cast": people, "places": places}


def assign_voices(people: list[dict], voices: dict) -> list[str]:
    """A different voice for everybody while there are enough of them, fitting the person."""
    out = []
    for p in people:
        g = p["brief"].get("gender")
        fit = [v for v in voices if v[0] == {"perempuan": "F", "laki-laki": "M"}.get(g, v[0])] or list(voices)
        high = p["brief"].get("age") == "anak" or p["brief"].get("build") == "mungil"
        prefer = {"F": ["F4", "F2", "F1", "F3", "F5"], "M": ["M1", "M4", "M3", "M2", "M5"]}
        order = [v for s in ("F", "M") for v in (prefer[s] if high else prefer[s][::-1] if p["brief"].get("build") in ("gempal", "kekar") or p["brief"].get("age") == "tua" else prefer[s][2:] + prefer[s][:2]) if v in fit] or fit
        out.append(min(order, key=lambda v: (out.count(v), order.index(v))) if order else "")
    return out


def run(id_: str, job: str) -> None:
    from . import asset_jobs, asset_pictures, assets
    try:
        W = world.read(id_)
        if not W["style"]:
            known = {k: W.get(k) for k in ("title", "about", "form", "cast", "tone", "angle", "people_ideas", "sample", "wish", "lot") if W.get(k)}
            taken = sorted({str(assets._read(assets.source("character", i)).get("name", "")) for i in assets.ids("character")})
            B, _ = _ask([{"role": "system", "content": BUILD.format(count=CAST_NONE if W["cast"] == "tanpa tokoh" else CAST_SOME, fields=cast.fields_text(), drawn=characters.DRAWN)}, {"role": "user", "content": f"Dunia: {json.dumps(known, ensure_ascii=False)}\n\nNama undian: {', '.join(draw_names(W['seed'], 14, taken))}"}], lambda d: check_build(d, W["cast"] != "tanpa tokoh"), lambda c: _mark(id_, job, rupiah=round(c, 2)))
            if not _mark(id_, job, activity="Menggambar tokohnya"):
                return
            D, made, people = world.dna(W), [], {}
            examples = [assets._read(assets.source("character", i)) for i in assets.ids("character")]
            voices = asset_jobs._voices()
            for p, v in zip(B["cast"], assign_voices(B["cast"], voices)):
                card_id = asset_jobs._new_id("character", p["name"], p["name"])
                look_ = cast.choose(p["brief"], f"{W['seed']}/{card_id}/0", D, [*examples, *made])
                k = {"id": card_id, **{n: p[n] for n in ("name", "role", "traits", "speaking_style", "catchphrases")}, **look_, **({"drawn": p["drawn"]} if p.get("drawn") else {}), **({"voice": {"dalang": v}} if v else {})}
                world.write_card(k)
                made.append(k)
                people[card_id] = {"brief": p["brief"], "turn": 0}
                assets.record_origin(f"character/{card_id}", {"sentence": p["role"], "from": "", "cost": 0, "summary": f"{p['name']}, {p['role']}. {p['traits']}"[:300], "at": round(time.time())})
            style = world.make_style(W["title"], W["seed"], W["colors"])
            with world.edit(id_) as W:
                W.update(**B["voice"], characters=[k["id"] for k in made], people=people, style=style, place_ideas=B["places"])
        asset_pictures.draw([("character", k, "card") for k in W["characters"] if assets.source("character", k)])
        if not _mark(id_, job, activity="Menyiapkan tempatnya"):
            return
        if has_blender():
            for p in world.read(id_)["place_ideas"]:
                try:
                    make_place(id_, p["sentence"])
                except ValueError as e:
                    print(e, flush=True)
                    break
        _mark(id_, job, status="done", activity="")
    except (RuntimeError, ValueError) as e:
        _mark(id_, job, status="failed", error=asset_jobs._plain(str(e))[:400])
    except Exception:  # noqa: BLE001  the owner must see an end
        import traceback
        traceback.print_exc()
        _mark(id_, job, status="failed", error="Ada yang rusak saat membangun dunianya. Tekan Coba lagi")


def make_place(id_: str, sentence: str) -> dict:
    """One more place, painted in the colours of the world. It joins the world when it is ready."""
    from . import asset_jobs
    W = world.read(id_)
    sentence = world._text(sentence, 500, "tempat")
    if len(sentence) < 4:
        raise ValueError("tulis dulu tempatnya seperti apa")
    r = asset_jobs.start({"kind": "set", "sentence": sentence, "world": id_})
    with world.edit(id_) as W:
        W["place_ideas"] = [p for p in W["place_ideas"] if p["sentence"] != sentence]
    return r


if __name__ == "__main__":
    run(sys.argv[1], sys.argv[2])
