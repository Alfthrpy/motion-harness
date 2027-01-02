"""The agent tools (SPEC-010). CLI and MCP call the same functions. Short answers; details are in files."""
import json
import os
import subprocess
import sys
import time

from . import assets, modules, quality, review, characters, series, video, world
from .direction import CAMERA_MOVES, number_script, library
from .environment import ROOT
from .music import owned
from .suggest import choices

LIMIT = 6000


def _reply(d: dict, next_step: str, limit: int = LIMIT) -> dict:
    d = {**d, "next_step": next_step}
    s = json.dumps(d, ensure_ascii=False)
    if len(s) <= limit:
        return d
    f = ROOT / "out/answer.json"
    f.parent.mkdir(exist_ok=True)
    f.write_text(s, "utf8")
    return {"brief": s[: limit - 400], "complete": str(f), "next_step": next_step}


def start(id: str, request: str = "", script: str = "") -> dict:
    """Mulai atau lanjutkan satu video. Bila konteksmu hilang, panggil ini dengan id yang sama."""
    d = video.folder(id)
    new = not d.is_dir()
    d.mkdir(parents=True, exist_ok=True)
    c = d / "notes.json"
    C = json.loads(c.read_text("utf8")) if c.is_file() else {"request": "", "attempts": {}}
    if new:
        C["world"] = world.scope()
    if request:
        C["request"] = request
    if script:
        n = d / "script.txt"
        if n.is_file() and n.read_text("utf8").strip() != script.strip():
            raise ValueError("naskah pemilik sudah tersimpan dan berbeda. Naskah tidak boleh diubah agen; minta pemilik mengganti script.txt sendiri")
        n.write_text(script, "utf8")
    video.write(c, C)
    existing = {n: (d / f).is_file() for n, f in (("direction", "direction.json"), ("voice", "audio.wav"), ("sheet", "sheet.jpg"), ("draft", "draft.mp4"), ("final", "final.mp4"))}
    if not existing["direction"]:
        next_step = "Baca guide('direction'), pilih bahan dengan search(), lalu write_direction()" + (". Dialog ditulis sebagai nomornya: {\"script\": 1, \"emotion\": ..., \"camera\": ..., \"actions\": [...]}, tanpa tokoh dan teks; semua nomor dipakai sekali dan berurutan" if (d / "script.txt").is_file() else "")
    elif not existing["voice"]:
        next_step = "voice('create')"
    elif not existing["draft"]:
        next_step = "check() untuk tata letak, perbaiki temuannya, preview() bila bisa melihat gambar, lalu render('draft')"
    else:
        next_step = "check(), lalu render('final') bila bersih"
    info, first_step = review.for_agent(id)
    next_step = first_step or next_step
    content = {"id": id, "new": new, **({"review": info} if info else {}), "request": C["request"], "existing": existing, **({"world": told} if (told := world.briefing(C.get("world"))) and "Dunia kanal ini" not in C["request"] else {}), **({"owner_script": number_script((d / "script.txt").read_text("utf8"))[:12000]} if (d / "script.txt").is_file() else {}), **({"direction": json.loads((d / "direction.json").read_text("utf8"))} if existing["direction"] else {})}
    room = 24000 - len(json.dumps(content, ensure_ascii=False)) - len(next_step) - 200  # the series may never push the direction out of the reply
    if room > 300 and (told := series.context(id, min(room, 3000 if existing["direction"] else 4500))):
        content["series"] = told
    return _reply(content, next_step, 24000)


def guide(topic: str = "") -> str:
    existing = {f.stem: f for f in sorted((ROOT / "guides").glob("*.md"))}
    if topic not in existing:
        return f"Topik: {', '.join(existing)}" if not topic else f'topik "{topic}" tidak ada. {choices(topic, existing)}'
    return existing[topic].read_text("utf8")


PROP_NOTES = {"kue": "kue ulang tahun utuh dengan lilin; kue yang sudah habis digambar sebagai piring_kosong", "piring": "piring berisi makanan", "piring_kosong": "piring tanpa isi: makanannya sudah habis",
              "kotak": "kardus tertutup; bisa menyembunyikan benda", "kertas": "surat, tagihan, atau catatan bergaris; tulisannya tidak terbaca", "ponsel": "layarnya tidak terbaca; isi layar lewat card"}


def search(kind: str, word: str = "") -> dict:
    """kind: characters, set, actions, emotion, props, sounds, modules, gestures, camera, music, furniture, series (word=id seri untuk isi lengkapnya)."""
    P = library()
    read = lambda f: json.loads(f.read_text("utf8"))
    if kind == "characters":
        D = {i: {k: v for k, v in read(ROOT / "characters" / f"{i}.json").items() if k in ("name", "role", "traits", "speaking_style", "catchphrases")} for i in P["characters"]}
    elif kind == "set":
        D, newest = {}, {}
        for i in P["set"]:
            n, _, v = i.partition("@")
            newest[n] = max(newest.get(n, 0), int(v or 1))
        for i in P["set"]:
            if int(i.partition("@")[2] or 1) < newest[i.partition("@")[0]]:
                continue  # older versions stay for the videos that use them
            s = read(ROOT / "set" / i / "set.json")
            t = {}
            for n, v in s["points"].items():
                t.setdefault(v["kind"], []).append(n)
            D[i] = {"name": s.get("name", i), "purpose": s.get("purpose", ""), **t}
    elif kind in ("actions", "emotion"):
        D = {k: {x: y for x, y in v.items() if x in ("purpose", "content", "required") and y} for k, v in P[kind].items()}
    elif kind == "sounds":
        from .sound import SOUNDS
        D = {k: v[1] for k, v in SOUNDS.items()}
    elif kind in ("modules", "gestures"):
        D = {f.stem: {k: v for k, v in read(f).items() if k in ("purpose", "content", "example", "status")} for f in (ROOT / ("modules" if kind == "modules" else "library/gestures")).glob("*.json")}
    elif kind == "props":
        D = {k: PROP_NOTES.get(k, "bisa dipegang") for k in P["props"]}
    elif kind == "furniture":
        from .factory.catalog import CATALOG
        D = {k: {"size": [v["w"], v["h"], v["d"]] if "w" in v else v.get("size"), "purpose": v.get("purpose", "")} for k, v in CATALOG.items()}
    elif kind == "camera":
        D = {"wide": "seluruh ruangan dan tokoh", "extreme_close_<tokoh>": "mata dan mulut", "close_<tokoh>": "kepala dan bahu", "medium_<tokoh>": "pinggang ke atas", "full_<tokoh>": "kepala sampai kaki", "two_<a>_<b>": "dua orang", "shoulder_<a>_<b>": "dari belakang a melihat b", "prop_<benda>": "benda dari dekat", "camera_move": list(CAMERA_MOVES)}
    elif kind == "music":
        from .songs import SONGS, MOODS
        D = {"mood": {k: {"purpose": v, "songs": {n: L["feeling"] for n, L in SONGS.items() if L["mood"] == k}} for k, v in MOODS.items()}, "none": "hening; kuat untuk bagian yang serius", "line_commands": {"stop": "musik putus di kata itu", "in": "musik mulai lagi; boleh ganti lagu", "up": "lebih keras", "down": "lebih pelan"}}
        D |= {n: "musik milik pemilik" for n in owned()}
    elif kind == "series":
        D = series.for_search(word)
    else:
        raise ValueError(f'jenis "{kind}" tidak ada. {choices(kind, ["characters", "set", "actions", "emotion", "props", "sounds", "modules", "gestures", "camera", "music", "furniture", "series"])}')
    D = assets.offered(kind, D)  # the owner can hide assets; videos that use them stay valid
    if word:
        D = {k: v for k, v in D.items() if all(w in (k + json.dumps(v, ensure_ascii=False)).lower() for w in word.lower().split())}
    if kind == "series":
        return _reply({kind: D}, "Usulkan episode dengan create('episodes', {...}); bentuknya di guide('series')" if D else "Belum ada seri yang cocok. Bentuknya di guide('series')")
    return _reply({kind: D}, "Nama di atas dipakai persis di arahan" if D else "Tidak ada yang cocok. Buat sendiri lewat create(); baca guide('create')")


def _story_actions(A: dict) -> dict[tuple, int]:
    """Actions that move the story, counted per scene. They may be retimed or moved to another line, but not dropped."""
    n = {}
    for i, s in enumerate(A["scenes"]):
        for b in s["lines"]:
            for x in b.get("actions") or []:
                if x.get("do") in ("walk", "take", "put", "give", "eat"):
                    k = (i, x.get("who") or b.get("character"), x["do"], x.get("prop") or "")
                    n[k] = n.get(k, 0) + 1
    return n


def _guard_actions(id: str, old: dict, new: dict, reason: str) -> None:
    """After a finding, a cheap model tends to delete the action so the finding goes away (H2)."""
    dialogue = lambda A: [[b.get("text") for b in s["lines"]] for s in A["scenes"]]  # noqa: E731
    if dialogue(old) != dialogue(new):
        return
    a, b = _story_actions(old), _story_actions(new)
    missing = [f"adegan {k[0]}: {k[1]} {k[2]} {k[3]}".strip() for k, v in a.items() if b.get(k, 0) < v]
    if missing and not reason:
        raise ValueError(f'aksi cerita hilang: {"; ".join(missing)}. Kembalikan dan perbaiki posisinya (jalan lebih dulu, atau pindahkan bendanya). Bila memang harus dibuang, sertakan "drop_actions": "alasannya" di arahan; pemilik akan membacanya')
    if missing:
        with (video.folder(id) / "dibuang.jsonl").open("a", encoding="utf8") as f:
            f.write(json.dumps({"actions": missing, "reason": reason}, ensure_ascii=False) + "\n")


def write_direction(id: str, direction: dict | str, line: str = "") -> dict:
    """Simpan dan periksa arahan. Semua galat dikembalikan sekaligus. Untuk mengubah satu baris saja: line="0.2" dan arahan berisi baris pengganti itu. Untuk mengubah posisi, benda, atau musik satu adegan: line="0" dan arahan berisi kunci yang diganti saja."""
    if isinstance(direction, str):
        try:
            direction = json.loads(direction)
        except json.JSONDecodeError as e:
            raise ValueError(f"JSON rusak di baris {e.lineno} kolom {e.colno}: {e.msg}. Di sekitar: {direction[max(0, e.pos - 40):e.pos + 20]!r}") from None
    if isinstance(direction, dict) and ("adegan" in direction or "baris" in direction):
        raise ValueError('kunci arahan sekarang bahasa Inggris: "scenes", "lines", "character", "text". Lihat guide("direction")')
    reason = str(direction.pop("drop_actions", "") or "").strip() if isinstance(direction, dict) else ""
    if not line and isinstance(direction, dict) and "scenes" not in direction and isinstance(direction.get("script"), int) and (video.folder(id) / "direction.json").is_file():
        numbers = [f"{i}.{j}" for i, s in enumerate(video.load(id)["scenes"]) for j, b in enumerate(s["lines"]) if b.get("text")]  # one line was sent without saying where it belongs
        line = numbers[direction["script"] - 1] if 0 < direction["script"] <= len(numbers) else ""
    if line:
        a, _, b = line.partition(".")
        A = video.load(id)
        if a.isdigit() and not b and int(a) < len(A["scenes"]):  # scene contents: positions, props, music, and so on; lines that were not sent stay
            A["scenes"][int(a)] = {**A["scenes"][int(a)], **direction}
        elif not (a.isdigit() and b.isdigit() and int(a) < len(A["scenes"]) and int(b) < len(A["scenes"][int(a)]["lines"])):
            raise ValueError(f'baris "{line}" tidak ada. Tulis adegan.baris, misalnya 0.2. Adegan: {[len(s["lines"]) for s in A["scenes"]]} baris, dihitung dari 0')
        else:
            old_line = A["scenes"][int(a)]["lines"][int(b)]
            A["scenes"][int(a)]["lines"][int(b)] = direction if {"text", "pause", "script"} & set(direction) else {**{k: old_line[k] for k in ("character", "text", "pause") if k in old_line}, **direction}
        direction = A
    from .story import notes
    d = video.folder(id)
    old = video.load(id) if (d / "plan.json").is_file() and (d / "direction.json").is_file() else None
    A = video.save_direction(id, direction, (lambda A: _guard_actions(id, old, A, reason)) if old else None)
    return _reply({"saved": f"video/{id}/direction.json", "scenes": len(A["scenes"]), "lines": sum(len(s["lines"]) for s in A["scenes"]), "story_notes": notes(A)}, "Pertimbangkan catatan cerita, lalu voice('create')")


def voice(action: str, id: str = "", provider: str = "", character: str = "", choice: str = "") -> dict:
    """action: check, list, suggest, choose, cost, create."""
    from . import voice as S
    if action == "check":
        return _reply({n: S.provider(n).check() for n in ([provider] if provider else S.PROVIDERS)}, "voice('create') bila siap")
    name = provider or "dalang"
    if action == "list":
        return _reply({"voice": S.provider(name).voices()}, "voice('suggest', character='...') untuk usulan dari kartu")
    if action in ("suggest", "choose"):
        f = ROOT / "characters" / f"{character}.json"
        if not f.is_file():
            raise ValueError(f'character "{character}" tidak ada. {choices(character, library()["characters"])}')
        k, D = json.loads(f.read_text("utf8")), S.provider(name).voices()
        if action == "choose":
            if choice not in D:
                raise ValueError(f'pilih: suara "{choice}" tidak ada di {name}. {choices(choice, D)}')
            current = k.setdefault("voice", {}).get(name)
            if current and current != choice:  # cards are shared; a character's voice must not change in other videos
                raise ValueError(f'{character} sudah memakai suara {name} "{current}" di semua video. Pakai itu. Bila video ini memang perlu suara lain, tulis di arahan: "voice": {{"provider": "{name}", "characters": {{"{character.split("@")[0]}": "{choice}"}}}}')
            k["voice"][name] = choice
            video.write(f, k)
            return _reply({"character": character, name: choice}, "voice('create')")
        traits = set(f"{k.get('role', '')} {k.get('traits', '')} {k.get('speaking_style', '')}".lower().replace(",", " ").split())
        used = {json.loads(q.read_text("utf8")).get("voice", {}).get(name) for q in (ROOT / "characters").glob("*.json") if q != f}
        ordered = sorted(D, key=lambda s: (s in used, -len(traits & set(str(D[s]).lower().replace(",", " ").split()))))[:3]
        if not S.provider(name).paid:
            import soundfile as sf
            example = f"Halo, saya {k['name']}. {' '.join(str(x).capitalize() + '.' for x in k.get('catchphrases', [])[:2])}"
            output = {}
            for s, (x, sr, *_) in zip(ordered, S.create(name, [{"text": example, "voice": s} for s in ordered])):
                g = ROOT / "out/voice-samples" / f"{character}-{s}.wav"
                g.parent.mkdir(parents=True, exist_ok=True)
                sf.write(g, x, sr)
                output[s] = {"traits_list": D[s], "example": str(g)}
        else:
            output = {s: {"traits_list": D[s]} for s in ordered}
        return _reply({"suggestions": output}, f"voice('choose', character='{character}', provider='{name}', choice='{ordered[0]}')")
    if action == "cost":
        n, limit, b = video.voice_lines(video.load(id))
        return _reply({**S.cost_plan(S.provider(n), [x for _, x in b]), "bounds": limit}, "voice('create')")
    if action == "create":
        return _reply(video.prepare(id), "check() sekarang, sebelum render: tata letak sudah bisa diperiksa. Lalu preview() bila bisa melihat gambar")
    raise ValueError(f'action "{action}" tidak ada. {choices(action, ["check", "list", "suggest", "choose", "cost", "create"])}')


def preview(id: str, times: list[float] | None = None, line: str = "") -> dict:
    """Lembar frame. line="0.2" menampilkan enam frame dari adegan 0 baris 2."""
    return _reply(video.preview(id, times, line or None), "Buka gambar lembar. Bila ada yang salah, ubah arahan; bila tidak, render('draft')")


def create(kind: str, content: dict | str, wait: int = 50) -> dict:
    """Buat tokoh, set, gerak, atau modul. Hasil gerak dan modul masuk karantina sampai disetujui pemilik. kind="series" atau "episodes" mengusulkan isi seri; pemilik yang memilih."""
    content = json.loads(content) if isinstance(content, str) else content
    if kind == "character":
        if isinstance(content.get("brief"), dict):
            from . import asset_jobs, world
            content = asset_jobs.from_brief(content, {"sentence": str(content.get("role") or ""), "world": world.scope()})
            content.setdefault("id", asset_jobs._new_id("character", str(content.get("name") or ""), str(content.get("role") or "")))
        return _reply(characters.save(content), f"Lihat lembarnya, lalu voice('suggest', character='{content['id']}')")
    if kind == "extra":
        return _reply(characters.save(characters.extra_character(int(content["number"]))), 'Pakai id ini di "characters"')
    if kind == "gesture":
        return _reply(modules.create_gesture(content.get("name", ""), content.get("steps") or [], content.get("purpose", "")), "Pakai sebagai aksi di arahan, lalu preview() barisnya")
    if kind == "module":
        return _reply(modules.create_module(content.get("name", ""), content.get("code", ""), {k: v for k, v in content.items() if k in ("purpose", "content", "example", "author", "license")}, content.get("set", "uji@1"), content.get("replace_it", False)), "Lihat gambarnya, lalu pasang di `modules` pada adegan")
    if kind == "set":
        from .factory.set import SetError, assemble
        if (ROOT / "set" / str(content.get("id")) / "set.json").is_file() and not content.pop("overwrite", False):
            n, _, v = str(content["id"]).partition("@")
            raise SetError([f"{content['id']} sudah ada dan mungkin dipakai video lain. Pakai id {n}@{int(v or 1) + 1}"])
        assemble(content)  # layout errors surface now, before the long job
        f = ROOT / "out/layouts" / f"{content['id']}.json"
        video.write(f, content)
        return _run_in_background("set", f"set-{content['id']}", ["set", str(f)], wait)
    if kind in ("series", "episodes"):
        from .series_work import from_agent
        return _reply(from_agent(kind, content), "BERHENTI. Usulannya menunggu dipilih pemilik di halaman Seri")
    raise ValueError(f'jenis "{kind}" tidak ada. {choices(kind, ["character", "extra", "gesture", "module", "set", "series", "episodes"])}')


def _ensure_fresh(id_: str) -> None:
    """An old plan makes the checker and the render work on a direction that no longer exists."""
    d = video.folder(id_)
    if (d / "plan.json").is_file() and (d / "direction.json").is_file() and (d / "direction.json").stat().st_mtime_ns > (d / "plan.json").stat().st_mtime_ns:
        raise ValueError("arahan berubah sejak voice('create') terakhir. Jalankan voice('create') dulu; kalau tidak, yang diperiksa dan dirender adalah arahan lama")


def check(id: str) -> dict:
    _ensure_fresh(id)
    h = quality.check(id)
    next_step = "Perbaiki temuan dari yang paling awal, lalu voice('create') dan check() lagi" if h["count"] else "render('draft')" if h["video"].startswith("belum") else "render('final'), lalu minta pemilik menilai"
    f = video.folder(id) / "dibuang.jsonl"
    if f.is_file():
        h["dropped_actions"] = [json.loads(x) for x in f.read_text("utf8").splitlines()]
    return _reply(h, next_step)


def render(id: str, mode: str = "draft", wait: int = 50) -> dict:
    """Mulai render di latar. Panggil lagi dengan isi sama untuk menanyakan kemajuan."""
    if mode not in ("draft", "final"):
        raise ValueError(f'mode "{mode}" tidak ada. {choices(mode, ["draft", "final"])}')
    _ensure_fresh(id)
    video.load(id, "plan.json")
    return _run_in_background("render", f"render-{id}-{mode}", ["render", id, "--mode", mode], wait, (video.folder(id) / "plan.json").stat().st_mtime)


def _run_in_background(tool: str, name: str, command: list[str], wait: int = 50, since: float = 0) -> dict:
    """Run a CLI command in the background; its state is in a file so another process can ask about it. A finished job that began before `since` says nothing about the current plan."""
    d = ROOT / "out/jobs"
    d.mkdir(parents=True, exist_ok=True)
    record, output = d / f"{name}.json", d / f"{name}.log"
    K = json.loads(record.read_text("utf8")) if record.is_file() else {}
    if not (K and _alive(K["pid"])) and (not K or K.get("cached") or K["start"] < since):
        with output.open("w") as f:
            p = subprocess.Popen([sys.executable, "-m", "stage", *command], stdout=f, stderr=subprocess.STDOUT, cwd=ROOT, start_new_session=os.name != "nt")
        K = {"pid": p.pid, "start": time.time(), "cached": False}
        _CHILDREN[p.pid] = p
        video.write(record, K)
    limit = time.time() + wait
    while _alive(K["pid"]) and time.time() < limit:
        time.sleep(0.4)
    content = output.read_text("utf8", "replace").strip().splitlines()
    if _alive(K["pid"]):
        return _reply({"status": "berjalan", "progress": content[-1] if content else "menyiapkan", "seconds": round(time.time() - K["start"])}, f"Panggil {tool} lagi dengan isi yang sama untuk melihat kemajuan")
    K["cached"] = True
    video.write(record, K)
    try:
        return _reply({"status": "selesai", **json.loads(content[-1])}, "check() lalu tonton hasilnya" if tool == "render" else "search('set') untuk melihat titiknya")
    except (ValueError, IndexError):
        return _reply({"status": "gagal", "error": "\n".join(content[-4:])[:900]}, "Perbaiki penyebabnya lalu ulangi")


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
