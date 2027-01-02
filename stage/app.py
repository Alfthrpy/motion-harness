"""Local app (SPEC-016): a small server on 127.0.0.1 for creating and reviewing videos. Its page is in app/."""
import base64
import hashlib
import json
import mimetypes
import os
import re
import subprocess
import sys
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qsl, unquote, urlsplit

from . import agent, tools, environment, eyes, llm, look, music, review, series, series_work, studio, video, world, world_work
from .labels import show
from .songs import SONGS, MOODS
from .environment import ROOT
from .suggest import choices
from .voice import PROVIDERS

PAGES_DIR = ROOT / "app"
PREVIEWS = ROOT / "out/previews"
FONTS = {"body": "atkinson-hyperlegible-next-latin-wght-normal.woff2", "600": "baloo-2-latin-600-normal.woff2", "800": "baloo-2-latin-800-normal.woff2"}
ALLOWED = re.compile(r"(draft|final)\.mp4|audio\.wav|poster\.jpg|versions/\d+\.mp4|versions/\d+-board/\d+\.jpg")
KEYS = ("LLM_API_KEY", "LLM_BASE_URL", "LLM_MODEL", "LLM_VISION_MODEL", "STAGE_EYES", "ELEVENLABS_API_KEY")
# What the live style preview may load. Code made by agents (modules, set code) is not in this list, so it never runs in the owner's page.
ENGINE = re.compile(r"/(engine/[a-z_]+\.js|(styles|characters)/[a-z0-9_]+@\d+\.json|library/emotions\.json|set/[a-z0-9_]+@\d+/(set\.json|set\.glb|light-[a-z]+\.webp)|assets/fonts/baloo-2-latin-[68]00-normal\.woff2|node_modules/three/(build/[a-z.]+\.js|examples/jsm/[A-Za-z0-9/_-]+\.js))")
SECRETS = ("LLM_API_KEY", "ELEVENLABS_API_KEY")
STUDIOS = {"assets": studio, "series": series, "styles": look, "worlds": world}
_requirements: list = []
_lock_file = threading.Lock()


# ------------------------------------------------------------- background jobs
def _job(id_: str) -> dict:
    f = video.folder(id_) / "kerja.json"
    K = json.loads(f.read_text("utf8")) if f.is_file() else {}
    return K if K.get("what") and tools._alive(K["pid"]) else {}  # files from before the English keys have no "what"


def _world_of(id_: str) -> dict:
    """A video keeps the world it was started in. Videos from before worlds use the shared examples."""
    f = video.folder(id_) / "notes.json"
    return world.scoped(json.loads(f.read_text("utf8")).get("world") if f.is_file() else "")


def _launch(id_: str, task: str, *command: str) -> None:
    with _lock_file:
        if _job(id_):
            raise ValueError("video ini masih dikerjakan")
        d = video.folder(id_)
        with (d / "kerja.log").open("w", encoding="utf8") as f:
            p = subprocess.Popen([sys.executable, "-m", "stage", *command], stdout=f, stderr=subprocess.STDOUT, cwd=ROOT, start_new_session=os.name != "nt", env={**os.environ, "PYTHONIOENCODING": "utf8", **_world_of(id_)})
        tools._CHILDREN[p.pid] = p
        video.write(d / "kerja.json", {"pid": p.pid, "what": task, "start": time.time()})


def _stop(id_: str) -> None:
    K = _job(id_)
    p = tools._CHILDREN.get(K.get("pid"))
    if not K:
        return
    if not p and not (os.name != "nt" and "stage" in _command_line(K["pid"]) and id_ in _command_line(K["pid"])):
        raise ValueError("pekerjaan ini dimulai sebelum aplikasi dibuka ulang. Tunggu sampai selesai")
    if os.name == "nt":
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(K["pid"])], capture_output=True)
    else:
        import signal
        os.killpg(K["pid"], signal.SIGTERM)  # its own group: the agent, node, and its render browser
    if p:
        p.wait(20)
    for mode in ("draft", "final"):  # the agent's render runs in a separate group
        r = tools.ROOT / "out/jobs" / f"render-{id_}-{mode}.json"
        if r.is_file():
            q = json.loads(r.read_text("utf8"))
            if os.name != "nt" and tools._alive(q["pid"]) and id_ in _command_line(q["pid"]):
                os.killpg(q["pid"], signal.SIGTERM)
            r.unlink(missing_ok=True)


def _command_line(pid: int) -> str:
    return subprocess.run(["ps", "-o", "args=", "-p", str(pid)], capture_output=True, text=True).stdout


def _agent_log(id_: str) -> list[dict]:
    f = video.folder(id_) / "agent.jsonl"
    L = []
    for x in f.read_text("utf8").splitlines() if f.is_file() else []:
        try:
            L.append(json.loads(x))
        except ValueError:
            pass
    return L


def _progress(f: Path) -> float | None:
    m = re.findall(r"(\d+)/(\d+) frame", f.read_text("utf8", "replace")) if f.is_file() else []
    return int(m[-1][0]) / int(m[-1][1]) if m else None


# ------------------------------------------------------------- video state
def summary(id_: str) -> dict:
    d, T = video.folder(id_), review.read(id_)
    K, m = _job(id_), review.waiting_stage(T)
    A = json.loads((d / "direction.json").read_text("utf8")) if (d / "direction.json").is_file() else {}
    C = json.loads((d / "notes.json").read_text("utf8")) if (d / "notes.json").is_file() else {}
    found = {n: (d / n).is_file() for n in ("draft.mp4", "final.mp4")}
    final_is_fresh = found["final.mp4"] and (d / "final.mp4").stat().st_mtime >= max((d / n).stat().st_mtime for n in ("plan.json", "direction.json") if (d / n).is_file())
    if K:
        status, label = "bekerja", "Membuat video final" if K["what"] == "final" else "Menggambar ulang dengan gaya baru" if K["what"] == "style" else "Agen sedang bekerja"
    elif m:
        status, label = "menunggu", f"{review.STAGES[m]} menunggu kamu"
    elif final_is_fresh and (review.is_valid(id_, T) or T["mode"] == "free"):
        status, label = "jadi", "Siap tayang" if T["mode"] != "free" else "Jadi, belum ditinjau"
    elif found["draft.mp4"] and review.is_valid(id_, T):
        status, label = "berhenti", "Draf disetujui, final belum dibuat"
    elif review.open_notes(T):
        status, label = "berhenti", "Catatanmu belum dikerjakan"
    elif found["draft.mp4"]:
        status, label = "berhenti", "Ada draf, belum diserahkan"
    else:
        status, label = "berhenti", "Belum selesai"
    return {"id": id_, "title": C.get("title") or A.get("title") or id_.replace("-", " ").capitalize(), "status": status, "words": label, "mode": T["mode"], "poster": found["draft.mp4"] or found["final.mp4"], "modified": max((f.stat().st_mtime for f in d.iterdir() if f.is_file()), default=0)}


def list_videos() -> list[dict]:
    L = [summary(d.name) for d in video.VIDEO.iterdir() if d.is_dir() and re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,60}", d.name) and not d.name.startswith(("uji-", "tes-"))] if video.VIDEO.is_dir() else []
    return sorted(L, key=lambda v: (("menunggu", "bekerja", "berhenti", "jadi").index(v["status"]), -v["modified"]))


def _describe_action(a: dict, b: dict, card: dict) -> str:
    """One action in plain words: "Raka jalan ke depan etalase"."""
    def tidy(x) -> str:
        x = str((x.get("name") or "gerak sendiri") if isinstance(x, dict) else x or "")  # an invented move or prop is an object with a name
        return card.get(x) or show(x.split("@")[0])
    who, action = tidy(a.get("who") or b.get("character")), a.get("do", "")
    if action == "emotion":
        return f"{who} jadi {tidy(a.get('become'))}"
    props, ke = a.get("prop"), a.get("to")
    return " ".join(x for x in (who, tidy(action), tidy(props) if props else "", f"ke {tidy(ke)}" if isinstance(ke, str) else "") if x)


def _script(id_: str) -> list[dict]:
    """All lines, with their timing when the voice exists."""
    d = video.folder(id_)
    if not (d / "direction.json").is_file():
        return []
    A = video.load(id_)
    R = video.load(id_, "plan.json") if (d / "plan.json").is_file() and (d / "plan.json").stat().st_mtime >= (d / "direction.json").stat().st_mtime else None
    w = {x["at"]: x for x in R["lines"]} if R and "lines" in R else {}
    card = {"narrator": "Narator"}
    for t in A.get("characters") or []:
        n, k = video.character_name(t)
        f = ROOT / "characters" / f"{k}.json"
        card[n] = json.loads(f.read_text("utf8")).get("name", n) if f.is_file() else n
    result = []
    for i, s in enumerate(A["scenes"]):
        for j, b in enumerate(s["lines"]):
            x = w.get(f"scenes[{i}].lines[{j}]")
            action = [_describe_action(a, b, card) for a in b.get("actions") or []]
            result.append({"line": f"{i}.{j}", "scene": i, "place": s.get("set") or A.get("set"), "intent": s.get("intent", ""), "character": b.get("character"), "name": card.get(b.get("character"), ""), "text": b.get("text") or "", "emotion": show(b.get("emotion") or ""), "actions": action, "start": x and x["start"], "end": x and x["end"]})
    return result


def _music(id_: str) -> str:
    """Name of the music in use, in plain words."""
    if not (video.folder(id_) / "direction.json").is_file():
        return ""
    A = video.load(id_)
    L = dict.fromkeys(x for x in (A.get("music", "none"), *(s.get("music") for s in A["scenes"])) if x)
    return ", ".join("tanpa musik" if x == "none" else show(x.split("/", 1)[-1]) for x in L if x != "none" or len(L) == 1)


def _style(id_: str) -> dict:
    f = video.folder(id_) / "direction.json"
    k = json.loads(f.read_text("utf8")).get("style", "utama@1") if f.is_file() else ""
    return {"id": k, "name": look.title(k)} if k else {"id": "", "name": ""}


def details(id_: str) -> dict:
    if not video.folder(id_).is_dir():
        raise LookupError(f'video "{id_}" tidak ada')
    d, T, L, K = video.folder(id_), review.read(id_), _agent_log(id_), _job(id_)
    C = json.loads((d / "notes.json").read_text("utf8")) if (d / "notes.json").is_file() else {}
    latest_run = max((i for i, x in enumerate(L) if x["kind"] == "start"), default=0)  # only the latest job is shown
    progress = None
    if K:
        progress = _progress(d / "kerja.log") if K["what"] in ("final", "style") else _progress(ROOT / "out/jobs" / f"render-{id_}-draft.log") if L and L[-1].get("tool") == "render" else None
    started = L[-1]["at"] if L and K.get("what") == "agent" else K.get("start", 0)
    remaining = round((time.time() - started) * (1 - progress) / progress) if progress else None
    error = ""
    if not K and (d / "kerja.json").is_file():
        last = L[-1] if L else {}
        task = json.loads((d / "kerja.json").read_text("utf8")).get("what", "")
        if task == "agent":
            error = "" if last.get("result") == "submitted" else last.get("result") or "Agen berhenti sebelum selesai"
        elif "GALAT:" in (content := (d / "kerja.log").read_text("utf8", "replace")):
            error = content.split("GALAT:")[-1].strip()[:400]
    m = review.waiting_stage(T)
    return {**summary(id_), "request": C.get("request", ""), "owns_script": (d / "script.txt").is_file(), "stage": m, "order": [{"id": n, "name": review.STAGES[n], "status": T["stages"].get(n, {}).get("status", "")} for n in review.order(T)], "eyes": T.get("eyes") or "none",
            "notes": T["notes"], "versions": T["versions"], "script": _script(id_), "music": _music(id_), "style": _style(id_), "has": {n: int((d / n).stat().st_mtime) if (d / n).is_file() else 0 for n in ("draft.mp4", "final.mp4", "audio.wav")},
            "working": K.get("what", ""), "progress": progress, "remaining": remaining, "error": error, "steps": [{k: x.get(k) for k in ("at", "kind", "activity", "content", "result")} for x in L[latest_run:] if x["kind"] in ("start", "tool", "error", "end")][-40:], "activity": next((x["activity"] for x in reversed(L) if x.get("activity")), ""), "cost": round(agent.spending(id_)), "limit": C.get("rupiah_limit", 3000), "llm": llm.is_ready(), "series": series.of_video(id_)}


# ------------------------------------------------------------- owner commands
def create_video(j: dict, limit: int = 3000, on_created=None) -> dict:
    title, content = str(j.get("title") or "").strip(), str(j.get("content") or "").strip()
    if not content:
        raise ValueError("isi idenya dulu, satu kalimat cukup" if j.get("kind") != "script" else "tempel naskahnya dulu")
    if len(content) > 8000:
        raise ValueError("terlalu panjang. Batasnya 8.000 huruf")
    title = title or " ".join(content.split()[:5]).strip(".,!?")
    base = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:48] or "video"
    if base.startswith(("uji-", "tes-")):
        base = "video-" + base
    id_, n = base, 2
    while video.folder(id_).exists():
        id_, n = f"{base}-{n}", n + 1
    style = j.get("style") or look.default()
    found = list(look.styles())
    if style not in found:
        raise ValueError(f'gaya "{style}" tidak ada. {choices(style, found)}')
    voice = j.get("voice") if j.get("voice") in PROVIDERS else "dalang"
    mode = j.get("mode") or "brief"
    if mode not in review.MODE:
        raise ValueError(f'mode "{mode}" tidak ada. {choices(mode, review.MODE)}')
    sight = j.get("eyes") or eyes.default()
    if sight not in eyes.EYES:
        raise ValueError(f'mata "{sight}" tidak ada. {choices(sight, eyes.EYES)}')
    script = j.get("kind") == "script"
    song = j.get("music") or ""
    if song and song not in music.music_names():
        raise ValueError(f'musik "{song}" tidak ada. {choices(song, ["none", *MOODS])}')
    length_hint = "" if script else f" Panjang sekitar {max(10, min(120, int(j.get("duration") or 30)))} detik."
    own = j["world"] if "world" in j else world.active()  # a series passes its own
    told = world.briefing(own)
    request_text = (f"Pakai naskah pemilik kata demi kata." if script else content) + f'{length_hint} Judul: "{title}". Di arahan isi "style": "{style}"' + (f' dan "voice": "{voice}"' if voice != "dalang" else "") + (f' dan "music": "{song}"' if song else "") + "." + (f"\n\n{told}" if told and not script else "") + ("" if script else f"\n{world_work.spice(id_)}")
    tools.start(id_, request_text, content if script else "")
    f = video.folder(id_) / "notes.json"
    video.write(f, {**json.loads(f.read_text("utf8")), "title": title, "rupiah_limit": limit, "world": own or ""})
    review.ensure(id_, mode)
    review.set_eyes(id_, sight)
    if on_created:
        on_created(id_)
    if llm.is_ready():
        _launch(id_, "agent", "agent", id_)
    return {"id": id_, "agent": llm.is_ready()}


def decide(id_: str, j: dict) -> dict:
    if _job(id_):
        raise ValueError("agen masih bekerja")
    m = review.waiting_stage(review.read(id_))
    review.decide(id_, bool(j.get("approve")))
    if j.get("approve") and m == "draft":
        _launch(id_, "final", "render", id_, "--mode", "final")
    elif llm.is_ready():
        _launch(id_, "agent", "agent", id_)
    return {"ok": True}


def control_agent(id_: str, j: dict) -> dict:
    if j.get("action") == "stop":
        _stop(id_)
        return {"ok": True}
    if j.get("action") == "review":
        if _job(id_):
            raise ValueError("agen masih bekerja")
        review.open_draft(id_)
        return {"ok": True}
    if j.get("action") == "final":
        _launch(id_, "final", "render", id_, "--mode", "final")
        return {"ok": True}
    if not llm.is_ready():
        raise ValueError("kunci LLM belum diisi. Buka Pengaturan")
    review.ensure(id_)
    f = video.folder(id_) / "notes.json"
    C = json.loads(f.read_text("utf8")) if f.is_file() else {"request": "", "attempts": {}}
    if agent.spending(id_) >= C.get("rupiah_limit", 3000):
        if not j.get("raise_limit"):
            raise ValueError("batas biaya video ini sudah tercapai")
        C["rupiah_limit"] = round(agent.spending(id_)) + 2000
    video.write(f, C)
    _launch(id_, "agent", "agent", id_)
    return {"ok": True}


def music_list() -> dict:
    return {"mood": [{"id": k, "name": show(k).capitalize(), "purpose": v, "songs": [{"id": n, "name": n.replace("_", " ").capitalize(), "feeling": L["feeling"]} for n, L in SONGS.items() if L["mood"] == k]} for k, v in MOODS.items()],
            "own": [{"id": n, "name": n.split("/", 1)[1]} for n in music.owned()]}


def preview(name: str) -> Path:
    if name not in music.music_names() or name == "none":
        raise LookupError("musik itu tidak ada")
    sources = [ROOT / "stage/songs.py", ROOT / "stage/music.py", *(f for f in music.OWN_DIR.glob("*") if name.startswith("sendiri/") and f.stem == name.split("/", 1)[1])]
    f = PREVIEWS / (name.replace("/", "-") + ".wav")
    with _lock_file:
        if not f.is_file() or f.stat().st_mtime < max(s.stat().st_mtime for s in sources):
            music.sample(name, f)
    return f


def change_music(id_: str, j: dict) -> dict:
    with _lock_file:
        if _job(id_):
            raise ValueError("agen masih bekerja")
        return review.change_music(id_, str(j.get("song") or ""))


def change_style(id_: str, j: dict) -> dict:
    """Another look for one video. Its pictures are drawn again in the background; no agent, so no cost."""
    with _lock_file:
        if _job(id_):
            raise ValueError("video ini masih dikerjakan")
        redraw = review.change_style(id_, str(j.get("style") or ""))
    if redraw:
        _launch(id_, "style", "redraw", id_)
    return {"ok": True, "redraw": redraw}


def change_eyes(id_: str, j: dict) -> dict:
    """Takes effect at the agent's next step, so not while it is working."""
    with _lock_file:
        if _job(id_):
            raise ValueError("agen masih bekerja")
        review.ensure(id_)
        review.set_eyes(id_, str(j.get("eyes") or ""))
    return {"ok": True}


def save_key(j: dict) -> dict:
    """Write to .env. The value is never returned."""
    name, value = j.get("name"), str(j.get("value") or "").strip()
    if name not in KEYS:
        raise ValueError("nama kunci tidak dikenal")
    if re.search(r"[\s\"'#]", value) or len(value) > 400:
        raise ValueError("isinya tidak boleh memuat spasi, kutip, atau tanda #")
    if name == "STAGE_EYES" and value and value not in eyes.EYES:
        raise ValueError(f'mata "{value}" tidak ada. {choices(value, eyes.EYES)}')
    if name == "LLM_BASE_URL" and value and not value.startswith(("https://", "http://localhost", "http://127.0.0.1")):
        raise ValueError("alamat harus https, kecuali localhost")
    with _lock_file:
        f = ROOT / ".env"
        L = [x for x in (f.read_text("utf8").splitlines() if f.is_file() else []) if x.partition("=")[0].strip() != name]
        if value:
            L.append(f"{name}={value}")
        t = f.with_name(".env.tmp")
        t.touch(mode=0o600)
        t.write_text("\n".join(L) + "\n", "utf8")
        os.replace(t, f)
    return key_state()


def key_state() -> dict:
    return {n: bool(environment.env_key(n)) if n in SECRETS else environment.env_key(n) for n in KEYS} | {"default_model": llm.DEFAULT}


def requirements(repeat: bool) -> dict:
    with _lock_file:
        if repeat or not _requirements:
            _requirements[:] = [k for k in environment.check() if k["name"] != "Kunci ElevenLabs"]
    return {"machine": environment.machine(), "programs": _requirements, "keys": key_state()}


def poster(id_: str) -> Path:
    d = video.folder(id_)
    sources = next((d / n for n in ("draft.mp4", "final.mp4") if (d / n).is_file()), None)
    f = d / "poster.jpg"
    if sources and (not f.is_file() or f.stat().st_mtime < sources.stat().st_mtime):
        subprocess.run([environment.require("ffmpeg"), "-v", "error", "-y", "-ss", "4", "-i", str(sources), "-frames:v", "1", "-vf", "scale=360:-2", str(f)], check=False)
    return f


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *a):
        pass

    def _is_safe(self) -> bool:
        """Reject DNS rebinding and requests from other sites."""
        p = self.server.server_address[1]
        own_hosts = {f"127.0.0.1:{p}", f"localhost:{p}"}
        if self.headers.get("Host") not in own_hosts:
            return False
        origin = self.headers.get("Origin")
        if origin and origin not in {f"http://{r}" for r in own_hosts}:
            return False
        return self.command in ("GET", "HEAD") or (self.headers.get("X-Stage") == "1" and (self.headers.get("Content-Type") or "").startswith("application/json"))

    def _send(self, code: int, content: bytes, kind: str, **extra) -> None:
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(content)))
        for k, v in {"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff", "Referrer-Policy": "no-referrer", "Content_Security_Policy": "default-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'", **extra}.items():
            self.send_header(k.replace("_", "-"), v)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(content)

    def _preview(self, f: Path) -> None:
        """The style preview frame: the engine needs an inline import map and blob: textures, nothing else."""
        content = f.read_bytes()
        maps = re.search(rb'<script type="importmap">(.*?)</script>', content, re.S)[1]
        allowed = base64.b64encode(hashlib.sha256(maps).digest()).decode()
        self._send(200, content, "text/html; charset=utf-8", Content_Security_Policy=f"default-src 'self'; script-src 'self' 'sha256-{allowed}'; style-src 'self' 'unsafe-inline'; img-src 'self' blob: data:; connect-src 'self' blob:; frame-ancestors 'self'; base-uri 'none'")

    def _json(self, d, code=200):
        self._send(code, json.dumps(d, ensure_ascii=False).encode(), "application/json; charset=utf-8")

    def _file(self, f: Path, download=""):
        """A file with Range support, so the video can be scrubbed."""
        if not f.is_file():
            return self._json({"error": "berkas belum ada"}, 404)
        n, m = f.stat().st_size, re.fullmatch(r"bytes=(\d*)-(\d*)", self.headers.get("Range") or "")
        a, b = 0, n - 1
        if m and (m[1] or m[2]):
            a = int(m[1]) if m[1] else max(0, n - int(m[2]))
            b = min(int(m[2]), n - 1) if m[1] and m[2] else n - 1
            if a > b or a >= n:
                return self._send(416, b"", "text/plain", Content_Range=f"bytes */{n}")
        self.send_response(206 if m else 200)
        self.send_header("Content-Type", mimetypes.guess_type(f.name)[0] or "application/octet-stream")
        self.send_header("Content-Length", str(b - a + 1))
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("X-Content-Type-Options", "nosniff")
        if m:
            self.send_header("Content-Range", f"bytes {a}-{b}/{n}")
        if download:
            self.send_header("Content-Disposition", f'attachment; filename="{download}"')
        self.end_headers()
        if self.command == "HEAD":
            return
        with f.open("rb") as h:
            h.seek(a)
            remaining = b - a + 1
            while remaining > 0 and (x := h.read(min(262144, remaining))):
                self.wfile.write(x)
                remaining -= len(x)

    def _serve(self, f):
        try:
            if not self._is_safe():
                self.close_connection = True
                return self._json({"error": "permintaan ditolak"}, 403)
            f()
        except LookupError as e:
            self._json({"error": str(e.args[0])}, 404)
        except (ValueError, RuntimeError, TypeError) as e:
            self._json({"error": str(e)[:600]}, 400)
        except (BrokenPipeError, ConnectionResetError):
            self.close_connection = True

    def do_GET(self):
        self._serve(self._get)

    do_HEAD = do_GET

    def _get(self):
        u = urlsplit(self.path)
        j = unquote(u.path)
        if j == "/" or re.fullmatch(r"/(app|studio|series|style|world|start|preview)\.(js|css|html)", j) and (PAGES_DIR / j[1:]).is_file():
            f = PAGES_DIR / (j[1:] or "index.html")
            if j == "/preview.html":
                return self._preview(f)
            return self._send(200, f.read_bytes(), {".html": "text/html", ".js": "text/javascript", ".css": "text/css"}[f.suffix] + "; charset=utf-8")
        if ENGINE.fullmatch(j):
            return self._file(ROOT / j[1:])
        if m := re.fullmatch(r"/huruf/(600|800|body)", j):
            return self._file(ROOT / "assets/fonts" / FONTS[m[1]])
        if m := re.fullmatch(r"/gambar/([a-z-]+)\.jpg", j):
            return self._file(PAGES_DIR / f"{m[1]}.jpg")
        if j == "/api/music":
            return self._json(music_list())
        if m := re.fullmatch(r"/cuplikan/([a-z_]+|sendiri/[^/]+)", j):
            return self._file(preview(m[1]))
        if j == "/api/video":
            return self._json({"video": list_videos(), "llm": llm.is_ready(), "eyes": eyes.default()})
        if j == "/api/requirements":
            return self._json(requirements("again" in u.query))
        if m := re.fullmatch(r"/api/video/([^/]+)", j):
            return self._json(details(m[1]))
        if m := re.fullmatch(r"/berkas/([^/]+)/(.+)", j):
            if not ALLOWED.fullmatch(m[2]):
                raise LookupError("berkas tidak tersedia")
            f = poster(m[1]) if m[2] == "poster.jpg" else video.folder(m[1]) / m[2]
            return self._file(f, f"{m[1]}.mp4" if "unduh" in u.query else "")
        if (m := re.fullmatch(r"/api/(assets|series|styles|worlds)(/.*)?", j)) and (r := STUDIOS[m[1]].get(m[2] or "", dict(parse_qsl(u.query)))) is not None:
            return self._file(r) if isinstance(r, Path) else self._json(r)
        raise LookupError("halaman tidak ada")

    def do_POST(self):
        self._serve(self._edit)

    def _edit(self):
        n = int(self.headers.get("Content-Length") or 0)
        if n > 200_000:
            self.close_connection = True
            raise ValueError("isi terlalu besar")
        j = json.loads(self.rfile.read(n) or b"{}")
        if not isinstance(j, dict):
            raise ValueError("isi harus berupa objek")
        if self.path == "/api/video":
            return self._json(create_video(j))
        if self.path == "/api/key":
            return self._json(save_key(j))
        if (m := re.fullmatch(r"/api/(assets|series|styles|worlds)(/.*)?", unquote(self.path))) and (r := STUDIOS[m[1]].post(m[2] or "", j)) is not None:
            return self._json(r)
        m = re.fullmatch(r"/api/video/([^/]+)/(notes|delete|reopen|decide|agent|music|style|eyes)", self.path)
        if not m:
            raise LookupError("perintah tidak ada")
        id_, route = m[1], m[2]
        if not video.folder(id_).is_dir():
            raise LookupError(f'video "{id_}" tidak ada')
        t = j.get("t")
        h = {"notes": lambda: review.add_note(id_, j.get("content", ""), j.get("line", ""), round(float(t), 2) if t is not None else None), "delete": lambda: review.delete(id_, int(j["no"])), "reopen": lambda: review.reopen(id_, int(j["no"]), j.get("content", "")),
             "decide": lambda: decide(id_, j), "agent": lambda: control_agent(id_, j), "music": lambda: change_music(id_, j), "style": lambda: change_style(id_, j), "eyes": lambda: change_eyes(id_, j)}[route]()
        self._json(h)


def create_server(port: int) -> ThreadingHTTPServer:
    ThreadingHTTPServer.daemon_threads = True
    return ThreadingHTTPServer(("127.0.0.1", port), Handler)


def serve(port: int = 4173, open_: bool = True) -> None:
    s = None
    for p in range(port, port + 20):
        try:
            s = create_server(p)
            break
        except OSError:
            continue
    if not s:
        raise RuntimeError(f"port {port} sampai {port + 19} sedang dipakai. Coba --port lain")
    address = f"http://localhost:{s.server_address[1]}"
    print(f"Aplikasi: {address}\nTekan Ctrl+C untuk menutup", flush=True)
    series_work.ensure_runner()
    if open_:
        threading.Timer(0.4, webbrowser.open, [address]).start()
    try:
        s.serve_forever()
    except KeyboardInterrupt:
        print("Ditutup. Pekerjaan yang sedang berjalan tetap diteruskan.")
