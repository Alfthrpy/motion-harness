"""Making one asset from one sentence (SPEC-018). Each job is a folder in out/asset-jobs and its own process.

request.json  what the owner asked; written once by the app
state.json    progress, cost, and result; written only by the job itself
alive         touched every two seconds while the job runs, so a restarted app knows its state without trusting a pid
cancel        created by the app; the job sees it and stops itself and everything it started
design.json   the last design that passed the checker, so a retry after a failed bake costs nothing
"""
import copy
import json
import os
import re
import secrets
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

from . import asset_pictures, assets, cast, characters, llm, modules, tools
from .environment import ROOT
from .suggest import choices
from .video import write

KINDS = ("character", "set", "gesture", "module", "extra")
ID = re.compile(r"\d{8}-\d{6}-[0-9a-f]{4}")
NAMES = {"character": "tokoh", "set": "tempat", "gesture": "gerak", "module": "efek", "extra": "figuran"}
LIMITS, DEFAULT_LIMIT = (300, 500, 1000, 2000), 500  # rupiah per job
ROUNDS, MAX_LIVE, STALE = 4, 4, 20
MAX_TOKENS, MIN_TOKENS = 16000, 3000
STAGES = {
    "character": [("design", "Merancang tokohnya"), ("draw", "Menggambar dari semua sisi")],
    "extra": [("design", "Mencari orang baru"), ("draw", "Menggambar dari semua sisi")],
    "gesture": [("design", "Merangkai geraknya"), ("draw", "Merekam contohnya")],
    "module": [("design", "Menulis dan menguji efeknya"), ("draw", "Merekam contohnya")],
    "set": [("design", "Merancang ruangannya"), ("bake", "Membangun dan menyinari ruangan"), ("draw", "Memotret tiap suasana")],
}


class JobError(RuntimeError):
    """Already written for the owner: what happened and what to do next."""


def jobs_folder() -> Path:
    return ROOT / "out/asset-jobs"


def _folder(id_: str) -> Path:
    if not ID.fullmatch(str(id_)) or not (jobs_folder() / id_ / "request.json").is_file():
        raise LookupError("pekerjaan itu sudah tidak ada")
    return jobs_folder() / id_


def _json(f: Path) -> dict:
    try:
        return json.loads(f.read_text("utf8")) if f.is_file() else {}
    except ValueError:
        return {}


# ------------------------------------------------------------- the app's side
def _is_alive(d: Path) -> bool:
    f = d / "alive"
    return f.is_file() and time.time() - f.stat().st_mtime < STALE


def state(id_: str) -> dict:
    d = _folder(id_)
    R, S = _json(d / "request.json"), _json(d / "state.json")
    s, alive = S.get("status", "queued"), _is_alive(d)
    if s in ("queued", "running") and not alive:
        s, S["error"] = ("canceled", "") if (d / "cancel").is_file() else ("failed", "Pekerjaannya berhenti di tengah jalan, mungkin PC dimatikan. Tekan Coba lagi.")
    stages = [{"id": k, "name": n} for k, n in STAGES[R["kind"]]]
    stage = S.get("stage") or stages[0]["id"]
    usual = _json(jobs_folder() / "usual.json").get(f'{R["kind"]}-{stage}')
    result = S.get("result", "")
    return {"id": id_, "kind": R["kind"], "kind_name": NAMES[R["kind"]], "sentence": R.get("sentence", ""), "base": R.get("base", ""), "base_name": R.get("base_name", ""), "world": R.get("world", ""), "limit": R.get("limit", 0), "created": R["created"],
            "status": s, "stopping": (d / "cancel").is_file() and alive, "stages": stages, "stage": stage, "stage_seconds": round(time.time() - S["stage_at"]) if s == "running" and S.get("stage_at") else 0, "usual_seconds": usual,
            "round": S.get("round", 0), "cost": S.get("cost", 0), "cost_known": S.get("cost_known", True), "error": S.get("error", "") if s == "failed" else "", "technical": S.get("technical", "") if s in ("failed", "running") else "", "summary": S.get("summary", ""), "result": result, "has_design": (d / "design.json").is_file()}


def listing() -> list[dict]:
    """Jobs the owner still has something to do with: running, failed, or finished and waiting for approval."""
    L = []
    for d in sorted(jobs_folder().glob("*-*-*"), reverse=True) if jobs_folder().is_dir() else []:
        if not ID.fullmatch(d.name) or not (d / "request.json").is_file():
            continue
        K = state(d.name)
        if K["status"] in ("queued", "running", "failed"):
            L.append(K)
    return L


def _request(kind: str, sentence: str, base: str, limit: int, **more) -> dict:
    return {"kind": kind, "sentence": sentence, "base": base, "limit": limit, "created": time.time(), **more}


def _launch(R: dict, design: dict | None = None) -> dict:
    if sum(K["status"] in ("queued", "running") for K in listing()) >= MAX_LIVE:
        raise ValueError(f"sudah ada {MAX_LIVE} pekerjaan. Tunggu salah satu selesai, atau hentikan dulu")
    id_ = f'{time.strftime("%Y%m%d-%H%M%S")}-{secrets.token_hex(2)}'
    d = jobs_folder() / id_
    d.mkdir(parents=True)
    for old in sorted((x for x in jobs_folder().iterdir() if ID.fullmatch(x.name) and not _is_alive(x)), reverse=True)[60:]:
        shutil.rmtree(old, ignore_errors=True)
    if design:
        write(d / "design.json", design)
    write(d / "request.json", R)
    (d / "alive").touch()
    with (d / "log.txt").open("w", encoding="utf8") as f:
        p = subprocess.Popen([sys.executable, "-m", "stage.asset_jobs", id_], stdout=f, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, cwd=ROOT, start_new_session=os.name != "nt", env={**os.environ, "PYTHONIOENCODING": "utf8"})
    tools._CHILDREN[p.pid] = p
    return {"id": id_}


def start(j: dict) -> dict:
    kind, sentence, base = str(j.get("kind") or ""), " ".join(str(j.get("sentence") or "").split()), str(j.get("base") or "")
    if kind not in KINDS:
        raise ValueError("pilih dulu mau membuat apa")
    if kind == "extra":
        return _launch(_request("extra", "", "", 0))
    if len(sentence) < 4:
        raise ValueError("tulis dulu apa yang berbeda, satu kalimat cukup" if base else "tulis dulu maunya seperti apa, satu kalimat cukup")
    if len(sentence) > 600:
        raise ValueError("terlalu panjang. Batasnya 600 huruf")
    base_name = ""
    if base:
        assets.find(kind, base)
        if kind == "set" and not (ROOT / "set" / base / "layout.json").is_file():
            raise ValueError("tempat ini tidak punya denah, jadi belum bisa dibuat variasinya. Mulai dari tempat lain")
        base_name = assets.entry(kind, base, assets.read_catalog(), {})["name"]
    limit = j.get("limit") or DEFAULT_LIMIT
    if limit not in LIMITS:
        raise ValueError(f"batas biaya: pilih {', '.join(map(str, LIMITS))}")
    if not llm.is_ready():
        raise ValueError("kunci LLM belum diisi. Buka Pengaturan, atau pakai agenmu sendiri")
    if kind == "set":
        _need_blender()
    from . import world
    w = j.get("world") or world.active()
    if w:
        world.read(w)
    return _launch(_request(kind, sentence, base, limit, base_name=base_name, world=w))


def _need_blender() -> None:
    from .factory.set import blender_command
    try:
        blender_command()
    except ValueError:
        raise ValueError("membuat tempat butuh Blender, dan belum terpasang di PC ini. Cara memasangnya ada di Pengaturan") from None


def control(id_: str, action: str) -> dict:
    d = _folder(id_)
    K = state(id_)
    live = K["status"] in ("queued", "running")
    if action == "cancel":
        if live:
            (d / "cancel").touch()
            until = time.time() + 6
            while _is_alive(d) and time.time() < until:
                time.sleep(0.2)
        return state(id_)
    if live:
        raise ValueError("pekerjaan ini masih berjalan")
    if action == "dismiss":
        shutil.rmtree(d)
        return {"ok": True}
    if action == "retry":
        R = _json(d / "request.json")
        if R["kind"] != "extra" and not (K["has_design"] or llm.is_ready()):
            raise ValueError("kunci LLM belum diisi. Buka Pengaturan, atau pakai agenmu sendiri")
        if R["kind"] == "set":
            _need_blender()
        new = _launch({**R, "created": time.time()}, _json(d / "design.json") if R["kind"] == "set" else None)
        shutil.rmtree(d, ignore_errors=True)
        return new
    raise ValueError("perintah itu tidak ada")


def message_for_agent(kind: str, sentence: str, base: str) -> str:
    """What the owner can paste to their own agent when there is no LLM key."""
    s = sentence.strip() or "(tulis maunya di sini)"
    tool = {"extra": "figuran"}.get(kind, NAMES.get(kind, "aset"))
    found = {"character": "characters", "set": "furniture", "gesture": "gestures", "module": "modules"}.get(kind, "characters")
    if base:
        n, _, v = base.partition("@")
        new = f"{n}@{_next_version(kind, base)}" if v else f"nama baru, misalnya {base}2"
        return f'Dengan alat panggung, buat variasi {tool} {base}: {s}. Baca guide("create"), ubah hanya yang diminta, lalu kirim lewat create("{kind}", ...) sebagai {new}. Jangan menimpa yang lama.'
    return f'Dengan alat panggung, buat {tool} baru: {s}. Baca guide("create"), lihat search("{found}"), lalu kirim lewat create("{kind}", ...).'


# ------------------------------------------------------------- names
def slug(name: str) -> str:
    import unicodedata
    s = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "_", s).strip("_").lstrip("0123456789_")[:32]


def _next_version(kind: str, base: str) -> int:
    n = base.split("@")[0]
    return max([int(x.split("@")[1]) for x in assets.ids(kind) if x.split("@")[0] == n] + [int(x["key"].split("@")[1]) for x in assets.trash() if x["key"].startswith(f"{kind}/{n}@")], default=0) + 1


def _new_id(kind: str, name: str, sentence: str) -> str:
    n = slug(name)
    if len(n) < 2:
        raise ValueError('name: isi nama yang wajar, misalnya "Pak Joko"')
    used = {x.split("@")[0] for x in assets.ids(kind)}
    if n in used:
        if kind == "character" and name.lower() not in sentence.lower():
            raise ValueError(f'name: "{name}" sudah dipakai tokoh lain. Pilih nama lain')
        i = 2
        while f"{n}_{i}" in used:
            i += 1
        n = f"{n}_{i}"
    return f"{n}@1"


# ------------------------------------------------------------- changing a copy
def merge(old, change, where: str = "", changed: list | None = None):
    """The change on top of a copy. null removes a part; lists are replaced whole."""
    changed = [] if changed is None else changed
    if not isinstance(change, dict) or not isinstance(old, dict):
        if change != old:
            changed.append(where)
        return copy.deepcopy(change), changed
    new = copy.deepcopy(old)
    for k, v in change.items():
        path = f"{where}.{k}".lstrip(".")
        if v is None:
            if k in new:
                del new[k]
                changed.append(path)
        else:
            new[k] = merge(new[k], v, path, changed)[0] if k in new else copy.deepcopy(v)
            if k not in old:
                changed.append(path)
    return new, changed


def merge_layout(old: dict, change: dict) -> tuple[dict, list]:
    """Props and points are replaced or added by name; the rest of the layout works like merge()."""
    change = dict(change)
    new, changed = copy.deepcopy(old), []
    gone = change.pop("remove", None) or []
    if not isinstance(gone, list):
        raise ValueError('remove: tulis daftar nama, misalnya ["jam", "rak"]')
    names = {x["name"] for part in ("props", "points") for x in old[part]}
    for n in gone:
        if n not in names:
            raise ValueError(f'remove: "{n}" tidak ada di denah. Pilih: {", ".join(sorted(names))}')
        changed.append(f"-{n}")
    for part in ("props", "points"):
        L = {x["name"]: x for x in new[part] if x["name"] not in gone}
        for x in change.pop(part, None) or []:
            if not isinstance(x, dict) or not x.get("name"):
                raise ValueError(f"{part}: setiap isi harus punya name")
            if L.get(x["name"]) != x:
                changed.append(x["name"])
            L[x["name"]] = x
        new[part] = list(L.values())
    rest, more = merge({k: v for k, v in new.items() if k not in ("props", "points")}, change)
    return {**rest, "props": new["props"], "points": new["points"]}, changed + more


# ------------------------------------------------------------- what the model reads and what it must answer
def extract_json(s: str) -> dict:
    m = re.findall(r"```(?:json)?\s*\n(.*?)```", s, re.S)
    t = m[-1] if m else s[s.find("{"): s.rfind("}") + 1]
    try:
        d = json.loads(t)
    except json.JSONDecodeError as e:
        raise ValueError(f"JSON rusak di baris {e.lineno}: {e.msg}. Di sekitar: {t[max(0, e.pos - 40):e.pos + 20]!r}") from None
    if not isinstance(d, dict):
        raise ValueError("kirim satu objek JSON")
    return d


def _compact(d) -> str:
    return json.dumps(d, ensure_ascii=False, separators=(",", ":"))


def _guide(a: str, b: str = "") -> str:
    t = tools.guide("create").split(f"\n## {a}", 1)[1]
    return f"## {a}" + (t.split(f"\n## {b}", 1)[0] if b else t)


def _card(id_: str) -> dict:
    return {k: v for k, v in _json(assets.source("character", id_)).items() if k not in ("id", "approved_at", "accessories")}


def _card_limits() -> str:
    """The checker's own table, so the guide and the checker cannot disagree."""
    L = []
    for path, (required, fields) in characters.SCHEMA.items():
        L.append(f"- {path or '(paling atas)'}{'' if required else ' (boleh tidak ada)'}: " + "; ".join(f"{n} {b[0]}..{b[1]}" if isinstance(b, tuple) else f"{n} salah satu dari {'/'.join(b)}" if isinstance(b, list) else f"{n} {'#rrggbb' if b == 'color' else 'teks'}" for n, b in fields.items()))
    L.append("- boleh ada: " + "; ".join(f"{n} {b[0]}..{b[1]}" if isinstance(b, tuple) else f"{n} {'#rrggbb' if b == 'color' else '/'.join(b)}" for n, b in characters.CHOICES.items()))
    L.append(f"- head.hair: isi line ([[bujur, lintang], ...] garis rambut dari -180 sampai 180; lintang 30 = dahi, -40 = tengkuk), atau headscarf, atau botak: true. clumps[].shape: {'/'.join(characters.SHAPES)}, size 0.05..0.7")
    return "\n".join(L)


def _voices() -> dict:
    from .voice import PROVIDERS, provider
    return provider("dalang").voices() if "dalang" in PROVIDERS else {}


def _similar(kind: str, sentence: str, n: int) -> list[str]:
    """Approved examples that share the most words with the request."""
    words = {w for w in re.findall(r"[a-z]{3,}", sentence.lower())}
    L = [(len(words & set(re.findall(r"[a-z]{3,}", json.dumps(assets._read(assets.source(kind, i)), ensure_ascii=False).lower()))), i) for i in assets.ids(kind) if assets.status(kind, i) == "approved"]
    return [i for _, i in sorted(L, key=lambda x: (-x[0], x[1]))[:n]]


CHANGE = "Jawab satu blok JSON berisi HANYA bagian yang berubah, dengan susunan yang sama. Yang tidak ditulis tetap seperti semula. Isi null untuk membuang satu bagian. Daftar diganti seluruhnya."
SUMMARY = 'Tambahkan "summary": satu kalimat bahasa Indonesia sehari-hari untuk pemilik, tanpa istilah teknis. Sebut hanya yang benar-benar ada di JSON; bila sebagian permintaan tidak tersedia di susunan ini, akui di summary (misalnya: handuknya belum bisa digambar)'


def prompt(R: dict) -> list[dict]:
    kind, ask, base = R["kind"], R["sentence"], R.get("base")
    if kind == "character":
        cards = [base] if base else _similar("character", ask, 1)
        system = f"Kamu merancang tokoh kartun 2D untuk harness panggung. Tokoh ditulis sebagai kartu JSON; gambarnya dibuat mesin.\n\n{_guide('Tokoh')}\n\n## Batas tiap bagian\n{_card_limits()}\n\n## Suara (voice.dalang)\n{_compact(_voices())}\n\n" + "\n\n".join(f"## Kartu {x}\n{_compact(_card(x))}" for x in cards)
        user = f'Buat variasi dari kartu {base}. Permintaan pemilik: "{ask}"\n\n{CHANGE} Ubah seperlunya supaya permintaannya jelas terlihat, dan jangan mengubah yang lain. {SUMMARY}, tentang apa yang berubah.' if base else \
            f'Rancang tokoh baru. Permintaan pemilik: "{ask}"\n\nTulis orangnya, bukan gambarnya: name, role, traits, speaking_style, catchphrases, voice, dan "brief" yang isinya hanya dari pilihan ini: {cast.fields_text()} (extras: daftar, paling banyak 3). Mesin merakit kartunya dari brief. Yang diminta pemilik tetapi tidak ada di brief, misalnya warna tertentu, tulis di "change" dengan susunan kartu; isi hanya yang diminta. Bagian tubuh yang tidak ada di kartu, misalnya sayap atau tanduk rusa, gambar sendiri di "change" sebagai "drawn", sebuah daftar. {characters.DRAWN} Siluetnya harus mudah dibedakan dari tokoh lain. Nama yang sudah dipakai: {", ".join(sorted({assets._read(assets.source("character", i)).get("name", "") for i in assets.ids("character")}))}. Jawab satu blok JSON. {SUMMARY}, tentang tokohnya.'
    elif kind == "set":
        from .factory.textures import KINDS as MATERIALS
        examples = [_json(ROOT / "set" / base / "layout.json")] if base else [_json(ROOT / f"library/layouts/{n}.json") for n in ("warkop", "taman")]
        system = f"Kamu merancang ruangan 3D untuk harness panggung. Ruangan ditulis sebagai denah JSON berisi hubungan antarbenda; bentuk dan cahayanya dibuat mesin.\n\n{_guide('Set', 'Tokoh')}\n\nBahan: {', '.join(MATERIALS)}. Ditulis bahan:#rrggbb.\n\n## Benda yang ada: [lebar, tinggi, dalam] meter\n{_compact({k: [v['size'], v['purpose']] for k, v in _furniture().items()})}\n\n" + "\n\n".join(f"## Contoh denah {x.get('id')}\n{_compact(x)}" for x in examples if x)
        user = f'Buat variasi dari denah {base}. Permintaan pemilik: "{ask}"\n\nJawab satu blok JSON berisi HANYA yang berubah: bagian atas denah yang berubah (name, floor, walls, size, ...), "props" berisi benda baru atau pengganti (ditulis lengkap, dikenali dari name), "points" begitu juga, dan "remove" berisi nama benda atau titik yang dibuang. Yang tidak ditulis tetap seperti semula. {SUMMARY}, tentang apa yang berubah.' if base else \
            f'Rancang tempat baru. Permintaan pemilik: "{ask}"\n\nIsi 10 sampai 20 benda supaya terasa dihuni, minimal 3 titik berdiri, 1 duduk bila masuk akal, dan 2 permukaan. Sisakan lantai kosong di depan untuk tokoh. Nama titik memakai bahasa Inggris seperti di contoh. Untuk luar ruangan, isi "kind": "outdoor".{_palette(R)} Jawab satu blok JSON berisi denah lengkap tanpa id. {SUMMARY}, tentang tempatnya.'
    elif kind == "gesture":
        from .direction import BODY_PARTS
        examples = [base] if base else assets.ids("gesture")[:2]
        system = f"Kamu merangkai gerak tubuh untuk tokoh kartun di harness panggung.\n\n{_guide('Gerak: merangkai bagian tubuh', 'Modul')}\n\nBatas angka tiap bagian (boleh minus): {_compact(BODY_PARTS)}\n\n" + "\n\n".join(f"## Contoh {x}\n{_compact({k: v for k, v in assets._read(assets.source('gesture', x)).items() if k != 'status'})}" for x in examples)
        user = (f'Buat variasi dari gerak {base}. Permintaan pemilik: "{ask}"\n\nPakai name baru, dan tulis bedanya di purpose.' if base else f'Rangkai gerak baru. Permintaan pemilik: "{ask}"') + f'\n\nMulai dan akhiri dengan tubuh kembali biasa, total 1 sampai 4 detik, dan geraknya harus jelas terlihat dari jauh. name: huruf kecil dan _, bahasa Indonesia. Jawab satu blok JSON lengkap. {SUMMARY}, tentang geraknya.'
    else:
        old = f"\n\n## Efek {base} sekarang\n```js\n{assets.source('module', base).with_suffix('.js').read_text('utf8')}\n```\n{_compact({k: v for k, v in _json(assets.source('module', base)).items() if k in modules.MANIFEST})}" if base else ""
        system = f"Kamu menulis efek Three.js untuk harness panggung.\n\n{_guide('Modul: kode untuk hujan, kendaraan, grafik, efek', 'Set')}{old}"
        user = (f'Buat variasi dari efek {base} dengan name baru. Permintaan pemilik: "{ask}"' if base else f'Tulis efek baru. Permintaan pemilik: "{ask}"') + f'\n\nJawab dua blok: satu blok ```json berisi name (huruf kecil dan _, bahasa Indonesia), purpose, content, example; lalu satu blok ```js berisi kodenya. {SUMMARY}, tentang efeknya, di blok json.'
    return [{"role": "system", "content": system}, {"role": "user", "content": user}]


def _palette(R: dict) -> str:
    """Rooms of one world share its colours."""
    if not R.get("world"):
        return ""
    from . import cast, world
    try:
        P = world.dna(world.read(R["world"]))["palette"]
    except LookupError:
        return ""
    return f" Warna lantai, dinding, dan benda diambil dari atau serasi dengan: {', '.join(P)}; dinding paling pucat supaya tokoh menonjol."


def _furniture() -> dict:
    from .factory.catalog import CATALOG
    return {k: v for k, v in CATALOG.items() if not k.startswith("_")}


def _grown(brief: dict, R: dict) -> dict:
    """The drawn part of a new card: in the house style of the world, and unlike everybody in the library."""
    from . import world
    w = R.get("world") or ""
    W = world.read(w) if w in world.ids() else None
    seed = W["seed"] if W else ""
    return cast.choose(brief, f"{seed}/{R['sentence']}/{R.get('created', 0)}", world.dna(W) if W else None, [assets._read(assets.source("character", i)) for i in assets.ids("character")])


def from_brief(d: dict, R: dict) -> dict:
    """A card from a short description ("brief") plus the exact wishes ("change"). A full card passes through."""
    d = dict(d)
    brief, change = d.pop("brief", None), d.pop("change", None)
    if isinstance(brief, dict):
        d, wrong = {**_grown(brief, R), **d}, [f'brief.{n}: "{str(x)[:40]}" tidak ada. {choices(str(x), [o for o in cast.FIELDS[n] if o])}' for n, v in brief.items() if n in cast.FIELDS for x in (v if isinstance(v, list) else [v]) if x and x not in cast.FIELDS[n]]
        if wrong:
            raise ValueError("\n".join(wrong))
        if isinstance(change, dict) and change:
            d, _ = merge(d, change)
    return d


def accept_character(R: dict, answer: str) -> tuple[str, dict, str]:
    """Check, save, and draw one card. Returns (id, card, summary)."""
    d = extract_json(answer)
    summary = str(d.pop("summary", "") or "")
    for k in ("id", "approved_at", "accessories"):
        d.pop(k, None)
    if R.get("base"):
        k, changed = merge(_card(R["base"]), d)
        if not changed:
            raise ValueError("tidak ada yang berubah dari kartu lama. Kirim bagian yang berubah saja, sesuai permintaan pemilik")
        k["id"] = f'{R["base"].split("@")[0]}@{_next_version("character", R["base"])}'
    else:
        d = from_brief(d, R)
        k = {**d, "id": _new_id("character", str(d.get("name") or ""), R["sentence"])}
    voices = _voices()
    v = (k.get("voice") or {}).get("dalang") if isinstance(k.get("voice"), dict) else None
    if voices and v not in voices:
        raise ValueError(f'voice: tulis {{"dalang": "..."}} dengan salah satu dari {", ".join(voices)}')
    f = ROOT / "characters" / f"{k['id']}.json"
    if f.exists():
        raise ValueError(f"{k['id']} sudah ada")
    try:
        characters.save(k)
    except Exception as e:
        f.unlink(missing_ok=True)
        raise e if isinstance(e, ValueError) else ValueError(f"kartu ini tidak bisa digambar: {e}"[:600]) from None
    return k["id"], k, summary


def _on_the_same_spot(layout: dict) -> list[str]:
    """Things on a wall may overlap for the builder, but a clock across a sign looks like a mistake."""
    from .factory.layout import arrange, overlap
    L = [q for q in arrange(layout)[0].values() if (q.content.get("position") or {}).get("relation") == "on_wall" and q.content["kind"] != "tirai"]  # a curtain belongs over its window
    return [f'props: "{a.name}" dan "{b.name}" bertumpuk di dinding. Geser shift atau height salah satunya' for i, a in enumerate(L) for b in L[i + 1:] if overlap(a, b) > 0.02]


def accept_set(R: dict, answer: str) -> tuple[str, dict, str]:
    from .factory.set import assemble
    d = extract_json(answer)
    summary = str(d.pop("summary", "") or "")
    d.pop("id", None)
    if R.get("base"):
        old = _json(ROOT / "set" / R["base"] / "layout.json")
        new, changed = merge_layout(old, d)
        if not changed:
            raise ValueError("tidak ada yang berubah dari denah lama. Kirim bagian yang berubah saja, sesuai permintaan pemilik")
        new["id"] = f'{R["base"].split("@")[0]}@{_next_version("set", R["base"])}'
    else:
        new = {"id": _new_id("set", str(d.get("name") or ""), R["sentence"]), **d}
    errors = []
    if not isinstance(new.get("props"), list) or not isinstance(new.get("points"), list):
        raise ValueError('denah: isi "props" dan "points" sebagai daftar')
    if len(new["props"]) < 8:
        errors.append(f"props: baru {len(new['props'])} benda, ruangannya terasa kosong. Isi minimal 10")
    kinds = [t.get("kind", "stand") for t in new["points"] if isinstance(t, dict)]
    for k, n, what in (("stand", 3, "tempat berdiri"), ("surface", 1, "permukaan untuk menaruh benda")):
        if kinds.count(k) < n:
            errors.append(f"points: perlu minimal {n} titik {k} ({what})")
    for i, t in enumerate(new["points"]):
        if not isinstance(t, dict) or not re.fullmatch(r"[a-z][a-z0-9_]{1,40}", str(t.get("name", ""))):
            errors.append(f"points[{i}].name: huruf kecil, angka, dan _")
    size = new.get("size")
    if isinstance(size, list) and len(size) == 3 and all(isinstance(v, (int, float)) for v in size) and not (2.5 <= size[0] <= 14 and 2.5 <= size[1] <= 12 and 2.2 <= size[2] <= 6):
        errors.append(f"size: {size} di luar batas. Lebar 2.5..14, dalam 2.5..12, tinggi 2.2..6 meter")
    if errors:
        raise ValueError("\n".join(errors))
    try:
        assemble(new)
        if errors := _on_the_same_spot(new):
            raise ValueError("\n".join(errors))
    except ValueError:
        raise
    except (KeyError, TypeError, AttributeError, IndexError) as e:
        raise ValueError(f"denah tidak bisa dibangun: {type(e).__name__} {e}. Periksa bentuk tiap benda dan titik terhadap contoh") from None
    return new["id"], new, summary


def _free_name(name: str, kind: str) -> None:
    if name in assets.ids("gesture") or name in assets.ids("module"):
        raise ValueError(f'name: "{name}" sudah dipakai. Pakai nama lain')


def accept_gesture(R: dict, answer: str) -> tuple[str, dict, str]:
    d = extract_json(answer)
    name, steps = str(d.get("name") or ""), d.get("steps") or []
    _free_name(name, "gesture")
    if isinstance(steps, list) and all(isinstance(x, dict) for x in steps):
        total = sum(x.get("duration", 0.45) for x in steps if isinstance(x.get("duration", 0.45), (int, float)))
        if len(steps) < 2 or not 0.5 <= total <= 6:
            raise ValueError(f"steps: {len(steps)} langkah, {total:.1f} detik. Isi minimal 2 langkah, total 1 sampai 4 detik")
    else:
        raise ValueError("steps: harus daftar langkah")
    modules.create_gesture(name, steps, str(d.get("purpose") or "")[:200])
    return name, d, str(d.get("summary") or "")


def accept_module(R: dict, answer: str) -> tuple[str, dict, str]:
    m = re.findall(r"```(?:js|javascript)\s*\n(.*?)```", answer, re.S)
    if not m:
        raise ValueError("tulis kodenya di dalam blok ```js")
    d = extract_json(re.sub(r"```(?:js|javascript)\s*\n.*?```", "", answer, flags=re.S))
    name = str(d.get("name") or "")
    _free_name(name, "module")
    modules.create_module(name, m[-1], {k: d[k] for k in modules.MANIFEST if k in d})
    return name, d, str(d.get("summary") or "")


ACCEPT = {"character": accept_character, "set": accept_set, "gesture": accept_gesture, "module": accept_module}


# ------------------------------------------------------------- the job's side
class Job:
    def __init__(self, id_: str):
        self.id, self.d, self.lock = id_, _folder(id_), threading.Lock()
        self.R = _json(self.d / "request.json")
        self.S = {"status": "queued", "cost": 0.0, "cost_known": True, "round": 0}

    def save(self, **k) -> None:
        with self.lock:
            self.S.update(k)
            write(self.d / "state.json", self.S)

    def stage(self, name: str) -> None:
        self._remember()
        self.save(status="running", stage=name, stage_at=time.time())

    def _remember(self) -> None:
        """How long each stage usually takes on this computer, for an honest estimate."""
        if self.S.get("stage") and self.S.get("stage_at"):
            if time.time() - self.S["stage_at"] < 2:
                return  # skipped, for example a design that was already there
            f, k = jobs_folder() / "usual.json", f'{self.R["kind"]}-{self.S["stage"]}'
            U, s = _json(f), time.time() - self.S["stage_at"]
            U[k] = round(s if k not in U else (U[k] + s) / 2)
            write(f, U)

    def watch(self) -> None:
        """Heartbeat and cancel. Works after the app was restarted, because it needs no process handle."""
        def run():
            while True:
                (self.d / "alive").touch()
                if (self.d / "cancel").is_file():
                    self.save(status="canceled")
                    self.clean()
                    (self.d / "alive").unlink(missing_ok=True)
                    if os.name == "nt":
                        subprocess.run(["taskkill", "/T", "/F", "/PID", str(os.getpid())], capture_output=True)
                    else:
                        import signal
                        if os.getpgrp() == os.getpid():
                            os.killpg(os.getpid(), signal.SIGKILL)  # own group: Blender and the drawing browser too
                    os._exit(1)
                time.sleep(1)
        threading.Thread(target=run, daemon=True).start()

    def clean(self) -> None:
        shutil.rmtree(self.d / "set", ignore_errors=True)

    def wait_for_turn(self) -> None:
        """Older jobs go first. Sets wait only for sets: a bake takes minutes, and a quick gesture need not wait for it."""
        self.save(status="queued")
        mine = self.R["kind"] == "set"
        while any(x.name < self.id and ID.fullmatch(x.name) and _is_alive(x) and (_json(x / "request.json").get("kind") == "set") == mine and _json(x / "state.json").get("status", "queued") in ("queued", "running") for x in jobs_folder().iterdir() if x.is_dir()):
            time.sleep(1)

    def ask(self, messages: list) -> str:
        """One call that cannot pass the owner's limit: the answer length is what the remaining money can pay."""
        price, left = llm.PRICES.get(llm.model()), self.R["limit"] - self.S["cost"]
        size = MAX_TOKENS
        if price:
            size = min(size, int((left - sum(len(m["content"]) for m in messages) / 3 * price[0] / 1e6) / price[1] * 1e6))
            if size < MIN_TOKENS:
                raise JobError(f"Batas biaya Rp{self.R['limit']:,} tercapai sebelum hasilnya jadi.".replace(",", ".") + " Coba kalimat yang lebih sederhana, atau naikkan batasnya di Mode lengkap.")
        m, u = llm.call(messages, max=size)
        self.save(cost=round(self.S["cost"] + (u["rupiah"] or 0), 2), cost_known=self.S["cost_known"] and u["rupiah"] is not None)
        if u["stop_reason"] == "length":
            raise ValueError("jawaban terpotong. Pikirkan lebih singkat, lalu kirim langsung blok jawabannya")
        return m.get("content") or ""

    def design(self) -> tuple[str, dict]:
        """Ask, check, and send the errors back, for a few rounds."""
        kind, first = self.R["kind"], prompt(self.R)
        messages, answer = first, ""
        for n in range(1, ROUNDS + 1):
            self.save(round=n)
            try:
                answer = ""
                answer = self.ask(messages)
                id_, content, summary = ACCEPT[kind](self.R, answer)
                self.save(summary=" ".join(summary.split())[:300], technical="")
                return id_, content
            except ValueError as e:
                print(f"putaran {n}: {e}", flush=True)
                self.save(technical=str(e)[:1200])
                # only the last answer is kept, so later rounds do not cost more and more
                messages = [*first, *([{"role": "assistant", "content": answer}] if answer else []), {"role": "user", "content": f"Belum bisa dipakai:\n{str(e)[:2500]}\n\nPerbaiki semuanya dan kirim ulang seluruh jawabannya dalam bentuk yang sama."}]
        raise JobError(f"Sudah {ROUNDS} kali dicoba, tetapi {NAMES[kind]}nya belum lolos pemeriksaan. Coba kalimat yang lebih sederhana, atau mulai dari yang sudah ada.")

    def bake(self, layout: dict) -> str:
        """Build beside the library first; the folder moves in only when it is complete."""
        from .factory.set import build
        place = ROOT / "set" / layout["id"]
        if place.exists():  # taken while this job was waiting
            layout = {**layout, "id": f'{layout["id"].split("@")[0]}@{_next_version("set", layout["id"])}'}
            place = ROOT / "set" / layout["id"]
        work = self.d / "set"
        shutil.rmtree(work, ignore_errors=True)
        gpu = bool(shutil.which("nvidia-smi"))
        try:
            h = build(layout, samples=256 if gpu else 24, target_dir=work)
        except (ValueError, RuntimeError, OSError) as e:
            self.save(technical=str(e)[:1200])
            raise JobError("Ruangannya sudah dirancang, tetapi Blender gagal membangunnya. Tekan Coba lagi; rancangannya dipakai lagi tanpa biaya.") from None
        finally_ = {k: h.get(k) for k in ("triangle", "size_mb", "device", "denoise")}
        print(json.dumps(finally_, ensure_ascii=False), flush=True)
        shutil.move(str(work), str(place))
        return layout["id"]

    def run(self) -> None:
        self.watch()
        kind = self.R["kind"]
        try:
            self.wait_for_turn()
            self.stage("design")
            if kind == "extra":
                n = 1
                used = {x.split("@")[0] for x in [*assets.ids("character"), *(t["key"].split("/")[1] for t in assets.trash())]}
                while f"figuran{n}" in used:
                    n += 1
                k = characters.extra_character(n)
                characters.save(k)
                id_, kind = k["id"], "character"
            elif kind == "set" and (self.d / "design.json").is_file():
                content = _json(self.d / "design.json")
                id_, self.R["sentence"] = content["id"], self.R["sentence"]
            else:
                id_, content = self.design()
                if kind == "set":
                    write(self.d / "design.json", content)
            if kind == "set":
                self.stage("bake")
                id_ = self.bake(content)
            key = f"{kind}/{id_}"
            assets.record_origin(key, {"sentence": self.R["sentence"], "from": self.R.get("base", ""), "cost": self.S["cost"], "summary": self.S.get("summary", ""), "at": round(time.time())})
            if self.R.get("world") and kind in ("character", "set"):
                from . import world
                world.add_asset(self.R["world"], kind, id_)
            self.stage("draw")
            errors = asset_pictures.draw([(kind, id_, v) for v in asset_pictures.views(kind, id_)])
            if errors:
                print(json.dumps(errors, ensure_ascii=False), flush=True)  # the library tries again by itself
            self._remember()
            self.save(status="done", result=key)
        except (JobError, RuntimeError) as e:
            self.save(status="failed", error=str(e) if isinstance(e, JobError) else _plain(str(e)))
        except Exception as e:  # noqa: BLE001  the owner must see an end, never an endless progress bar
            import traceback
            traceback.print_exc()
            self.save(status="failed", error="Ada yang rusak di dalam studio. Tekan Coba lagi; bila terulang, kirim berkas log di Mode lengkap ke pembuatnya.", technical=f"{type(e).__name__}: {e}"[:600] + f"\nLog: out/asset-jobs/{self.id}/log.txt")
        finally:
            self.clean()
            (self.d / "alive").unlink(missing_ok=True)


def _plain(t: str) -> str:
    """Errors of the LLM caller, with the next step."""
    t = t[:1].upper() + t[1:]
    if "ditolak penyedia" in t:
        return t + "."
    if "saldo" in t.lower():
        return "Saldo LLM habis. Isi saldo di penyedianya, lalu tekan Coba lagi."
    if "tidak bisa dihubungi" in t:
        return "LLM tidak bisa dihubungi. Periksa internet, lalu tekan Coba lagi."
    return t.rstrip(".") + ". Setelah dibetulkan, tekan Coba lagi."


if __name__ == "__main__":
    Job(sys.argv[1]).run()
