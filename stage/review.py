"""Stopping points for the owner (SPEC-014). State lives in video/<id>/tinjauan.json.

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

STAGES = {"cerita": "Cerita", "papan": "Papan cerita", "draf": "Draf"}
MODE = {"penuh": ["cerita", "papan", "draf"], "ringkas": ["cerita", "draf"], "bebas": []}
MAX_ROUNDS = 3


@contextmanager
def _edit(id_: str):
    """Read, change, save without colliding with another process."""
    k = folder(id_) / "tinjauan.kunci"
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
        write(folder(id_) / "tinjauan.json", T)
    finally:
        k.unlink(missing_ok=True)


def read(id_: str) -> dict:
    f = folder(id_) / "tinjauan.json"
    return json.loads(f.read_text("utf8")) if f.is_file() else {"mode": "", "tahap": {}, "versi": [], "catatan": []}


def ensure(id_: str, mode: str = "ringkas") -> bool:
    """Install the review points if there are none. True when newly installed."""
    if read(id_)["mode"]:
        return False
    set_mode(id_, mode)
    return True


def set_mode(id_: str, mode: str) -> dict:
    if mode not in MODE:
        raise ValueError(f'mode "{mode}" tidak ada. {choices(mode, MODE)}')
    with _edit(id_) as T:
        T["mode"] = mode
    return T


def fingerprint(id_: str, stage: str) -> str:
    """Changes when the approved thing changes. Story: only its words. The rest: everything that shapes picture and sound."""
    A, h = load(id_), hashlib.sha256()
    if stage == "cerita":
        h.update(json.dumps([A.get("set"), A["tokoh"], [[s.get("set"), [[b.get("tokoh"), b.get("teks")] for b in s["baris"]]] for s in A["adegan"]]], ensure_ascii=False).encode())
        return h.hexdigest()[:20]
    d, name = folder(id_), lambda t: t if isinstance(t, str) else (t.get("kartu") or t.get("id") or "")
    file = [d / "arahan.json", d / "rencana.json", *(ROOT / "characters" / f"{name(t)}.json" for t in A["tokoh"]), *(ROOT / "set" / s / "set.json" for s in sorted({A.get("set") or "", *(x.get("set") or "" for x in A["adegan"])} - {""})),
              ROOT / "styles" / f"{A.get('gaya', 'utama@1')}.json", ROOT / "library/emotions.json", ROOT / "stage/sound.py", ROOT / "stage/music.py", ROOT / "stage/songs.py", ROOT / "assets/music/index.json", *sorted((ROOT / "music").glob("*.*")), *sorted((ROOT / "engine").glob("*.js"))]
    for f in file:
        h.update(f.name.encode() + (f.read_bytes() if f.is_file() else b"-"))
    return h.hexdigest()[:20]


def waiting_stage(T: dict) -> str:
    """The stage currently in the owner's hands, or empty."""
    return next((n for n, v in T["tahap"].items() if v["status"] == "menunggu"), "")


def open_notes(T: dict) -> list[dict]:
    return [c for c in T["catatan"] if c["status"] == "terbuka"]


def was_approved(T: dict, stage: str) -> bool:
    return bool(T["tahap"].get(stage, {}).get("disetujui"))


def is_valid(id_: str, T: dict, stage: str = "draf") -> bool:
    v = T["tahap"].get(stage, {})
    return v.get("status") == "setuju" and v.get("sidik") == fingerprint(id_, stage)


def guard(id_: str, steps: str) -> None:
    """Stop an agent that bypasses the owner. steps: arahan, suara, draf, final."""
    T = read(id_)
    needed = MODE.get(T["mode"], [])
    if not needed:
        return
    m = waiting_stage(T)
    if m:
        raise ValueError(f"{STAGES[m]} sedang ditinjau pemilik. Berhenti di sini dan jangan mengubah apa pun sampai pemilik menjawab")
    if steps in ("suara", "draf") and "cerita" in needed and not was_approved(T, "cerita"):
        raise ValueError(f"cerita belum disetujui pemilik. Panggil submit(id='{id_}', stage='cerita'), lalu berhenti")
    if steps == "draf" and "papan" in needed and not was_approved(T, "papan"):
        raise ValueError(f"papan cerita belum disetujui pemilik. Setelah voice('create'), panggil submit(id='{id_}', stage='papan'), lalu berhenti")
    if steps == "final" and not is_valid(id_, T):
        reason = "sudah berubah sejak disetujui" if was_approved(T, "draf") else "belum disetujui pemilik"
        raise ValueError(f"draf {reason}. Render draf lagi, panggil submit(id='{id_}', stage='draf'), lalu berhenti")


def _lines(A: dict) -> list[tuple[str, str]]:
    return [(f"{i}.{j}", json.dumps(b, ensure_ascii=False, sort_keys=True)) for i, s in enumerate(A["adegan"]) for j, b in enumerate(s["baris"])]


def diff(old: dict, new: dict) -> list[dict]:
    """Lines added, changed, or removed. An insert in the middle does not make every following line count as changed."""
    a, b = _lines(old), _lines(new)
    result = []
    for kind, a0, a1, b0, b1 in difflib.SequenceMatcher(None, [x[1] for x in a], [x[1] for x in b], autojunk=False).get_opcodes():
        if kind == "equal":
            continue
        for k in range(max(a1 - a0, b1 - b0)):
            ka, kb = a0 + k < a1, b0 + k < b1
            result.append({"jenis": "diubah" if ka and kb else "ditambah" if kb else "dihapus", "baris": b[b0 + k][0] if kb else "", "dulu": a[a0 + k][0] if ka else ""})
    return result


def submit(id: str, stage: str) -> dict:
    """Serahkan hasil kepada pemilik lalu berhenti bekerja. stage: cerita, papan, draf."""
    id_ = id
    ensure(id_)
    T = read(id_)
    needed = MODE[T["mode"]]
    if stage not in STAGES:
        raise ValueError(f'stage "{stage}" tidak ada. {choices(stage, STAGES)}')
    if stage not in needed:
        raise ValueError(f"mode {T['mode']} tidak meninjau {stage}. " + (f"Tahapnya: {', '.join(needed)}" if needed else "Lanjutkan sampai render('final')"))
    guard(id_, {"cerita": "arahan", "papan": "suara", "draf": "draf"}[stage])
    pending = [c for c in open_notes(T)]
    if pending:
        raise ValueError("catatan pemilik belum dijawab: " + "; ".join(f"no {c['no']} ({c['isi'][:60]})" for c in pending[:6]) + ". Perbaiki, lalu answer_note(id, no, answer) untuk tiap nomor")
    d, A = folder(id_), load(id_)
    if stage != "cerita":
        R, seg = d / "rencana.json", (d / "arahan.json").stat().st_mtime
        if not R.is_file() or R.stat().st_mtime < seg or not (d / "audio.wav").is_file():
            raise ValueError("suara belum dibuat untuk arahan terbaru. Panggil voice('create') dulu")
        if stage == "draf" and (not (d / "draf.mp4").is_file() or (d / "draf.mp4").stat().st_mtime < R.stat().st_mtime):
            raise ValueError("draf belum dirender untuk arahan terbaru. Panggil render(mode='draf') dulu")
    v = d / "versi"
    v.mkdir(exist_ok=True)
    n = len(T["versi"]) + 1
    prev = T["versi"][-1]["n"] if T["versi"] else 0
    changes = diff(json.loads((v / f"{prev}-arahan.json").read_text("utf8")), A) if prev else []
    requested = {c["baris"] for c in T["catatan"] if c["status"] == "dijawab"}
    everything = any(c["status"] == "dijawab" and not c["baris"] for c in T["catatan"])  # a note for the whole video may touch any line
    for u in changes:
        u["diminta"] = everything or u["baris"] in requested or u["dulu"] in requested
    write(v / f"{n}-arahan.json", A)
    if stage == "draf":
        shutil.copyfile(d / "draf.mp4", v / f"{n}.mp4")
        shutil.copyfile(d / "rencana.json", v / f"{n}-rencana.json")
    if stage == "papan":
        R = load(id_, "rencana.json")
        F = preview(id_, [b["mulai"] + (b["selesai"] - b["mulai"]) * 0.55 for b in R["baris"]], sheet=False)["frame"]
        (v / f"{n}-papan").mkdir(exist_ok=True)
        for i, f in enumerate(F):
            from PIL import Image
            Image.open(f).convert("RGB").resize((360, 640)).save(v / f"{n}-papan" / f"{i}.jpg", quality=86)
    with _edit(id_) as T:
        T["versi"].append({"n": n, "tahap": stage, "pada": time.time(), "berubah": changes})
        T["tahap"][stage] = {**T["tahap"].get(stage, {}), "status": "menunggu", "sidik": fingerprint(id_, stage), "versi": n}
    return {"diserahkan": stage, "versi": n, "baris_berubah": changes, "langkah_berikutnya": "BERHENTI. Pemilik sedang meninjau. Jawab singkat tanpa memanggil alat lagi"}


def answer_note(id: str, no: int, answer: str) -> dict:
    """Jawab satu catatan pemilik setelah diperbaiki: apa yang diubah, atau kenapa tidak bisa."""
    if not str(answer).strip():
        raise ValueError("jawaban kosong. Tulis apa yang diubah, atau kenapa tidak bisa")
    with _edit(id) as T:
        c = next((c for c in open_notes(T) if c["no"] == int(no)), None)
        if not c:
            raise ValueError(f"catatan no {no} tidak ada atau sudah dijawab. Yang terbuka: {[c['no'] for c in open_notes(T)]}")
        c["status"] = "dijawab"
        c["riwayat"].append({"dari": "agen", "isi": str(answer)[:600], "pada": time.time()})
    remaining = [c["no"] for c in open_notes(T)]
    return {"dijawab": int(no), "sisa": remaining, "langkah_berikutnya": f"Kerjakan catatan no {remaining[0]}" if remaining else "Bila sudah dirender, submit() tahap yang sama lagi"}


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
        c = {"no": max((c["no"] for c in T["catatan"]), default=0) + 1, "tahap": m, "baris": line, "t": t, "isi": content[:1000], "status": "terbuka", "putaran": 1, "riwayat": []}
        T["catatan"].append(c)
    return c


def delete(id_: str, no: int) -> dict:
    with _edit(id_) as T:
        if not waiting_stage(T):
            raise ValueError("catatan sudah dikirim ke agen dan tidak bisa dihapus")
        remaining = [c for c in T["catatan"] if not (c["no"] == no and c["status"] == "terbuka" and not c["riwayat"])]
        if len(remaining) == len(T["catatan"]):
            raise ValueError("catatan itu tidak bisa dihapus")
        T["catatan"] = remaining
    return {"dihapus": no}


def reopen(id_: str, no: int, content: str = "") -> dict:
    """According to the owner, the agent's fix is not done yet."""
    with _edit(id_) as T:
        if not waiting_stage(T):
            raise ValueError("agen masih bekerja. Tunggu sampai ia menyerahkan hasil berikutnya")
        c = next((c for c in T["catatan"] if c["no"] == no and c["status"] == "dijawab"), None)
        if not c:
            raise ValueError("catatan itu belum dijawab agen")
        c["riwayat"].append({"dari": "pemilik", "isi": (content or "Belum beres").strip()[:600], "pada": time.time()})
        c["status"] = "mentok" if c["putaran"] >= MAX_ROUNDS else "terbuka"
        c["putaran"] += c["status"] == "terbuka"
    return c


def open_draft(id_: str) -> dict:
    """The owner asked to review an existing draft; its story counts as already read."""
    ensure(id_)
    T = read(id_)
    if "draf" not in MODE[T["mode"]]:
        set_mode(id_, "ringkas")
    with _edit(id_) as T:
        for n in ("cerita", "papan"):
            T["tahap"].setdefault(n, {}).update({"status": "setuju", "disetujui": T["tahap"].get(n, {}).get("disetujui") or time.time()})
    return submit(id_, "draf")


def decide(id_: str, approve: bool) -> dict:
    with _edit(id_) as T:
        m = waiting_stage(T)
        if not m:
            raise ValueError("tidak ada yang menunggu keputusan")
        if approve:
            if fingerprint(id_, m) != T["tahap"][m]["sidik"]:
                raise ValueError("isi video berubah setelah diserahkan. Minta agen menyerahkan ulang, supaya yang disetujui sama dengan yang ditonton")
            T["tahap"][m] |= {"status": "setuju", "disetujui": time.time()}
            for c in T["catatan"]:
                c["status"] = "selesai"
        else:
            if not open_notes(T):
                raise ValueError("tulis minimal satu catatan supaya agen tahu apa yang harus diperbaiki")
            T["tahap"][m]["status"] = "perbaiki"
            for c in T["catatan"]:
                if c["status"] == "dijawab":  # not reopened means settled
                    c["status"] = "selesai"
    return T


def change_music(id_: str, song: str) -> dict:
    """The owner changes the music: audio is remixed and attached to the existing video. No agent, no redrawing."""
    if song not in music_names():
        raise ValueError(f'musik "{song}" tidak ada. {choices(song, music_names())}')
    d, A, T = folder(id_), load(id_), read(id_)
    R = d / "rencana.json"
    is_fresh = lambda n: (d / n).is_file() and R.is_file() and (d / n).stat().st_mtime >= R.stat().st_mtime >= (d / "arahan.json").stat().st_mtime
    file, was_valid = [n for n in ("draf.mp4", "final.mp4") if is_fresh(n)], [t for t in T["tahap"] if t != "cerita" and R.is_file() and is_valid(id_, T, t)]
    A["musik"] = song
    for s in A["adegan"]:
        s.pop("musik", None)
        for b in s["baris"]:
            for m in b.get("musik") or []:
                m.pop("lagu", None)  # where it stops and enters stays; the song follows the owner's choice
    write(d / "arahan.json", A)
    if R.is_file():
        prepare(id_)
        for n in file:
            replace_audio(id_, n)
    with _edit(id_) as T:
        m = waiting_stage(T)
        for t in {*was_valid, *([m] if m else [])}:
            T["tahap"][t]["sidik"] = fingerprint(id_, t)
        if m:
            n = T["tahap"][m]["versi"]
            write(d / "versi" / f"{n}-arahan.json", A)
            if m == "draf" and "draf.mp4" in file:
                shutil.copyfile(d / "draf.mp4", d / "versi" / f"{n}.mp4")
                shutil.copyfile(R, d / "versi" / f"{n}-rencana.json")
    return {"musik": song, "ditempel": file}


def for_agent(id_: str) -> tuple[dict, str]:
    """Review summary for start(id), and the next step when the review decides it."""
    T = read(id_)
    if not MODE.get(T["mode"]):
        return {}, ""
    d, B = folder(id_), open_notes(T)
    found = (d / "arahan.json").is_file()
    content = dict(_lines(load(id_))) if found else {}
    info = {"mode": T["mode"], "catatan_pemilik": [{"no": c["no"], "baris": c["baris"] or "seluruh video", "catatan": c["isi"], **({"lanjutan": [r["isi"] for r in c["riwayat"] if r["dari"] == "pemilik"]} if c["putaran"] > 1 else {}), **({"isi_baris_sekarang": json.loads(content[c["baris"]])} if c["baris"] in content else {})} for c in B]}
    m, mtime = waiting_stage(T), lambda n: (d / n).stat().st_mtime if (d / n).is_file() else 0
    if m:
        return info, f"BERHENTI. Pemilik sedang meninjau {STAGES[m].lower()}"
    if B:
        ke = B[0]["tahap"]
        return info, "Ubah hanya baris yang dicatat dengan write_direction(id, {baris baru}, line='...'), " + {"cerita": "", "papan": "lalu voice('create'), ", "draf": "lalu voice('create'), render('draf'), check(), "}[ke] + f"lalu answer_note untuk tiap nomor, lalu submit(stage='{ke}')"
    if not found:
        return info, ""
    if not was_approved(T, "cerita"):
        return info, "submit(stage='cerita'), lalu berhenti"
    if mtime("rencana.json") < mtime("arahan.json") or not mtime("audio.wav"):
        return info, "voice('create')"
    if "papan" in MODE[T["mode"]] and not was_approved(T, "papan"):
        return info, "submit(stage='papan'), lalu berhenti"
    if mtime("draf.mp4") < mtime("rencana.json"):
        return info, "render('draf')"
    return info, "render('final')" if is_valid(id_, T) else "check(), perbaiki temuan, lalu submit(stage='draf')"
