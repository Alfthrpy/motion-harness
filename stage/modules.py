"""Code modules and gesture sequences made by agents: quarantine, automatic trial, then library (SPEC-011)."""
import base64
import hashlib
import json
import re
import subprocess
from difflib import SequenceMatcher
from pathlib import Path

from .direction import _check_sequence, library
from .environment import ROOT, require
from .suggest import choices

NAME = re.compile(r"[a-z][a-z0-9_]{1,40}")
# The browser is already cut off from the network. This list gives a clear message and closes shortcuts that break repeatability.
FORBIDDEN = {
    r"\bimport\b": "modul tidak boleh mengimpor. Three.js ada di api.THREE",
    r"\b(fetch|XMLHttpRequest|WebSocket|WebTransport|EventSource|RTCPeerConnection|sendBeacon|Worker|SharedWorker)\b": "modul tidak boleh memakai jaringan atau pekerja",
    r"\bDate\b|performance\s*\.\s*now": "waktu hanya dari t di draw(t)",
    r"Math\s*\.\s*random|\bcrypto\b": "pakai api.random(api.seed, nomor), supaya hasilnya selalu sama",
    r"\b(eval|Function|constructor)\b": "kode tidak boleh dibuat saat berjalan",
    r"\b(setTimeout|setInterval|requestAnimationFrame|queueMicrotask)\b": "gambar hanya dari t; tanpa pewaktu",
    r"\b(window|globalThis|self|document|navigator|location|localStorage|sessionStorage|indexedDB|parent|top|frames)\b": "modul hanya memakai yang ada di api. Bila ini nama variabelmu sendiri, ganti namanya, misalnya atas. Kanvas: api.canvas(lebar, tinggi) atau api.screen()",
}
MANIFEST = ("purpose", "content", "example")


class ModuleError(ValueError):
    pass


def _strip_comments(s: str) -> str:
    return re.sub(r"/\*.*?\*/|(?<![:'\"])//[^\n]*", " ", s, flags=re.S)


def check_code(code: str) -> list[str]:
    g, k = [], _strip_comments(code)
    if len(code) > 20000:
        g.append(f"{len(code)} huruf; maksimal 20000")
    if not re.search(r"export\s+(async\s+)?function\s+build\s*\(|export\s+const\s+build\b", k):
        g.append("tulis: export function build(api, data) { ...; return { draw(t) { ... } }; }")
    for pattern, cause in FORBIDDEN.items():
        m = re.search(pattern, k)
        if m:
            g.append(f'baris {k[:m.start()].count(chr(10)) + 1}: "{m[0]}" dilarang. {cause}')
    return g


def find_twin(name: str, purpose: str, code: str = "") -> str | None:
    """An existing module or gesture that is very similar; better to use or extend that one."""
    word_set = lambda s: {w for w in re.findall(r"[a-z]{3,}", s.lower()) if w not in ("yang", "dan", "untuk", "dengan", "dari", "satu")}
    for f in [*(ROOT / "modules").glob("*.json"), *(ROOT / "library/gestures").glob("*.json")]:
        if f.stem == name:
            continue
        m = json.loads(f.read_text("utf8"))
        a, b = word_set(purpose), word_set(m.get("purpose", ""))
        purpose_similarity = len(a & b) / max(1, len(a | b))
        js = f.with_suffix(".js")
        code_similarity = SequenceMatcher(None, _strip_comments(code), _strip_comments(js.read_text("utf8")), autojunk=False).quick_ratio() if code and js.is_file() else 0
        if purpose_similarity > 0.6 or (code_similarity > 0.97 and purpose_similarity > 0.25):
            return f.stem
    return None


def users(name: str) -> list[str]:
    """Videos whose direction draws with this module."""
    from . import video
    result = []
    for f in sorted(video.VIDEO.glob("*/direction.json")):
        try:
            S = json.loads(f.read_text("utf8")).get("scenes") or []
            if any(name == (m if isinstance(m, str) else m.get("name")) for s in S for m in s.get("modules") or []):
                result.append(f.parent.name)
        except (ValueError, AttributeError, TypeError):
            continue
    return result


WORKING_ON = ""  # the built-in agent's video; empty when nobody said which video a module is for


def create_module(name: str, code: str, manifest: dict, set_: str = "uji@1", replace: bool = False) -> dict:
    """Store in quarantine after passing the trial. Library modules are not overwritten; make a new name, e.g. hujan2."""
    _check_name(name)
    g = check_code(code)
    g += [f'manifes.{k}: belum diisi' for k in MANIFEST if k not in manifest]
    old = ROOT / "modules" / f"{name}.json"
    if old.is_file() and json.loads(old.read_text("utf8")).get("status") == "pustaka":
        g.append(f'"{name}" sudah di pustaka dan dipakai video lain. Pakai nama baru, misalnya {name}2')
    U = [v for v in users(name) if v != WORKING_ON] if old.is_file() else []
    if len(U) > (0 if WORKING_ON else 1):  # an unnamed caller may be fixing its own video
        g.append(f'"{name}" dipakai video lain ({", ".join(U[:3])}), jadi mengubahnya ikut mengubah video itu. Pakai nama baru, misalnya {name}2, lalu ganti namanya di arahanmu')
    k = None if replace else find_twin(name, str(manifest.get("purpose", "")), code)
    if k:
        g.append(f'mirip dengan "{k}" yang sudah ada. Pakai itu, atau kirim ulang dengan ganti=true bila memang berbeda')
    if g:
        raise ModuleError("Modul belum bisa dipakai:\n- " + "\n- ".join(g))
    f = ROOT / "modules" / f"{name}.js"
    f.parent.mkdir(exist_ok=True)
    attempt = f.with_name(f"_coba_{name}.js")
    attempt.write_text(code, "utf8")
    try:
        h = trial(attempt, manifest.get("example") or {}, set_)
        if not h["passed"]:
            raise ModuleError("Modul gagal diuji:\n- " + "\n- ".join(h["error"]))
        f.write_text(code, "utf8")
    finally:
        attempt.unlink(missing_ok=True)
    old.write_text(json.dumps({"name": name, **{k: manifest[k] for k in MANIFEST}, "author": manifest.get("author", "agen"), "license": manifest.get("license", "sama dengan repo"), "status": "karantina", "fingerprint": fingerprint(f), "ms": h["ms"]}, ensure_ascii=False, indent=1), "utf8")
    image = ROOT / "out/modules" / f"{name}.png"
    image.parent.mkdir(parents=True, exist_ok=True)
    image.write_bytes(base64.b64decode(h["image"]))
    return {"modules": name, "status": "karantina", "pause": h["pause"], "image": str(image), "usage": {"modules": [{"name": name, "content": manifest["example"]}]}}


def trial(f: Path, content: dict, set_: str) -> dict:
    try:
        p = subprocess.run([require("node"), str(ROOT / "tools/module_trial.mjs"), f.relative_to(ROOT).as_posix(), json.dumps(content), set_], capture_output=True, text=True, cwd=ROOT, timeout=45)
        return json.loads(p.stdout.strip().splitlines()[-1])
    except (subprocess.TimeoutExpired, IndexError, ValueError):
        return {"passed": False, "error": ["pengujian berhenti tanpa hasil; kemungkinan perulangan tanpa akhir atau memori habis"]}


def fingerprint(f: Path) -> str:
    return hashlib.sha256(f.read_bytes()).hexdigest()[:16]


def _check_name(name: str) -> None:
    if not NAME.fullmatch(name or ""):
        raise ModuleError(f'nama "{name}" tidak sah. Huruf kecil, angka, dan _, misalnya hujan_deras')


def create_gesture(name: str, steps: list, purpose: str) -> dict:
    _check_name(name)
    g = _check_sequence("motion", {"steps": steps})
    if name in library()["actions"]:
        g.append(f'"{name}" sudah ada sebagai aksi bawaan')
    f = ROOT / "library/gestures" / f"{name}.json"
    if f.is_file() and json.loads(f.read_text("utf8")).get("status") == "pustaka":
        g.append(f'"{name}" sudah di pustaka. Pakai nama baru, misalnya {name}2')
    k = find_twin(name, purpose)
    if k:
        g.append(f'mirip dengan "{k}" yang sudah ada')
    if g:
        raise ModuleError("Gerak belum bisa dipakai:\n- " + "\n- ".join(g[:10]))
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps({"name": name, "purpose": purpose, "steps": steps, "status": "karantina"}, ensure_ascii=False, indent=1), "utf8")
    return {"motion": name, "status": "karantina", "usage": {"do": name}}


def approve(name: str) -> dict:
    """Promote from quarantine to the library. Only through the CLI by the owner, not available in MCP."""
    for f in (ROOT / "modules" / f"{name}.json", ROOT / "library/gestures" / f"{name}.json"):
        if f.is_file():
            m = json.loads(f.read_text("utf8"))
            js = f.with_suffix(".js")
            if js.is_file() and fingerprint(js) != m["fingerprint"]:
                raise ModuleError(f'kode "{name}" berubah sejak diuji. Uji ulang dengan stage create modul')
            m["status"] = "pustaka"
            f.write_text(json.dumps(m, ensure_ascii=False, indent=1), "utf8")
            return m
    existing = [f.stem for f in [*(ROOT / "modules").glob("*.json"), *(ROOT / "library/gestures").glob("*.json")]]
    raise ModuleError(f'"{name}" tidak ada. {choices(name, existing)}')
