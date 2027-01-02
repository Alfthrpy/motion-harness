"""Stopping points for the owner (SPEC-014). State lives in video/<id>/review.json.

Agent: submit, answer_note. Owner through the app: add_note, reopen, decide, set_mode.
"""
import difflib
import hashlib
import json
import os
import shutil
import time
from contextlib import contextmanager

from .environment import ROOT
from .suggest import choices
from .music import music_names
from .video import folder, preview, load, prepare, replace_audio, write

STAGES = {"story": "Cerita", "board": "Papan cerita", "draft": "Draf"}
MODE = {"full": ["story", "board", "draft"], "brief": ["story", "draft"], "free": []}
MAX_ROUNDS = 3


def order(T: dict) -> list[str]:
    """The stages this video stops at. An owner who is the agent's eyes always sees the board."""
    L = list(MODE.get(T["mode"], []))
    if T.get("eyes") == "owner" and "board" not in L:
        L.insert(L.index("draft") if "draft" in L else len(L), "board")
    return L


def line_id(at: str) -> str:
    """"scenes[0].lines[2]" becomes "0.2"."""
    return at.replace("scenes[", "").replace("].lines[", ".").rstrip("]")


@contextmanager
def _edit(id_: str):
    """Read, change, save without colliding with another process."""
    k = folder(id_) / "review.keys"
    for _ in range(200):
        try:
            os.close(os.open(k, os.O_CREAT | os.O_EXCL))
            break
        except (FileExistsError, PermissionError):
            try:
                if time.time() - k.stat().st_mtime > 20:  # left over from a dead process
                    k.unlink(missing_ok=True)
            except OSError:
                pass
            time.sleep(0.05)
    else:
        raise RuntimeError("tinjauan sedang dipakai proses lain. Coba lagi")
    try:
        T = read(id_)
        yield T
        write(folder(id_) / "review.json", T)
    finally:
        k.unlink(missing_ok=True)


def read(id_: str) -> dict:
    f = folder(id_) / "review.json"
    return json.loads(f.read_text("utf8")) if f.is_file() else {"mode": "", "stages": {}, "versions": [], "notes": []}


def ensure(id_: str, mode: str = "brief") -> bool:
    """Install the review points if there are none. True when newly installed."""
    if read(id_)["mode"]:
        return False
    set_mode(id_, mode)
    from . import eyes
    set_eyes(id_, eyes.default())
    return True


def set_mode(id_: str, mode: str) -> dict:
    if mode not in MODE:
        raise ValueError(f'mode "{mode}" tidak ada. {choices(mode, MODE)}')
    with _edit(id_) as T:
        T["mode"] = mode
    return T


def set_eyes(id_: str, eyes: str) -> dict:
    """Who looks at the pictures for the agent."""
    from .eyes import EYES
    if eyes not in EYES:
        raise ValueError(f'mata "{eyes}" tidak ada. {choices(eyes, EYES)}')
    with _edit(id_) as T:
        T["eyes"], T["looks"] = eyes, 0
        if eyes == "owner" and "draft" in T["stages"]:  # the owner has already seen more than a board
            T["stages"].setdefault("board", {"status": "setuju"}).setdefault("approved_at", time.time())
    return T


def fingerprint(id_: str, stage: str) -> str:
    """Changes when the approved thing changes. Story: only its words. The rest: everything that shapes picture and sound."""
    A, h = load(id_), hashlib.sha256()
    if stage == "story":
        h.update(json.dumps([A.get("set"), A.get("characters") or [], [[s.get("set"), [[b.get("character"), b.get("text")] for b in s["lines"]]] for s in A["scenes"]]], ensure_ascii=False).encode())
        return h.hexdigest()[:20]
    d, name = folder(id_), lambda t: t if isinstance(t, str) else (t.get("card") or t.get("id") or "")
    file = [d / "direction.json", d / "plan.json", *(ROOT / "characters" / f"{name(t)}.json" for t in A.get("characters") or []), *(ROOT / "set" / s / "set.json" for s in sorted({A.get("set") or "", *(x.get("set") or "" for x in A["scenes"])} - {""})),
              ROOT / "styles" / f"{A.get('style', 'utama@1')}.json", ROOT / "library/emotions.json", ROOT / "stage/sound.py", ROOT / "stage/music.py", ROOT / "stage/songs.py", ROOT / "assets/music/index.json", *sorted((ROOT / "music").glob("*.*")), *sorted((ROOT / "engine").glob("*.js"))]
    file += [ROOT / "modules" / f"{n}{x}" for n in _module_names(A) for x in (".js", ".json")]
    for f in file:
        h.update(f.name.encode() + (f.read_bytes() if f.is_file() else b"-"))
    return h.hexdigest()[:20]


def _module_names(A: dict) -> list[str]:
    return sorted({m if isinstance(m, str) else str(m.get("name", "")) for s in A["scenes"] for m in s.get("modules") or []})


def _module_code(A: dict) -> dict:
    """The drawing code as it is now. An agent that starts again without it redraws everything to move one door."""
    code, room = {}, 14000
    for n in _module_names(A):
        f = ROOT / "modules" / f"{n}.js"
        if f.is_file() and len(c := f.read_text("utf8")) <= room:
            code[n], room = c, room - len(c)
    return {"module_code": code, "module_rule": "Kirim ulang kode ini dengan perubahan seperlunya saja (create module, replace_it: true). Yang tidak dicatat harus tetap sama persis"} if code else {}


def waiting_stage(T: dict) -> str:
    """The stage currently in the owner's hands, or empty."""
    return next((n for n, v in T["stages"].items() if v["status"] == "menunggu"), "")


def open_notes(T: dict) -> list[dict]:
    return [c for c in T["notes"] if c["status"] == "terbuka"]


def was_approved(T: dict, stage: str) -> bool:
    return bool(T["stages"].get(stage, {}).get("approved_at"))


def is_valid(id_: str, T: dict, stage: str = "draft") -> bool:
    v = T["stages"].get(stage, {})
    return v.get("status") == "setuju" and v.get("fingerprint") == fingerprint(id_, stage)


def guard(id_: str, steps: str) -> None:
    """Stop an agent that bypasses the owner. steps: arahan, suara, draf, final."""
    T = read(id_)
    needed = order(T)
    if not needed:
        return
    m = waiting_stage(T)
    if m:
        raise ValueError(f"{STAGES[m]} sedang ditinjau pemilik. Berhenti di sini dan jangan mengubah apa pun sampai pemilik menjawab")
    if steps in ("voice", "draft") and "story" in needed and not was_approved(T, "story"):
        raise ValueError(f"cerita belum disetujui pemilik. Panggil submit(id='{id_}', stage='story'), lalu berhenti")
    if steps == "draft" and "board" in needed and not was_approved(T, "board"):
        raise ValueError(f"papan cerita belum disetujui pemilik. Setelah voice('create'), panggil submit(id='{id_}', stage='board'), lalu berhenti")
    if steps == "final" and "draft" in needed and not is_valid(id_, T):
        reason = "sudah berubah sejak disetujui" if was_approved(T, "draft") else "belum disetujui pemilik"
        raise ValueError(f"draf {reason}. Render draf lagi, panggil submit(id='{id_}', stage='draft'), lalu berhenti")


def _lines(A: dict) -> list[tuple[str, str]]:
    return [(f"{i}.{j}", json.dumps(b, ensure_ascii=False, sort_keys=True)) for i, s in enumerate(A["scenes"]) for j, b in enumerate(s["lines"])]


def diff(old: dict, new: dict) -> list[dict]:
    """Lines added, changed, or removed. An insert in the middle does not make every following line count as changed."""
    a, b = _lines(old), _lines(new)
    result = []
    for kind, a0, a1, b0, b1 in difflib.SequenceMatcher(None, [x[1] for x in a], [x[1] for x in b], autojunk=False).get_opcodes():
        if kind == "equal":
            continue
        for k in range(max(a1 - a0, b1 - b0)):
            ka, kb = a0 + k < a1, b0 + k < b1
            result.append({"kind": "diubah" if ka and kb else "ditambah" if kb else "dihapus", "line": b[b0 + k][0] if kb else "", "before_change": a[a0 + k][0] if ka else ""})
    return result


def submit(id: str, stage: str, ask: list[dict] | None = None) -> dict:
    """Serahkan hasil kepada pemilik lalu berhenti bekerja. stage: story, board, draft. ask: hal yang kamu ragukan dan perlu dilihat pemilik, [{"line": "0.2", "question": "..."}]."""
    id_ = id
    ensure(id_)
    T = read(id_)
    needed = order(T)
    if stage not in STAGES:
        raise ValueError(f'stage "{stage}" tidak ada. {choices(stage, STAGES)}')
    if stage not in needed:
        raise ValueError(f"mode {T['mode']} tidak meninjau {stage}. " + (f"Tahapnya: {', '.join(needed)}" if needed else "Lanjutkan sampai render('final')"))
    guard(id_, {"story": "direction", "board": "voice", "draft": "draft"}[stage])
    pending = [c for c in open_notes(T)]
    if pending:
        raise ValueError("catatan pemilik belum dijawab: " + "; ".join(f"no {c['no']} ({c['content'][:60]})" for c in pending[:6]) + ". Perbaiki, lalu answer_note(id, no, answer) untuk tiap nomor")
    d, A = folder(id_), load(id_)
    ask = _questions(ask, A)
    if stage != "story":
        R, seg = d / "plan.json", (d / "direction.json").stat().st_mtime
        if not R.is_file() or R.stat().st_mtime < seg or not (d / "audio.wav").is_file():
            raise ValueError("suara belum dibuat untuk arahan terbaru. Panggil voice('create') dulu")
        if stage == "draft" and (not (d / "draft.mp4").is_file() or (d / "draft.mp4").stat().st_mtime < R.stat().st_mtime):
            raise ValueError("draf belum dirender untuk arahan terbaru. Panggil render(mode='draft') dulu")
    v = d / "versions"
    v.mkdir(exist_ok=True)
    n = len(T["versions"]) + 1
    prev = T["versions"][-1]["n"] if T["versions"] else 0
    changes = diff(json.loads((v / f"{prev}-direction.json").read_text("utf8")), A) if prev and (v / f"{prev}-direction.json").is_file() else []  # history may be missing after a copy or a cleanup
    requested = {c["line"] for c in T["notes"] if c["status"] == "dijawab"}
    everything = any(c["status"] == "dijawab" and not c["line"] for c in T["notes"])  # a note for the whole video may touch any line
    for u in changes:
        u["requested"] = everything or u["line"] in requested or u["before_change"] in requested
    write(v / f"{n}-direction.json", A)
    if stage == "draft":
        shutil.copyfile(d / "draft.mp4", v / f"{n}.mp4")
        shutil.copyfile(d / "plan.json", v / f"{n}-plan.json")
    if stage == "board":
        R = load(id_, "plan.json")
        moments = (0.1, 0.55, 0.95) if T.get("eyes") == "owner" and len(R["lines"]) <= 20 else (0.55,)  # movement does not show in one picture
        frames = [{"line": line_id(b["at"]), "t": round(b["start"] + (b["end"] - b["start"]) * k, 2)} for b in R["lines"] for k in moments]
        F = preview(id_, [x["t"] for x in frames], sheet=False)["frame"]
        (v / f"{n}-board").mkdir(exist_ok=True)
        for i, f in enumerate(F):
            from PIL import Image
            Image.open(f).convert("RGB").resize((360, 640)).save(v / f"{n}-board" / f"{i}.jpg", quality=86)
    with _edit(id_) as T:
        T["versions"].append({"n": n, "stage": stage, "at": time.time(), "changed": changes, **({"frames": frames} if stage == "board" else {}), **({"ask": ask} if ask else {})})
        T["stages"][stage] = {**T["stages"].get(stage, {}), "status": "menunggu", "fingerprint": fingerprint(id_, stage), "version": n}
    return {"submitted": stage, "version": n, "changed_lines": changes, "next_step": "BERHENTI. Pemilik sedang meninjau. Jawab singkat tanpa memanggil alat lagi"}


def _questions(ask: list | None, A: dict) -> list[dict]:
    """What the agent wants the owner to look at, tied to lines that exist."""
    L, result = [k for k, _ in _lines(A)], []
    for q in ask or []:
        if not isinstance(q, dict) or not str(q.get("question") or "").strip():
            raise ValueError('ask berisi [{"line": "0.2", "question": "..."}]. Kosongkan bila tidak ada yang diragukan')
        line = str(q.get("line") or "")
        if line and line not in L:
            raise ValueError(f'baris "{line}" tidak ada. {choices(line, L)}')
        result.append({"line": line, "question": str(q["question"]).strip()[:300]})
    return result[:8]


def answer_note(id: str, no: int, answer: str) -> dict:
    """Jawab satu catatan pemilik setelah diperbaiki: apa yang diubah, atau kenapa tidak bisa."""
    if not str(answer).strip():
        raise ValueError("jawaban kosong. Tulis apa yang diubah, atau kenapa tidak bisa")
    with _edit(id) as T:
        c = next((c for c in open_notes(T) if c["no"] == int(no)), None)
        if not c:
            raise ValueError(f"catatan no {no} tidak ada atau sudah dijawab. Yang terbuka: {[c['no'] for c in open_notes(T)]}")
        c["status"] = "dijawab"
        c["history"].append({"from": "agen", "content": str(answer)[:600], "at": time.time()})
    remaining = [c["no"] for c in open_notes(T)]
    return {"answered": int(no), "remaining": remaining, "next_step": f"Kerjakan catatan no {remaining[0]}" if remaining else "Bila sudah dirender, submit() tahap yang sama lagi"}


# ------------------------------------------------------------- owner
def add_note(id_: str, content: str, line: str = "", t: float | None = None) -> dict:
    content = (content or "").strip()
    if not content:
        raise ValueError("catatan masih kosong")
    A = load(id_)
    if line and line not in {k for k, _ in _lines(A)}:
        raise ValueError(f'baris "{line}" tidak ada')
    with _edit(id_) as T:
        m = waiting_stage(T)
        if not m:
            raise ValueError("belum ada yang diserahkan agen untuk ditinjau")
        c = {"no": max((c["no"] for c in T["notes"]), default=0) + 1, "stage": m, "line": line, "t": t, "content": content[:1000], "status": "terbuka", "round_no": 1, "history": []}
        T["notes"].append(c)
    return c


def delete(id_: str, no: int) -> dict:
    with _edit(id_) as T:
        if not waiting_stage(T):
            raise ValueError("catatan sudah dikirim ke agen dan tidak bisa dihapus")
        remaining = [c for c in T["notes"] if not (c["no"] == no and c["status"] == "terbuka" and not c["history"])]
        if len(remaining) == len(T["notes"]):
            raise ValueError("catatan itu tidak bisa dihapus")
        T["notes"] = remaining
    return {"removed_lines": no}


def reopen(id_: str, no: int, content: str = "") -> dict:
    """According to the owner, the agent's fix is not done yet."""
    with _edit(id_) as T:
        if not waiting_stage(T):
            raise ValueError("agen masih bekerja. Tunggu sampai ia menyerahkan hasil berikutnya")
        c = next((c for c in T["notes"] if c["no"] == no and c["status"] == "dijawab"), None)
        if not c:
            raise ValueError("catatan itu belum dijawab agen")
        c["history"].append({"from": "pemilik", "content": (content or "Belum beres").strip()[:600], "at": time.time()})
        c["status"] = "mentok" if c["round_no"] >= MAX_ROUNDS else "terbuka"
        c["round_no"] += c["status"] == "terbuka"
    return c


def open_draft(id_: str) -> dict:
    """The owner asked to review an existing draft; its story counts as already read."""
    ensure(id_)
    T = read(id_)
    if "draft" not in MODE[T["mode"]]:
        set_mode(id_, "brief")
    with _edit(id_) as T:
        for n in ("story", "board"):
            T["stages"].setdefault(n, {}).update({"status": "setuju", "approved_at": T["stages"].get(n, {}).get("approved_at") or time.time()})
    return submit(id_, "draft")


def decide(id_: str, approve: bool) -> dict:
    with _edit(id_) as T:
        m = waiting_stage(T)
        if not m:
            raise ValueError("tidak ada yang menunggu keputusan")
        T["looks"] = 0
        T.pop("holds", None)
        if approve:
            if fingerprint(id_, m) != T["stages"][m]["fingerprint"]:
                raise ValueError("isi video berubah setelah diserahkan. Minta agen menyerahkan ulang, supaya yang disetujui sama dengan yang ditonton")
            T["stages"][m] |= {"status": "setuju", "approved_at": time.time()}
            for c in T["notes"]:
                c["status"] = "selesai"
        else:
            if not open_notes(T):
                raise ValueError("tulis minimal satu catatan supaya agen tahu apa yang harus diperbaiki")
            T["stages"][m]["status"] = "perbaiki"
            for c in T["notes"]:
                if c["status"] == "dijawab":  # not reopened means settled
                    c["status"] = "selesai"
    return T


def change_music(id_: str, song: str) -> dict:
    """The owner changes the music: audio is remixed and attached to the existing video. No agent, no redrawing."""
    if song not in music_names():
        raise ValueError(f'musik "{song}" tidak ada. {choices(song, music_names())}')
    d, A, T = folder(id_), load(id_), read(id_)
    R = d / "plan.json"
    is_fresh = lambda n: (d / n).is_file() and R.is_file() and (d / n).stat().st_mtime >= R.stat().st_mtime >= (d / "direction.json").stat().st_mtime
    file, was_valid = [n for n in ("draft.mp4", "final.mp4") if is_fresh(n)], [t for t in T["stages"] if t != "story" and R.is_file() and is_valid(id_, T, t)]
    A["music"] = song
    for s in A["scenes"]:
        s.pop("music", None)
        for b in s["lines"]:
            for m in b.get("music") or []:
                m.pop("song", None)  # where it stops and enters stays; the song follows the owner's choice
    write(d / "direction.json", A)
    if R.is_file():
        prepare(id_)
        for n in file:
            replace_audio(id_, n)
    with _edit(id_) as T:
        m = waiting_stage(T)
        for t in {*was_valid, *([m] if m else [])}:
            T["stages"][t]["fingerprint"] = fingerprint(id_, t)
        if m:
            n = T["stages"][m]["version"]
            write(d / "versions" / f"{n}-direction.json", A)
            if m == "draft" and "draft.mp4" in file:
                shutil.copyfile(d / "draft.mp4", d / "versions" / f"{n}.mp4")
                shutil.copyfile(R, d / "versions" / f"{n}-plan.json")
    return {"music": song, "replaced": file}


def change_style(id_: str, style: str) -> bool:
    """The owner picks another look. Returns whether pictures exist that must be drawn again (see redraw)."""
    found = [f.stem for f in (ROOT / "styles").glob("*@*.json")]
    if style not in found:
        raise ValueError(f'gaya "{style}" tidak ada. {choices(style, found)}')
    d, A, T = folder(id_), load(id_), read(id_)
    if A.get("style", "utama@1") == style:
        raise ValueError("video ini sudah memakai gaya itu")
    A["style"] = style
    write(d / "direction.json", A)
    return waiting_stage(T) in ("board", "draft") or any((d / n).is_file() for n in ("draft.mp4", "final.mp4"))


def redraw(id_: str) -> dict:
    """Draw the video again after a change of look, then hand it to the owner at the stage where it was."""
    from .video import render
    prepare(id_)
    m = waiting_stage(read(id_))
    if m == "board":
        with _edit(id_) as T:
            T["stages"]["board"]["status"] = ""
        return submit(id_, "board")
    render(id_, "draft")
    if read(id_)["mode"] == "free":
        return render(id_, "final")
    with _edit(id_) as T:
        T["stages"].get("draft", {}).update({"status": ""})
        open_ = open_notes(T)
        for c in open_:
            c["status"] = "ditahan"  # notes about the story stay open; only the picture changed
    try:
        return open_draft(id_)
    finally:
        with _edit(id_) as T:
            for c in T["notes"]:
                if c["status"] == "ditahan":
                    c["status"] = "terbuka"


def for_agent(id_: str) -> tuple[dict, str]:
    """Review summary for start(id), and the next step when the review decides it."""
    T = read(id_)
    needed, eyes = order(T), T.get("eyes") or "none"
    if not needed and eyes == "none":
        return {}, ""
    d, B = folder(id_), open_notes(T)
    found = (d / "direction.json").is_file()
    content = dict(_lines(load(id_))) if found else {}
    info = {"mode": T["mode"], **({"eyes": eyes} if eyes != "none" else {}), "owner_notes": [{"no": c["no"], "line": c["line"] or "seluruh video", "notes": c["content"], **({"follow_ups": [r["content"] for r in c["history"] if r["from"] == "pemilik"]} if c["round_no"] > 1 else {}), **({"current_line": json.loads(content[c["line"]])} if c["line"] in content else {})} for c in B]}
    m, mtime = waiting_stage(T), lambda n: (d / n).stat().st_mtime if (d / n).is_file() else 0
    if m:
        return info, f"BERHENTI. Pemilik sedang meninjau {STAGES[m].lower()}"
    if B:
        ke = B[0]["stage"]
        info.update(_module_code(load(id_)) if found else {})
        return info, "Ubah hanya baris yang dicatat dengan write_direction(id, {baris baru}, line='...'), " + {"story": "", "board": "lalu voice('create'), ", "draft": "lalu voice('create'), render('draft'), check(), "}[ke] + f"lalu answer_note untuk tiap nomor, lalu submit(stage='{ke}')"
    if not found:
        return info, ""
    if "story" in needed and not was_approved(T, "story"):
        return info, "submit(stage='story'), lalu berhenti"
    if mtime("plan.json") < mtime("direction.json") or not mtime("audio.wav"):
        return info, "voice('create')"
    if "board" in needed and not was_approved(T, "board"):
        return info, "submit(stage='board'), lalu berhenti" if eyes != "owner" else "check(), perbaiki temuan, lalu submit(stage='board', ask=[{\"line\": \"0.0\", \"question\": \"...\"}]) dan berhenti. Pemilik menjadi matamu: tanyakan hal yang tidak bisa kamu pastikan tanpa melihat, misalnya bentuk yang kamu gambar sendiri"
    if eyes == "model" and T.get("looks", 0) < 3 and T.get("looked") != fingerprint(id_, "board"):
        return info, "check() sampai bersih, lalu look(question='...') untuk melihat hasilnya sebelum render"
    if eyes == "model" and T.get("found") and T.get("looks", 0) < 6 and T.get("held") != T.get("looked"):
        info.update(seen_problems=T["found"][:8], **_module_code(load(id_)))
        return info, "Perbaiki seen_problems yang memang tidak disengaja (kirim ulang modulnya, atau ubah arahan lalu voice('create')), check(), lalu look() lagi"
    if mtime("draft.mp4") < mtime("plan.json"):
        return info, "render('draft')"
    return info, "check(), lalu render('final')" if "draft" not in needed else "render('final')" if is_valid(id_, T) else "check(), perbaiki temuan, lalu submit(stage='draft')"
