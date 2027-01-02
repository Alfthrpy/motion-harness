"""Flow of one video: direction -> voice -> plan -> sound -> preview -> render. All state is in the folder video/<id>/."""
import json
import os
import re
import subprocess
import sys
import threading

import numpy as np
from pathlib import Path

from .direction import NARRATOR, DirectionError, fill_from_script, character_name, check, summarise, compile_plan
from .environment import ROOT, require
from .suggest import choices

VIDEO = ROOT / "video"


AAC = ("-c:a", "aac", "-b:a", "256k", "-aac_tns", "0")  # with TNS the ffmpeg encoder now and then writes a loud click that is not in the source

def folder(id_: str) -> Path:
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,60}", id_ or ""):
        raise ValueError(f'id "{id_}" tidak sah. Pakai huruf kecil, angka, - atau _')
    return VIDEO / id_


def load(id_: str, name: str = "direction.json") -> dict:
    f = folder(id_) / name
    if not f.is_file():
        if (f.parent / "arahan.json").is_file():
            raise ValueError(f"video \"{id_}\" masih memakai format lama. Jalankan sekali: python tools/migrate_json.py")
        raise ValueError(f"{f.relative_to(ROOT)} belum ada. " + ("Tulis arahannya dulu" if name == "direction.json" else f"Jalankan dulu: stage voice create {id_}"))
    return json.loads(f.read_text("utf8"))


def write(f: Path, d) -> None:
    f.parent.mkdir(parents=True, exist_ok=True)
    t = f.with_suffix(".tmp")
    t.write_text(json.dumps(d, ensure_ascii=False, indent=1), "utf8")
    os.replace(t, f)


def save_direction(id_: str, A: dict, guard=None) -> dict:
    """Save only when it passes the checker. Errors are raised together, 10 at most."""
    A = {**A, "id": id_, "characters": A.get("characters") or []} if isinstance(A, dict) else A
    script = folder(id_) / "script.txt"
    if script.is_file():
        A["script"] = script.read_text("utf8")
    A = json.loads(json.dumps(A))  # a copy is filled in; what the agent wrote does not change
    g = fill_from_script(A) or check(A)
    if g:
        raise DirectionError(g)
    A.pop("script", None)
    if guard:
        guard(A)
    write(folder(id_) / "direction.json", A)
    return A


def character_voices(A: dict) -> tuple[str, int, dict[str, dict]]:
    s = A.get("voice", "dalang")
    s = {"provider": s} if isinstance(s, str) else s
    name = s.get("provider", "dalang")
    result, errors = {}, []
    for t in A.get("characters") or []:
        n, k = character_name(t)
        card = json.loads((ROOT / "characters" / f"{k}.json").read_text("utf8"))
        v = (s.get("character") or {}).get(n) or (card.get("voice") or {}).get(name)
        if not v:
            errors.append(f'{n}: belum punya suara {name}. Pilih dengan: stage voice choose {k} {name} <suara>')
        result[n] = {"voice": v, "tempo": (card.get("voice") or {}).get("tempo", "normal"), "spelling": A.get("spelling") or {}}
    if any(b.get("character") == NARRATOR for s in A["scenes"] for b in s["lines"]):
        from .voice import provider
        N = A.get("narrator") or {}
        v, known = N.get("voice"), provider(name).voices()
        v = v.get(name) if isinstance(v, dict) else v
        if v and known and v not in known and name == "dalang":
            errors.append(f"narrator.voice: {choices(str(v), list(known))}")
        v = v or ("M3" if "M3" in known else next(iter(known), None))
        if not v:
            errors.append(f'narrator: isi "voice" dengan suara {name}')
        result[NARRATOR] = {"voice": v, "tempo": N.get("tempo", "normal"), "spelling": A.get("spelling") or {}}
    if errors:
        raise ValueError("\n".join(errors))
    return name, int(s.get("character_limit", 2000)), result


def voice_lines(A: dict) -> tuple[str, int, list]:
    name, limit, v = character_voices(A)
    result, emotion = [], {}
    for i, s in enumerate(A["scenes"]):
        emotion.update(s.get("emotion") or {})
        for j, b in enumerate(s["lines"]):
            if not b.get("text"):
                continue
            n = b["character"]
            emotion[n] = b.get("emotion") or emotion.get(n, "neutral")
            result.append(((i, j), {"text": b["text"], "voice": v[n]["voice"], "emotion": emotion[n], "tempo": b.get("tempo") or v[n]["tempo"], "spelling": b.get("spelling") or {}, "stress": [re.sub(r"#\d+$", "", k) for k in b.get("stress") or []]}))
    return name, limit, result


def node(*arg, on_line=None) -> dict:
    errors = []
    with subprocess.Popen([require("node"), str(ROOT / "tools/render.mjs"), *map(str, arg)], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf8", cwd=ROOT) as p:
        reader = threading.Thread(target=lambda: [(errors.append(x.rstrip()), on_line and on_line(x.rstrip())) for x in p.stderr])
        reader.start()
        output = p.stdout.read()
        reader.join()
    if p.returncode:
        raise RuntimeError(([x for x in errors if x] or ["render gagal"])[-1].removeprefix("GALAT: "))
    return json.loads(output.strip().splitlines()[-1])


def at_pace(A: dict, result: dict) -> dict:
    """voice.pace {"pak_darmo": 1.15}: speaks faster or slower without changing pitch. Done here, so it costs no quota and the cached recording stays as it was."""
    v = A.get("voice")
    pace = {n: min(1.35, max(0.8, float(k))) for n, k in ((v.get("pace") if isinstance(v, dict) else None) or {}).items()}
    def change(key, x):
        k = pace.get(A["scenes"][key[0]]["lines"][key[1]]["character"], 1.0)
        if k == 1.0:
            return x
        audio, sr, words, *rest = x
        p = subprocess.run([require("ffmpeg"), "-v", "error", "-f", "f32le", "-ar", str(sr), "-ac", "1", "-i", "-", "-af", f"atempo={k}", "-f", "f32le", "-"], input=np.asarray(audio, "<f4").tobytes(), capture_output=True, check=True)
        return (np.frombuffer(p.stdout, "<f4").copy(), sr, [{**w, "start": round(w["start"] / k, 3), "end": round(w["end"] / k, 3)} for w in words], *rest)
    return {key: change(key, x) for key, x in result.items()}


def prepare(id_: str) -> dict:
    """Voice, plan, sounds from movement, and the mix. Safe to repeat; unchanged parts come from the cache."""
    from .sound import mix
    from .voice import create
    A = load(id_)
    g = check(A)
    if g:
        raise DirectionError(g)
    d = folder(id_)
    name, limit, lines = voice_lines(A)
    result = dict(zip([k for k, _ in lines], create(name, [b for _, b in lines], limit))) if lines else {}
    result = at_pace(A, result)
    R = compile_plan(A, result)
    write(d / "plan.json", R)
    report = node(d, "--report")
    L = json.loads((d / "report.json").read_text("utf8"))
    audio = mix(R, result, L["sounds"], d / "audio.wav")
    R["warnings"] += report["warnings"]
    if (audio["music_under_dialogue_db"] or -99) > -12:
        R["warnings"].append(f"musik hanya {-audio['music_under_dialogue_db']} dB di bawah dialog; kata bisa tertutup")
    write(d / "plan.json", R)
    return {**summarise(R), "warnings": R["warnings"][:8], "audio": audio, "provider": name}


def replace_audio(id_: str, file: str) -> None:
    """Replace the audio in the MP4 without redrawing."""
    d = folder(id_)
    t = d / f"{file}.new.mp4"
    p = subprocess.run([require("ffmpeg"), "-v", "error", "-y", "-i", str(d / file), "-i", str(d / "audio.wav"), "-map", "0:v", "-map", "1:a", "-c:v", "copy", *AAC, "-shortest", "-movflags", "+faststart", str(t)], capture_output=True, text=True)
    if p.returncode:
        t.unlink(missing_ok=True)
        raise RuntimeError(f"ffmpeg: {p.stderr[:300]}")
    t.replace(d / file)


def _plan(id_: str) -> dict:
    """A plan that still matches its direction; a stale one shows old pictures without any sign."""
    d = folder(id_)
    R = load(id_, "plan.json")
    if (d / "direction.json").is_file() and (d / "direction.json").stat().st_mtime > (d / "plan.json").stat().st_mtime:
        raise ValueError(f"arahan {id_} berubah setelah suara dibuat. Panggil voice('create') dulu")
    return R


def preview(id_: str, times: list[float] | None = None, line: str | None = None, sheet: bool = True) -> dict:
    """Render a few frames and combine them into one small sheet labelled with times."""
    from PIL import Image, ImageDraw

    from .factory.textures import font
    R = _plan(id_)
    if line:
        b = next((x for x in R["lines"] if x["at"] == line or x["at"].replace("scenes[", "").replace("].lines[", ".").rstrip("]") == line), None)
        if not b:
            raise ValueError(f'baris "{line}" tidak ada. Contoh: 0.2 untuk adegan 0 baris 2')
        n = 6
        times = [b["start"] + (b["end"] - b["start"] + 0.25) * i / (n - 1) for i in range(n)]
    if not times:
        times = [(b["start"] + b["end"]) / 2 for b in R["lines"]]
        if len(times) > 12:
            times = [times[round(i * (len(times) - 1) / 11)] for i in range(12)]
    times = [round(min(max(0, t), R["total_duration"] - 0.04), 2) for t in times]
    h = node(folder(id_), "--stills", ",".join(map(str, times)))
    if not sheet:
        return h
    w = 270
    G = [Image.open(f).convert("RGB") for f in h["frame"]]
    G = [g.resize((w, round(g.height * w / g.width))) for g in G]
    k = min(6, len(G))
    L = Image.new("RGB", (k * (w + 6), -(-len(G) // k) * (G[0].height + 6)), "#1d1a22")
    t_ = ImageDraw.Draw(L)
    for i, (g, t) in enumerate(zip(G, times)):
        x, y = i % k * (w + 6), i // k * (g.height + 6)
        L.paste(g, (x, y))
        t_.rectangle([x, y, x + 66, y + 26], fill="#1d1a22")
        t_.text((x + 6, y + 1), f"{t:.2f}", font=font(18), fill="#ffd05c")
    f = folder(id_) / "sheet.jpg"
    L.save(f, quality=88)
    return {"sheet": str(f), "at_times": times, "warnings": h["warnings"]}


def render(id_: str, mode: str = "draft", start_at: float | None = None, until: float | None = None) -> dict:
    _plan(id_)
    a = [folder(id_), "--mode", mode]
    for k, v in (("--from", start_at), ("--to", until)):
        if v is not None:
            a += [k, v]
    return node(*a, on_line=lambda x: print(x, file=sys.stderr, flush=True))  # progress, read from the log
