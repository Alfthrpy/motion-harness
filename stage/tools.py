"""The agent tools (SPEC-010). CLI and MCP call the same functions. Short answers; details are in files."""
import json
import os
import subprocess
import sys
import time

from . import modules, quality, review, characters, video
from .direction import CAMERA_MOVES, number_script, library
from .environment import ROOT
from .music import owned
from .suggest import choices

LIMIT = 6000


def _reply(d: dict, next_step: str, limit: int = LIMIT) -> dict:
    d = {**d, "langkah_berikutnya": next_step}
    s = json.dumps(d, ensure_ascii=False)
    if len(s) <= limit:
        return d
    f = ROOT / "out/answer.json"
    f.parent.mkdir(exist_ok=True)
    f.write_text(s, "utf8")
    return {"ringkas": s[: limit - 400], "lengkap": str(f), "langkah_berikutnya": next_step}


def start(id: str, request: str = "", script: str = "") -> dict:
    """Mulai atau lanjutkan satu video. Bila konteksmu hilang, panggil ini dengan id yang sama."""
    d = video.folder(id)
    new = not d.is_dir()
    d.mkdir(parents=True, exist_ok=True)
    c = d / "catatan.json"
    C = json.loads(c.read_text("utf8")) if c.is_file() else {"kebutuhan": "", "percobaan": {}}
    if request:
        C["kebutuhan"] = request
    if script:
        n = d / "naskah.txt"
        if n.is_file() and n.read_text("utf8").strip() != script.strip():
            raise ValueError("naskah pemilik sudah tersimpan dan berbeda. Naskah tidak boleh diubah agen; minta pemilik mengganti naskah.txt sendiri")
        n.write_text(script, "utf8")
    video.write(c, C)
    existing = {n: (d / f).is_file() for n, f in (("arahan", "arahan.json"), ("suara", "audio.wav"), ("lembar", "lembar.jpg"), ("draf", "draf.mp4"), ("final", "final.mp4"))}
    if not existing["arahan"]:
        next_step = "Baca guide('direction'), pilih bahan dengan search(), lalu write_direction()" + (". Dialog ditulis sebagai nomornya: {\"naskah\": 1, \"emosi\": ..., \"kamera\": ..., \"aksi\": [...]}, tanpa tokoh dan teks; semua nomor dipakai sekali dan berurutan" if (d / "naskah.txt").is_file() else "")
    elif not existing["suara"]:
        next_step = "voice('create')"
    elif not existing["draf"]:
        next_step = "check() untuk tata letak, perbaiki temuannya, preview() bila bisa melihat gambar, lalu render('draf')"
    else:
        next_step = "check(), lalu render('final') bila bersih"
    info, first_step = review.for_agent(id)
    next_step = first_step or next_step
    return _reply({"id": id, "baru": new, **({"tinjauan": info} if info else {}), "kebutuhan": C["kebutuhan"], "sudah_ada": existing, **({"naskah_pemilik": number_script((d / "naskah.txt").read_text("utf8"))[:12000]} if (d / "naskah.txt").is_file() else {}), **({"arahan": json.loads((d / "arahan.json").read_text("utf8"))} if existing["arahan"] else {})}, next_step, 24000)


def guide(topic: str = "") -> str:
    existing = {f.stem: f for f in sorted((ROOT / "guides").glob("*.md"))}
    if topic not in existing:
        return f"Topik: {', '.join(existing)}" if not topic else f'topik "{topic}" tidak ada. {choices(topic, existing)}'
    return existing[topic].read_text("utf8")


def search(kind: str, word: str = "") -> dict:
    """Jenis: tokoh, set, aksi, emosi, benda, bunyi, modul, gerak, kamera, musik, benda_set."""
    P = library()
    read = lambda f: json.loads(f.read_text("utf8"))
    if kind == "tokoh":
        D = {i: {k: v for k, v in read(ROOT / "characters" / f"{i}.json").items() if k in ("nama", "peran", "sifat", "cara_bicara", "kata_khas")} for i in P["tokoh"]}
    elif kind == "set":
        D = {}
        for i in P["set"]:
            s = read(ROOT / "set" / i / "set.json")
            t = {}
            for n, v in s["titik"].items():
                t.setdefault(v["jenis"], []).append(n)
            D[i] = {"nama": s.get("nama", i), "guna": s.get("guna", ""), **t}
    elif kind in ("aksi", "emosi"):
        D = {k: {x: y for x, y in v.items() if x in ("guna", "isi", "wajib") and y} for k, v in P[kind].items()}
    elif kind == "bunyi":
        from .sound import SOUNDS
        D = {k: v[1] for k, v in SOUNDS.items()}
    elif kind in ("modul", "gerak"):
        D = {f.stem: {k: v for k, v in read(f).items() if k in ("guna", "isi", "contoh", "status")} for f in (ROOT / ("modules" if kind == "modul" else "library/gestures")).glob("*.json")}
    elif kind == "benda":
        D = dict.fromkeys(P["benda"], "bisa dipegang")
    elif kind == "benda_set":
        from .factory.catalog import CATALOG
        D = {k: {"ukuran": [v["w"], v["h"], v["d"]] if "w" in v else v.get("ukuran"), "guna": v.get("guna", "")} for k, v in CATALOG.items()}
    elif kind == "kamera":
        D = {"lebar": "seluruh ruangan dan tokoh", "sangat_dekat_<tokoh>": "mata dan mulut", "dekat_<tokoh>": "kepala dan bahu", "sedang_<tokoh>": "pinggang ke atas", "penuh_<tokoh>": "kepala sampai kaki", "dua_<a>_<b>": "dua orang", "bahu_<a>_<b>": "dari belakang a melihat b", "benda_<benda>": "benda dari dekat", "gerak_kamera": list(CAMERA_MOVES)}
    elif kind == "musik":
        from .songs import SONGS, MOODS
        D = {"suasana": {k: {"guna": v, "lagu": {n: L["rasa"] for n, L in SONGS.items() if L["suasana"] == k}} for k, v in MOODS.items()}, "tanpa": "hening; kuat untuk bagian yang serius", "perintah_di_baris": {"henti": "musik putus di kata itu", "masuk": "musik mulai lagi; boleh ganti lagu", "naik": "lebih keras", "turun": "lebih pelan"}}
        D |= {n: "musik milik pemilik" for n in owned()}
    else:
        raise ValueError(f'jenis "{kind}" tidak ada. {choices(kind, ["tokoh", "set", "aksi", "emosi", "benda", "bunyi", "modul", "gerak", "kamera", "musik", "benda_set"])}')
    if word:
        D = {k: v for k, v in D.items() if all(w in (k + json.dumps(v, ensure_ascii=False)).lower() for w in word.lower().split())}
    return _reply({kind: D}, "Nama di atas dipakai persis di arahan" if D else "Tidak ada yang cocok. Buat sendiri lewat create(); baca guide('create')")


def _story_actions(A: dict) -> dict[tuple, int]:
    """Actions that move the story, counted per scene. They may be retimed or moved to another line, but not dropped."""
    n = {}
    for i, s in enumerate(A["adegan"]):
        for b in s["baris"]:
            for x in b.get("aksi") or []:
                if x.get("lakukan") in ("jalan", "ambil", "taruh", "beri", "makan"):
                    k = (i, x.get("siapa") or b.get("tokoh"), x["lakukan"], x.get("benda") or "")
                    n[k] = n.get(k, 0) + 1
    return n


def _guard_actions(id: str, old: dict, new: dict, reason: str) -> None:
    """After a finding, a cheap model tends to delete the action so the finding goes away (H2)."""
    dialogue = lambda A: [[b.get("teks") for b in s["baris"]] for s in A["adegan"]]  # noqa: E731
    if dialogue(old) != dialogue(new):
        return
    a, b = _story_actions(old), _story_actions(new)
    missing = [f"adegan {k[0]}: {k[1]} {k[2]} {k[3]}".strip() for k, v in a.items() if b.get(k, 0) < v]
    if missing and not reason:
        raise ValueError(f'aksi cerita hilang: {"; ".join(missing)}. Kembalikan dan perbaiki posisinya (jalan lebih dulu, atau pindahkan bendanya). Bila memang harus dibuang, sertakan "buang_aksi": "alasannya" di arahan; pemilik akan membacanya')
    if missing:
        with (video.folder(id) / "dibuang.jsonl").open("a", encoding="utf8") as f:
            f.write(json.dumps({"aksi": missing, "alasan": reason}, ensure_ascii=False) + "\n")


def write_direction(id: str, direction: dict | str, line: str = "") -> dict:
    """Simpan dan periksa arahan. Semua galat dikembalikan sekaligus. Untuk mengubah satu baris saja: line="0.2" dan arahan berisi baris pengganti itu. Untuk mengubah posisi, benda, atau musik satu adegan: line="0" dan arahan berisi kunci yang diganti saja."""
    if isinstance(direction, str):
        try:
            direction = json.loads(direction)
        except json.JSONDecodeError as e:
            raise ValueError(f"JSON rusak di baris {e.lineno} kolom {e.colno}: {e.msg}. Di sekitar: {direction[max(0, e.pos - 40):e.pos + 20]!r}") from None
    reason = str(direction.pop("buang_aksi", "") or "").strip() if isinstance(direction, dict) else ""
    if not line and isinstance(direction, dict) and "adegan" not in direction and isinstance(direction.get("naskah"), int) and (video.folder(id) / "arahan.json").is_file():
        numbers = [f"{i}.{j}" for i, s in enumerate(video.load(id)["adegan"]) for j, b in enumerate(s["baris"]) if b.get("teks")]  # one line was sent without saying where it belongs
        line = numbers[direction["naskah"] - 1] if 0 < direction["naskah"] <= len(numbers) else ""
    if line:
        a, _, b = line.partition(".")
        A = video.load(id)
        if a.isdigit() and not b and int(a) < len(A["adegan"]):  # scene contents: positions, props, music, and so on; lines that were not sent stay
            A["adegan"][int(a)] = {**A["adegan"][int(a)], **direction}
        elif not (a.isdigit() and b.isdigit() and int(a) < len(A["adegan"]) and int(b) < len(A["adegan"][int(a)]["baris"])):
            raise ValueError(f'baris "{line}" tidak ada. Tulis adegan.baris, misalnya 0.2. Adegan: {[len(s["baris"]) for s in A["adegan"]]} baris, dihitung dari 0')
        else:
            old_line = A["adegan"][int(a)]["baris"][int(b)]
            A["adegan"][int(a)]["baris"][int(b)] = direction if {"teks", "diam", "naskah"} & set(direction) else {**{k: old_line[k] for k in ("tokoh", "teks", "diam") if k in old_line}, **direction}
        direction = A
    from .story import notes
    d = video.folder(id)
    old = video.load(id) if (d / "rencana.json").is_file() and (d / "arahan.json").is_file() else None
    A = video.save_direction(id, direction, (lambda A: _guard_actions(id, old, A, reason)) if old else None)
    return _reply({"tersimpan": f"video/{id}/arahan.json", "adegan": len(A["adegan"]), "baris": sum(len(s["baris"]) for s in A["adegan"]), "catatan_cerita": notes(A)}, "Pertimbangkan catatan cerita, lalu voice('create')")


def voice(action: str, id: str = "", provider: str = "", character: str = "", choice: str = "") -> dict:
    """action: check, list, suggest, choose, cost, create."""
    from . import voice as S
    if action == "check":
        return _reply({n: S.provider(n).check() for n in ([provider] if provider else S.PROVIDERS)}, "voice('create') bila siap")
    name = provider or "dalang"
    if action == "list":
        return _reply({"suara": S.provider(name).voices()}, "voice('suggest', character='...') untuk usulan dari kartu")
    if action in ("suggest", "choose"):
        f = ROOT / "characters" / f"{character}.json"
        if not f.is_file():
            raise ValueError(f'character "{character}" tidak ada. {choices(character, library()["tokoh"])}')
        k, D = json.loads(f.read_text("utf8")), S.provider(name).voices()
        if action == "choose":
            if choice not in D:
                raise ValueError(f'pilih: suara "{choice}" tidak ada di {name}. {choices(choice, D)}')
            current = k.setdefault("suara", {}).get(name)
            if current and current != choice:  # cards are shared; a character's voice must not change in other videos
                raise ValueError(f'{character} sudah memakai suara {name} "{current}" di semua video. Pakai itu. Bila video ini memang perlu suara lain, tulis di arahan: "suara": {{"penyedia": "{name}", "tokoh": {{"{character.split("@")[0]}": "{choice}"}}}}')
            k["suara"][name] = choice
            video.write(f, k)
            return _reply({"tokoh": character, name: choice}, "voice('create')")
        traits = set(f"{k.get('peran', '')} {k.get('sifat', '')} {k.get('cara_bicara', '')}".lower().replace(",", " ").split())
        used = {json.loads(q.read_text("utf8")).get("suara", {}).get(name) for q in (ROOT / "characters").glob("*.json") if q != f}
        ordered = sorted(D, key=lambda s: (s in used, -len(traits & set(str(D[s]).lower().replace(",", " ").split()))))[:3]
        if not S.provider(name).paid:
            import soundfile as sf
            example = f"Halo, saya {k['nama']}. {' '.join(str(x).capitalize() + '.' for x in k.get('kata_khas', [])[:2])}"
            output = {}
            for s, (x, sr, *_) in zip(ordered, S.create(name, [{"teks": example, "suara": s} for s in ordered])):
                g = ROOT / "out/voice-samples" / f"{character}-{s}.wav"
                g.parent.mkdir(parents=True, exist_ok=True)
                sf.write(g, x, sr)
                output[s] = {"ciri": D[s], "contoh": str(g)}
        else:
            output = {s: {"ciri": D[s]} for s in ordered}
        return _reply({"usulan": output}, f"voice('choose', character='{character}', provider='{name}', choice='{ordered[0]}')")
    if action == "cost":
        n, limit, b = video.voice_lines(video.load(id))
        return _reply({**S.cost_plan(S.provider(n), [x for _, x in b]), "batas": limit}, "voice('create')")
    if action == "create":
        return _reply(video.prepare(id), "check() sekarang, sebelum render: tata letak sudah bisa diperiksa. Lalu preview() bila bisa melihat gambar")
    raise ValueError(f'action "{action}" tidak ada. {choices(action, ["check", "list", "suggest", "choose", "cost", "create"])}')


def preview(id: str, times: list[float] | None = None, line: str = "") -> dict:
    """Lembar frame. line="0.2" menampilkan enam frame dari adegan 0 baris 2."""
    return _reply(video.preview(id, times, line or None), "Buka gambar lembar. Bila ada yang salah, ubah arahan; bila tidak, render('draf')")


def create(kind: str, content: dict | str) -> dict:
    """Buat tokoh, set, gerak, atau modul. Hasil gerak dan modul masuk karantina sampai disetujui pemilik."""
    content = json.loads(content) if isinstance(content, str) else content
    if kind == "tokoh":
        return _reply(characters.save(content), f"Lihat lembarnya, lalu voice('suggest', character='{content['id']}')")
    if kind == "figuran":
        return _reply(characters.save(characters.extra_character(int(content["nomor"]))), "Pakai id ini di arahan.tokoh")
    if kind == "gerak":
        return _reply(modules.create_gesture(content.get("nama", ""), content.get("langkah") or [], content.get("guna", "")), "Pakai sebagai aksi di arahan, lalu preview() barisnya")
    if kind == "modul":
        return _reply(modules.create_module(content.get("nama", ""), content.get("kode", ""), {k: v for k, v in content.items() if k in ("guna", "isi", "contoh", "pembuat", "lisensi")}, content.get("set", "uji@1"), content.get("ganti", False)), "Lihat gambarnya, lalu pasang di adegan.modul")
    if kind == "set":
        from .factory.set import SetError, assemble
        if (ROOT / "set" / str(content.get("id")) / "set.json").is_file() and not content.pop("timpa", False):
            n, _, v = str(content["id"]).partition("@")
            raise SetError([f"{content['id']} sudah ada dan mungkin dipakai video lain. Pakai id {n}@{int(v or 1) + 1}"])
        assemble(content)  # layout errors surface now, before the long job
        f = ROOT / "out/layouts" / f"{content['id']}.json"
        video.write(f, content)
        return _run_in_background("set", f"set-{content['id']}", ["set", str(f)])
    raise ValueError(f'jenis "{kind}" tidak ada. {choices(kind, ["tokoh", "figuran", "gerak", "modul", "set"])}')


def _ensure_fresh(id_: str) -> None:
    """An old plan makes the checker and the render work on a direction that no longer exists."""
    d = video.folder(id_)
    if (d / "rencana.json").is_file() and (d / "arahan.json").is_file() and (d / "arahan.json").stat().st_mtime_ns > (d / "rencana.json").stat().st_mtime_ns:
        raise ValueError("arahan berubah sejak voice('create') terakhir. Jalankan voice('create') dulu; kalau tidak, yang diperiksa dan dirender adalah arahan lama")


def check(id: str) -> dict:
    _ensure_fresh(id)
    h = quality.check(id)
    next_step = "Perbaiki temuan dari yang paling awal, lalu voice('create') dan check() lagi" if h["jumlah"] else "render('draf')" if h["video"].startswith("belum") else "render('final'), lalu minta pemilik menilai"
    f = video.folder(id) / "dibuang.jsonl"
    if f.is_file():
        h["aksi_dibuang"] = [json.loads(x) for x in f.read_text("utf8").splitlines()]
    return _reply(h, next_step)


def render(id: str, mode: str = "draf", wait: int = 50) -> dict:
    """Mulai render di latar. Panggil lagi dengan isi sama untuk menanyakan kemajuan."""
    if mode not in ("draf", "final"):
        raise ValueError(f'mode "{mode}" tidak ada. {choices(mode, ["draf", "final"])}')
    _ensure_fresh(id)
    video.load(id, "rencana.json")
    return _run_in_background("render", f"render-{id}-{mode}", ["render", id, "--mode", mode], wait)


def _run_in_background(tool: str, name: str, command: list[str], wait: int = 50) -> dict:
    """Run a CLI command in the background; its state is in a file so another process can ask about it."""
    d = ROOT / "out/jobs"
    d.mkdir(parents=True, exist_ok=True)
    record, output = d / f"{name}.json", d / f"{name}.log"
    K = json.loads(record.read_text("utf8")) if record.is_file() else {}
    if not (K and _alive(K["pid"])) and not (K and not K.get("dibaca")):
        with output.open("w") as f:
            p = subprocess.Popen([sys.executable, "-m", "stage", *command], stdout=f, stderr=subprocess.STDOUT, cwd=ROOT, start_new_session=os.name != "nt")
        K = {"pid": p.pid, "mulai": time.time(), "dibaca": False}
        _CHILDREN[p.pid] = p
        video.write(record, K)
    limit = time.time() + wait
    while _alive(K["pid"]) and time.time() < limit:
        time.sleep(0.4)
    content = output.read_text("utf8", "replace").strip().splitlines()
    if _alive(K["pid"]):
        return _reply({"status": "berjalan", "kemajuan": content[-1] if content else "menyiapkan", "detik": round(time.time() - K["mulai"])}, f"Panggil {tool} lagi dengan isi yang sama untuk melihat kemajuan")
    K["dibaca"] = True
    video.write(record, K)
    try:
        return _reply({"status": "selesai", **json.loads(content[-1])}, "check() lalu tonton hasilnya" if tool == "render" else "search('set') untuk melihat titiknya")
    except (ValueError, IndexError):
        return _reply({"status": "gagal", "galat": "\n".join(content[-4:])[:900]}, "Perbaiki penyebabnya lalu ulangi")


_CHILDREN: dict[int, subprocess.Popen] = {}


def _alive(pid: int) -> bool:
    if pid in _CHILDREN:
        return _CHILDREN[pid].poll() is None
    if os.name == "nt":
        return str(pid) in subprocess.run(["tasklist", "/FI", f"PID eq {pid}"], capture_output=True, text=True).stdout
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False
