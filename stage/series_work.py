"""Model work and the episode queue of the series studio (SPEC-019).

  python -m stage.series_work bible|episodes <series> <run>     one proposal job, started by the app; its state is in out/series/<id>.json
The queue has no process of its own: the app looks at it every few seconds, so it continues after a restart.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import uuid

from . import assets, agent, llm, review, series, tools, video, world
from .environment import ROOT, require

ACTIVE = ("running", "waiting")
JOB_LIMIT = 500  # rupiah for one proposal, including its corrections
ATTEMPTS = 3
VIDEO_LIMIT = 3000
STOPPED_AFTER = 12  # seconds without an agent before the queue calls a video stopped; approvals start the next agent within a second
CONFLICTS = {
    "salah paham": "dua orang membicarakan dua hal berbeda dan masing-masing yakin sedang membahas hal yang sama",
    "bohong membesar": "satu kebohongan kecil harus dijaga dengan kebohongan berikutnya",
    "gengsi": "orang yang sok tahu atau sok berani diberi persis apa yang ia pamerkan",
    "senjata makan tuan": "akal licik seseorang menghukum dirinya sendiri",
    "janji bertabrakan": "seseorang menjanjikan hal yang sama kepada dua orang",
    "rahasia hampir bocor": "yang disembunyikan terus disentuh orang lain tanpa sadar",
    "tolong yang merepotkan": "bantuan yang tulus membuat masalahnya makin parah",
    "aturan dibalik": "orang yang membuat aturan terkena aturannya sendiri",
}

BIBLE = """Kamu kepala penulis serial video motion pendek Indonesia. Bentuknya bebas: cerita bertokoh, narasi, penjelasan, teks bergerak, tanpa kata, atau campuran. Permintaan pemilik selalu menang atas petunjuk di bawah. Dari permintaan pemilik, susun dunia kecil yang cukup untuk puluhan episode lepas, masing-masing sekitar {seconds} detik.

- Tokoh dan tempat HANYA dari daftar di bawah, id ditulis persis. Untuk cerita bertokoh biasanya 2 sampai 5 tokoh yang keinginannya saling bertabrakan, dan 1 sampai 3 tempat. Bila bentuknya tidak butuh tokoh atau tempat, isi [] dan jangan memaksakannya; tempat kosong bernama blank@1.
- "role": kedudukannya di seri ini, paling banyak 6 kata. "want": satu hal nyata yang selalu ia kejar, bukan sifat. "secret": rahasia atau kebiasaan aneh yang bisa memicu cerita. Selaras dengan sifat di kartunya.
- "rules": 3 sampai 5 kebiasaan dunia ini yang tetap di semua episode, misalnya siapa tidak pernah melakukan apa. Tiap aturan harus bisa dilihat atau didengar di layar.
- "running_jokes": 1 sampai 3 kejadian yang bisa muncul lagi dengan bentuk berbeda.
- "theme": 2 atau 3 kalimat seperti bercerita ke teman: bentuknya apa, siapa atau apa yang ditonton, dan apa yang terus muncul. Bukan kalimat iklan.
- "tone": satu kalimat pendek.
- Benda yang sudah ada: {props}. Benda lain bisa digambar.
- Bahasa Indonesia sehari-hari yang dipahami anak SMP. Tiap isian paling banyak 25 kata, kecuali theme.

Tokoh:
{cast}
Tempat:
{places}

Jawab hanya JSON:
{{"title": "2 sampai 5 kata", "theme": "...", "tone": "...", "cast": [{{"card": "id@versi", "role": "...", "want": "...", "secret": "..."}}], "places": [{{"set": "id@versi", "note": "dipakai untuk apa"}}], "rules": ["..."], "running_jokes": ["..."]}}"""
IDEAS = """Kamu penulis serial video motion pendek Indonesia. Buat {count} ide episode baru untuk seri di bawah. Tiap episode sekitar {seconds} detik dan berdiri sendiri.

Cara kerja: temukan dulu akhirnya, yaitu satu hal yang membuat penonton melihat ulang semua yang tadi terjadi. Baru susun mundur.
- "idea": 2 sampai 4 kalimat biasa, 25 sampai 75 kata. Cerita bertokoh: siapa mau apa dan kenapa sekarang, apa yang membuatnya makin parah, dan bagaimana akhirnya. Bentuk lain: apa yang ditunjukkan dari awal sampai akhir. Tulis akhirnya dengan jelas.
- Masalah lahir dari keinginan atau rahasia tokoh seri ini, bukan kebetulan.
- Cerita bertokoh paling jelas dengan 2 atau 3 tokoh dan satu atau dua tempat. Hanya id dari seri ini; episode tanpa tokoh atau tempat mengisi [].
- "conflict": dari daftar ini, atau sebutan pendekmu sendiri untuk penggerak episodenya: {conflicts}. Tiap ide memakai conflict yang berbeda, dan juga benda, keinginan, dan akhir yang berbeda.
- Yang kalah dan yang menang bergantian orangnya, dan cara berakhirnya tidak seragam. Jangan membuka kalimat terakhir semua ide dengan kata yang sama.
- Aturan seri tidak boleh dilanggar. Lelucon berulang boleh dipakai di paling banyak separuh ide, dengan bentuk baru.
- Semuanya harus bisa dilihat atau didengar. Benda yang sudah ada: {props}. Benda lain bisa digambar.
- Jangan mengulang masalah, benda utama, atau akhir dari episode yang sudah ada maupun yang ditolak pemilik.
{hint}
Seri:
{bible}

Episode yang sudah ada:
{existing}

Ditolak pemilik:
{rejected}

Jawab hanya JSON:
{{"episodes": [{{"title": "2 sampai 5 kata", "idea": "...", "conflict": "...", "characters": ["id@versi"], "places": ["id@versi"]}}]}}"""
SUMMARY = """Ringkas satu episode untuk penulis episode berikutnya. Hanya yang benar-benar terjadi di naskah; jangan menambah atau menafsirkan. Bahasa Indonesia biasa.
- "happened": 1 sampai 3 kalimat: masalahnya, cara yang dicoba, dan akhirnya.
- "changed": apa yang sekarang berbeda untuk episode berikutnya (utang, janji, rahasia yang terbuka, hubungan). Kosong bila tidak ada.
- "jokes": lelucon berulang dari daftar seri yang dipakai, atau lelucon baru yang layak diulang. Kosong bila tidak ada.
Jawab hanya JSON: {"happened": "...", "changed": "...", "jokes": "..."}"""


# ------------------------------------------------------------- asking the model
def parse(s: str) -> dict:
    m = re.findall(r"```(?:json)?\s*\n(.*?)```", s or "", re.S)
    t = m[-1] if m else (s or "")[(s or "").find("{"): (s or "").rfind("}") + 1]
    try:
        d = json.loads(t)
    except json.JSONDecodeError as e:
        raise ValueError(f"JSON rusak di baris {e.lineno}: {e.msg}. Di sekitar: {t[max(0, e.pos - 40):e.pos + 20]!r}") from None
    if not isinstance(d, dict):
        raise ValueError("jawaban harus satu objek JSON")
    return d


def priced() -> bool:
    """False when the price of the chosen model is unknown, so a cost limit cannot be kept."""
    return llm.model() in llm.PRICES


def _add_cost(id_: str, usage: dict) -> float:
    with series.work(id_) as W:
        W["spent"] = round(W.get("spent", 0) + (usage.get("rupiah") or 0), 2)
        if usage.get("rupiah") is None:
            W["unpriced"] = True
    return usage.get("rupiah") or 0


def _materials(D: dict) -> str:
    return "\n".join(f"- {k}: " + "; ".join(f"{v}" for v in x.values() if v and v is not True) for k, x in D.items())


def current_cards() -> dict:
    """One card per person: a model should not cast three versions of the same Ayu."""
    newest, C = {}, assets.offered("characters", series.cards())  # without what the owner hid or has not approved
    for k, v in C.items():
        who = (v["name"], v["role"])
        if who not in newest or int(k.split("@")[1]) > int(newest[who].split("@")[1]):
            newest[who] = k
    return {k: v for k, v in C.items() if k in newest.values()}


def check_proposal(d: dict) -> dict:
    """A proposed bible must be complete, unlike what the owner saves."""
    d = {k: d.get(k, [] if k in ("cast", "places", "rules", "running_jokes") else "") for k in ("title", "theme", "tone", "cast", "places", "rules", "running_jokes")}
    clean = series.check_bible(d)
    errors = [f"{k}: belum diisi" for k in ("theme", "tone") if not clean[k]]
    errors += [f"{k}: isi {a} sampai {b}, sekarang {len(clean[k])}" for k, a, b in (("cast", 0, 8), ("places", 0, 6), ("rules", 1, 8)) if not a <= len(clean[k]) <= b]
    errors += [f"cast[{i}].{k}: belum diisi" for i, t in enumerate(clean["cast"]) for k in ("role",) if not t[k]]
    if errors:
        raise ValueError("\n".join(errors))
    return clean


COMMON = set("yang dan untuk dengan dari pada karena tetapi jadi akan sudah belum tidak bukan ternyata akhirnya lalu agar supaya saat sampai seorang sebuah harus ingin mau bisa malah justru semua orang mereka dirinya sendiri padahal sambil setelah sebelum kepada oleh juga masih hanya lagi".split())


def _keywords(text: str, names: set) -> set:
    return {w for w in re.findall(r"[a-z]{4,}", text.lower()) if w not in COMMON and w not in names}


def similar(a: str, b: str, names: set = frozenset()) -> bool:
    x, y = _keywords(a, names), _keywords(b, names)
    return min(len(x), len(y)) >= 4 and len(x & y) / len(x | y) >= 0.4


def check_ideas(d: dict, S: dict, count: int, old: list[dict], rejected: list[dict] = ()) -> tuple[list[dict], list[str]]:
    """The ideas that can be used, and what is wrong with the rest."""
    L, good, errors = d.get("episodes"), [], []
    if not isinstance(L, list):
        return [], ['"episodes" harus berupa daftar']
    C, P = series.cards(), series.sets()
    cast, places = {t["card"] for t in S["cast"]} or set(C), {t["set"] for t in S["places"]} or set(P)
    names = {w for k in cast for w in re.findall(r"[a-z]{4,}", C.get(k, {}).get("name", "").lower())}
    for i, x in enumerate(L[:count]):
        try:
            if not isinstance(x, dict):
                raise ValueError("harus berupa objek")
            title, idea = series._text(x.get("title"), 80, "title"), series._text(x.get("idea"), 1200, "idea")
            if not title or len(idea.split()) < 12:
                raise ValueError("title dan idea wajib; idea minimal dua kalimat dengan akhir yang jelas")
            T, Q = [str(k) for k in x.get("characters") or []], [str(k) for k in x.get("places") or []]
            if set(T) - cast:
                raise ValueError(f'characters: {", ".join(sorted(set(T) - cast))} bukan tokoh seri ini. Pilih: {", ".join(sorted(cast))}')
            if set(Q) - places - {"blank@1"}:
                raise ValueError(f'places: {", ".join(sorted(set(Q) - places))} bukan tempat seri ini. Pilih: {", ".join(sorted(places))}')
            conflict = str(x.get("conflict") or "").strip().lower()
            if not conflict or len(conflict) > 40:
                raise ValueError(f'conflict: isi penggerak episodenya, paling panjang 40 huruf, misalnya {", ".join(CONFLICTS)}')
            if count <= len(CONFLICTS) and conflict in {g["conflict"] for g in good}:
                raise ValueError(f'conflict "{conflict}" sudah dipakai ide lain. Pakai yang berbeda')
            for o in [*old, *rejected, *good]:
                if title.lower() == (o.get("title") or "").lower() or similar(f"{title} {idea}", f"{o.get('title', '')} {o.get('idea', '')}", names):
                    raise ValueError(f'terlalu mirip dengan "{o.get("title")}". Ganti masalah, benda, dan akhirnya')
            good.append({"title": title, "idea": idea, "conflict": conflict, "characters": list(dict.fromkeys(T)), "places": list(dict.fromkeys(Q))})
        except ValueError as e:
            errors.append(f"episodes[{i}]: {e}")
    if len(L) < count:
        errors.append(f"baru {len(L)} ide, yang diminta {count}")
    return good, errors


def _told(S: dict) -> list[dict]:
    """Episodes with what really happened when it is known, otherwise the plan."""
    return [{"title": e["title"], "idea": " ".join((s := series.summary_of(e) or {}).get(k, "") for k in ("happened", "changed")).strip() or e["idea"]} for e in S["episodes"]]


# ------------------------------------------------------------- proposal jobs
def _is_running(J: dict | None) -> bool:
    if not J or J.get("status") != "running":
        return False
    return tools._alive(J["pid"]) if J.get("pid") else time.time() - J.get("start", 0) < 15


def job_view(J: dict | None) -> dict | None:
    if not J or J.get("status") in (None, "closed"):
        return None
    view = {k: J.get(k) for k in ("status", "activity", "error", "rupiah", "limit", "proposal", "count", "by")}
    if J["status"] == "running":
        if not _is_running(J):
            return {**view, "status": "failed", "error": "Terputus sebelum selesai. Coba lagi"}
        view["seconds"] = round(time.time() - J["start"])
    return view


def launch(id_: str, kind: str, count=None, hint=None) -> dict:
    """Ask the model in a process of its own, so closing the page or the app does not lose the answer."""
    if not llm.is_ready():
        raise ValueError("kunci LLM belum diisi. Buka Pengaturan")
    hint, run_id = series._text(hint, 500, "arah"), uuid.uuid4().hex[:12]
    try:
        count = max(1, min(8, int(count or 5)))
    except (TypeError, ValueError):
        count = 5
    S = series.read(id_)
    if kind == "bible" and not (hint or S["theme"] or S["title"]):
        raise ValueError("tulis dulu serinya tentang apa")
    if kind == "episodes" and not (S["theme"] or S["cast"]):
        raise ValueError("isi dulu tema atau tokoh serinya, supaya idenya punya pegangan")
    with series.work(id_) as W:
        if _is_running(W.get(kind)):
            raise ValueError("usulan sebelumnya masih dikerjakan")
        _remember_rejected(W, kind)
        W[kind] = {"run": run_id, "status": "running", "start": time.time(), "activity": "Membaca isi seri", "rupiah": 0, "limit": JOB_LIMIT, "count": count, "hint": hint}
    try:
        pid = _spawn(kind, id_, run_id)
    except OSError:
        with series.work(id_) as W:
            W[kind].update(status="failed", error="Pekerjaannya tidak bisa dimulai di komputer ini")
        raise RuntimeError("pekerjaannya tidak bisa dimulai") from None
    with series.work(id_) as W:
        if (W.get(kind) or {}).get("run") == run_id:
            W[kind]["pid"] = pid
    return {"ok": True}


def _spawn(kind: str, id_: str, run_id: str) -> int:
    series.WORK.mkdir(parents=True, exist_ok=True)
    with (series.WORK / f"{id_}-{kind}.log").open("w", encoding="utf8") as f:
        p = subprocess.Popen([sys.executable, "-m", "stage.series_work", kind, id_, run_id], stdout=f, stderr=subprocess.STDOUT, cwd=ROOT, start_new_session=os.name != "nt", env={**os.environ, "PYTHONIOENCODING": "utf8", **world.scoped(series.read(id_).get("world"))})
    tools._CHILDREN[p.pid] = p
    return p.pid


def run(kind: str, id_: str, run_id: str) -> None:
    """The job itself: ask, check, send the mistakes back. Cancelling takes effect after the request that is under way, so its cost is still counted."""
    def mark(**k) -> bool:
        with series.work(id_) as W:
            J = W.get(kind) or {}
            if J.get("run") != run_id or J.get("status") != "running":
                return False
            J.update(k)
        return True
    S, W = series.read(id_), series.read_work(id_)
    J = W.get(kind) or {}
    try:
        props, seconds = ", ".join(tools.library()["props"]), S["defaults"]["duration"]
        if kind == "bible":
            known = {k: S[k] for k in ("title", "theme", "tone", "cast", "places", "rules", "running_jokes") if S[k]}
            system = BIBLE.format(seconds=seconds, props=props, cast=_materials(current_cards()), places=_materials(assets.offered("set", series.sets())))
            request = f"Permintaan pemilik: {J.get('hint') or S['theme'] or S['title']}\n\nYang sudah ditulis pemilik (hormati dan lengkapi, jangan dibuang): {json.dumps(known, ensure_ascii=False)}"
        else:
            old, rejected = _told(S), W.get("rejected") or []
            C, P = series.cards(), series.sets()
            bible = {**{k: S[k] for k in ("title", "theme", "tone", "rules", "running_jokes")}, "cast": [{**t, "name": C.get(t["card"], {}).get("name"), "traits": C.get(t["card"], {}).get("traits")} for t in S["cast"]] or current_cards(), "places": [{**t, "name": P.get(t["set"], {}).get("name")} for t in S["places"]] or series.sets()}
            listing = lambda L, n: "\n".join(f"- {o.get('title')}: {series._cut(o.get('idea') or '', n)}" for o in L) or "(belum ada)"  # noqa: E731
            system = IDEAS.format(count=J["count"], seconds=seconds, conflicts="; ".join(f"{k} ({v})" for k, v in CONFLICTS.items()), props=props, hint=f"- Arah dari pemilik, utamakan ini: {J['hint']}\n" if J.get("hint") else "",
                                  bible=json.dumps(bible, ensure_ascii=False, indent=1), existing=listing(old[-40:], 260), rejected=listing(rejected[-20:], 120))
            request = f"Buat {J['count']} ide."
        if voice := world.briefing(S.get("world"), already=False):
            system += f"\n\nSeri ini bagian dari dunia kanal pemilik; ikuti suaranya.\n{voice}"
        messages, spent, problem = [{"role": "system", "content": system}, {"role": "user", "content": request}], 0.0, ""
        for attempt in range(1, ATTEMPTS + 1):
            if spent >= JOB_LIMIT:
                mark(status="failed", error=f"Batas biaya Rp{JOB_LIMIT} tercapai")
                return
            if not mark(activity=("Menyusun dunia serinya" if kind == "bible" else f"Memikirkan {J['count']} episode") if attempt == 1 else f"Memperbaiki usulan, percobaan ke-{attempt}"):
                return
            m, usage = llm.call(messages, max=16000)
            spent += _add_cost(id_, usage)
            if not mark(rupiah=round(spent, 2), activity="Memeriksa usulan"):
                return
            good = []
            try:
                if usage.get("stop_reason") == "length":
                    raise ValueError("jawaban terpotong. Pikirkan lebih singkat, lalu kirim JSON lengkap")
                d = parse(m.get("content") or "")
                if kind == "bible":
                    proposal = check_proposal(d)
                else:
                    good, errors = check_ideas(d, S, J["count"], old, rejected)
                    if errors and not (attempt == ATTEMPTS and good):  # the last round keeps what is usable
                        raise ValueError("\n".join(errors[:10]))
                    proposal = [{"id": f"u{i}", **x} for i, x in enumerate(good, 1)]
                mark(status="ready", proposal=proposal, activity="")
                return
            except ValueError as e:
                problem = str(e)
                messages += [{"role": "assistant", "content": m.get("content") or "(kosong)"}, {"role": "user", "content": f"Belum bisa dipakai:\n{problem[:2500]}\n\nPerbaiki itu saja, lalu kirim ulang seluruh JSON."}]
        mark(status="failed", error=f"Tiga kali dicoba, hasilnya belum bisa dipakai: {problem[:300]}")
    except RuntimeError as e:  # messages of the LLM caller, already free of secrets
        mark(status="failed", error=str(e)[:300])
    except Exception as e:
        mark(status="failed", error=f"Berhenti karena kesalahan di aplikasi ({type(e).__name__})")
        raise


def _remember_rejected(W: dict, kind: str, kept: set = frozenset()) -> None:
    """Ideas the owner did not want are remembered so they do not come back."""
    J = W.get(kind) or {}
    if kind == "episodes" and J.get("status") == "ready":
        W["rejected"] = ((W.get("rejected") or []) + [{"title": x["title"], "idea": x["idea"]} for x in J.get("proposal") or [] if x["id"] not in kept])[-40:]


def cancel(id_: str, kind: str) -> dict:
    """Stop a running job, or put a finished proposal away."""
    with series.work(id_) as W:
        _remember_rejected(W, kind)
        if W.get(kind):
            W[kind] = {"status": "closed"}
    return {"ok": True}


def accept(id_: str, kind: str, keep) -> dict:
    """Bible: keep names the parts to take. Episodes: keep holds the chosen ideas, possibly reworded by the owner."""
    J = series.read_work(id_).get(kind) or {}
    if J.get("status") != "ready":
        raise ValueError("usulannya sudah tidak ada")
    if not isinstance(keep, list) or not keep:
        raise ValueError("pilih dulu yang mau dipakai")
    if kind == "bible":
        parts = {k: v for k, v in J["proposal"].items() if k in keep}
        if parts:
            series.save_bible(id_, parts)
        chosen = None
    else:
        offered = {x["id"]: x for x in J["proposal"]}
        chosen = [x for x in keep if isinstance(x, dict) and x.get("id") in offered]
        if not chosen:
            raise ValueError("pilih dulu yang mau dipakai")
        new = [{"title": series._text(x.get("title"), 80, "judul") or offered[x["id"]]["title"], "idea": series._text(x.get("idea"), 2000, "ide") or offered[x["id"]]["idea"]} for x in chosen]
        with series.edit(id_) as S:
            for x in new:
                series._append(S, **x)
    with series.work(id_) as W:
        if (W.get(kind) or {}).get("run") == J.get("run"):
            _remember_rejected(W, kind, {x["id"] for x in chosen or []})
            W[kind] = {"status": "closed"}
    return {"ok": True, "added": len(chosen or [])}


def from_agent(kind: str, content: dict) -> dict:
    """An outside agent (MCP) proposes; the owner still picks on the series page."""
    if not isinstance(content, dict):
        raise ValueError("isi harus berupa objek JSON")
    id_ = str(content.get("series") or "")
    if id_ or kind == "episodes":
        if id_ not in series.ids():
            raise ValueError(f'series: "{id_[:60]}" tidak ada. ' + tools.choices(id_, series.ids()))
    if kind == "series":
        proposal = check_proposal(content)
        id_ = id_ or series.create({"title": proposal["title"], "theme": proposal["theme"]})["id"]
    else:
        S, old = series.read(id_), None
        old = _told(S)
        L = content.get("episodes")
        if not isinstance(L, list) or not 1 <= len(L) <= 8:
            raise ValueError("episodes: isi daftar berisi 1 sampai 8 ide")
        good, errors = check_ideas(content, S, len(L), old, series.read_work(id_).get("rejected") or [])
        if errors:
            raise ValueError("Ide belum bisa dipakai:\n- " + "\n- ".join(errors))
        proposal = [{"id": f"u{i}", **x} for i, x in enumerate(good, 1)]
    key = "bible" if kind == "series" else "episodes"
    with series.work(id_) as W:
        if _is_running(W.get(key)) or (W.get(key) or {}).get("status") == "ready":
            raise ValueError("masih ada usulan yang menunggu dipilih pemilik. Berhenti dan minta pemilik membukanya dulu")
        W[key] = {"run": uuid.uuid4().hex[:12], "status": "ready", "proposal": proposal, "rupiah": 0, "by": "agent"}
    return {"series": id_, "proposed": len(proposal) if kind == "episodes" else "bible"}


# ------------------------------------------------------------- the queue: one episode after another
def _spent(q: dict, S: dict) -> float:
    """What the queue's videos cost since each of them joined it."""
    base = q.get("base") or {}
    return sum(max(0, agent.spending(e["video"]) - base.get(e["id"], 0)) for e in S["episodes"] if e["id"] in q["episodes"] and e.get("video"))


def queue_view(S: dict, W: dict, L: list[dict]) -> dict | None:
    q = W.get("queue")
    if not q or q.get("status") == "closed":
        return None
    shown = {e["id"]: e for e in L}
    return {**{k: q.get(k) for k in ("status", "note", "limit", "current")}, "episodes": [i for i in q["episodes"] if i in shown], "left": [i for i in q["episodes"] if i in shown and shown[i]["status"] != "jadi"], "spent": round(_spent(q, S))}


def _limit(value) -> int:
    try:
        n = int(value)
    except (TypeError, ValueError):
        raise ValueError("isi batas biayanya dengan angka rupiah") from None
    if not 100 <= n <= 1_000_000:
        raise ValueError("batas biaya harus antara Rp100 dan Rp1.000.000")
    return n


def _raise_video_limit(v: str, room: float) -> None:
    f = video.folder(v) / "notes.json"
    C = json.loads(f.read_text("utf8")) if f.is_file() else {"request": "", "attempts": {}}
    video.write(f, {**C, "rupiah_limit": round(agent.spending(v) + min(VIDEO_LIMIT, room))})


def control_queue(id_: str, j: dict) -> dict:
    from . import app
    action = j.get("action")
    if action == "start":
        if not llm.is_ready():
            raise ValueError("kunci LLM belum diisi. Buka Pengaturan")
        S, limit = series.read(id_), _limit(j.get("limit"))
        wanted = {str(x) for x in j.get("episodes") or []} if isinstance(j.get("episodes"), list) else set()
        L = [e["id"] for e in S["episodes"] if e["id"] in wanted and not e.get("video")]  # always in series order
        if not L:
            raise ValueError("pilih minimal satu episode yang belum dibuat")
        with series.work(id_) as W:
            if (W.get("queue") or {}).get("status") in ACTIVE:
                raise ValueError("antrean sebelumnya masih berjalan")
            W["queue"] = {"status": "running", "episodes": L, "limit": limit, "note": "", "current": "", "base": {}, "start": time.time()}
        ensure_runner()
        return {"ok": True}
    with series.work(id_) as W:
        q = W.get("queue") or {}
        if not q or q.get("status") == "closed":
            raise ValueError("tidak ada antrean")
        if action == "stop":
            q.update(status="stopped", note="Kamu menghentikannya")
        elif action == "close":
            if q["status"] in ACTIVE:
                raise ValueError("hentikan antreannya dulu")
            W["queue"] = {"status": "closed"}
        elif action != "resume":
            raise ValueError("perintah antrean tidak dikenal")
    if action == "stop":
        e = next((e for e in series.read(id_)["episodes"] if e["id"] == q.get("current") and e.get("video")), None)
        if e and app._job(e["video"]).get("what") == "agent":  # a final render costs nothing and was already approved
            app._stop(e["video"])
    if action == "resume":
        if q["status"] in ACTIVE:
            raise ValueError("antreannya sudah berjalan")
        S = series.read(id_)
        limit = _limit(j.get("limit") or q["limit"])
        room = limit - _spent(q, S)
        if room <= 0:
            raise ValueError("batas itu sudah terpakai. Naikkan batas biayanya")
        e = next((e for e in S["episodes"] if e["id"] == q.get("current") and e.get("video") and video.folder(e["video"]).is_dir()), None)
        if e and (s := app.summary(e["video"]))["status"] == "berhenti":
            _raise_video_limit(e["video"], room)
            app.control_agent(e["video"], {"action": "final" if s["words"].startswith("Draf disetujui") else "start"})
        with series.work(id_) as W:
            W["queue"].update(status="running", limit=limit, note="", idle=0)
        ensure_runner()
    return {"ok": True}


def tick(id_: str) -> None:
    """Look at the queue once and take at most one step."""
    from . import app
    q = series.read_work(id_).get("queue") or {}
    if q.get("status") not in ACTIVE:
        return

    def mark(**k):
        with series.work(id_) as W:
            if (W.get("queue") or {}).get("status") in ACTIVE and W["queue"].get("start") == q.get("start"):  # the owner may just have stopped it
                W["queue"].update(k)
    S = series.read(id_)
    L = {e["id"]: e for e in S["episodes"]}
    for eid in q["episodes"]:
        e = L.get(eid)
        if not e:
            continue  # taken out of the series meanwhile
        room = q["limit"] - _spent(q, S)
        if not e.get("video"):
            if room <= 0:
                return mark(status="limit", note="Batas biaya tercapai", current=eid)
            if _others_working(id_):
                return mark(status="waiting", note="Menunggu antrean seri lain selesai bekerja", current=eid)
            mark(status="running", note="", current=eid, idle=0)
            if (series.read_work(id_).get("queue") or {}).get("status") != "running":
                return
            try:
                series.make_episode(id_, eid, round(min(VIDEO_LIMIT, room)))
            except (ValueError, LookupError, RuntimeError, OSError) as x:
                mark(status="stopped", note=str(x)[:300])
            return
        if not video.folder(e["video"]).is_dir():
            return mark(status="stopped", note="Videonya sudah tidak ada", current=eid)
        s = app.summary(e["video"])
        if s["status"] == "jadi":
            continue
        if s["status"] == "bekerja":
            return mark(status="running", note="", current=eid, idle=0)
        if s["status"] == "menunggu":
            return mark(status="waiting", note=s["words"], current=eid, idle=0)
        if not q.get("idle") or q.get("current") != eid:
            return mark(current=eid, idle=time.time())
        if time.time() - q["idle"] > STOPPED_AFTER:
            error = app.details(e["video"])["error"]
            if "batas biaya" in error:
                return mark(status="limit", note="Batas biaya tercapai")
            return mark(status="stopped", note=error or s["words"])
        return None
    mark(status="done", note="", current="")


def _others_working(id_: str) -> bool:
    """Queues of two series do not run at the same time either."""
    from . import app
    for i in series.ids():
        q = series.read_work(i).get("queue") or {} if i != id_ else {}
        if q.get("status") in ACTIVE and any(e["id"] == q.get("current") and e.get("video") and app._job(e["video"]) for e in series.read(i)["episodes"]):
            return True
    return False


# ------------------------------------------------------------- summaries for the next episodes
def _dialogue(v: str) -> str:
    A = video.load(v)
    return "\n".join([x for s in A["scenes"] for x in ([f"[{s.get('intent', '')}]"] + [f"{b.get('character', '').upper()}: {b['text']}" for b in s["lines"] if b.get("text")])])[:9000]


def summarise(id_: str) -> bool:
    """Write at most one missing summary. True when something was written."""
    from . import app
    S = series.read(id_)
    for e in S["episodes"]:
        old = e.get("summary") or {}
        try:
            if not e.get("video") or old.get("by") == "owner" or not series.story_ready(e["video"]):
                continue
            mark = review.fingerprint(e["video"], "story")
            if old.get("story") == mark and (old.get("by") == "model" or old.get("tried") or not llm.is_ready()):
                continue
            if old and app._job(e["video"]):  # wording may still change while the agent works on the draft
                continue
            new = {**series.derive_summary(e["video"]), "story": mark}
            if llm.is_ready():
                new = {**new, "tried": True, **_ask_summary(id_, S, e)}
        except (ValueError, KeyError, TypeError, OSError):
            continue
        with series.edit(id_) as T:
            now = next((x for x in T["episodes"] if x["id"] == e["id"] and x.get("video") == e["video"]), None)
            if now and (now.get("summary") or {}).get("by") != "owner":  # the owner may have written one meanwhile
                now["summary"] = new
        return True
    return False


def _ask_summary(id_: str, S: dict, e: dict) -> dict:
    try:
        content = f"Lelucon berulang di seri: {json.dumps(S['running_jokes'], ensure_ascii=False)}\n\nJudul: {e['title']}\nNaskah:\n{_dialogue(e['video'])}"
        m, usage = llm.call([{"role": "system", "content": SUMMARY}, {"role": "user", "content": content}], max=5000)
        _add_cost(id_, usage)
        d = parse(m.get("content") or "")
        r = {k: series._cut(" ".join(x) if isinstance(x := d.get(k) or "", list) else str(x), 600) for k in series.SUMMARY}
        return {**r, "by": "model"} if r["happened"] else {}
    except (ValueError, RuntimeError, TypeError):
        return {}  # the derived summary stays


# ------------------------------------------------------------- background threads of the app
_start = threading.Lock()
_runner: threading.Thread | None = None
_painter: threading.Thread | None = None
_cannot_draw: set = set()


def _loop() -> None:
    while True:
        for i in series.ids():
            for step in (tick, summarise):
                try:
                    step(i)
                except Exception as e:  # one broken series must not stop the others
                    print(f"seri {i}: {type(e).__name__}", file=sys.stderr, flush=True)
        time.sleep(3)


def ensure_runner() -> None:
    global _runner
    with _start:
        if not _runner or not _runner.is_alive():
            _runner = threading.Thread(target=_loop, daemon=True)
            _runner.start()


def draw(names: list[str]) -> None:
    """Draw missing portraits and places, one after another. What fails is not tried again until the app restarts; the page shows the name instead."""
    global _painter
    names = [n for n in names if n not in _cannot_draw]
    with _start:
        if names and not (_painter and _painter.is_alive()):
            _painter = threading.Thread(target=_paint, args=(names,), daemon=True)
            _painter.start()


def _paint(names: list[str]) -> None:
    faces = [n for n in names if (ROOT / "characters" / f"{n}.json").is_file()]
    d = series.WORK / "pictures"
    try:
        if faces:
            subprocess.run([require("node"), str(ROOT / "tools/portraits.mjs"), str(d), *faces], capture_output=True, cwd=ROOT, timeout=180)
    except (OSError, RuntimeError, subprocess.SubprocessError):
        pass
    for n in names:
        if n not in faces:
            try:
                _paint_place(n)
            except Exception:  # a picture is never worth an error on the page
                pass
    _cannot_draw.update(n for n in names if not series.picture_file(n).is_file())


def _paint_place(name: str) -> None:
    from PIL import Image
    S = json.loads((ROOT / "set" / name / "set.json").read_text("utf8"))
    d = series.WORK / "pictures" / f"tmp-{name.replace('@', '-')}"
    room = {"id": "photo", "seed": "photo", "start": 0, "until": 1, "style": S.get("style", "utama@1"), "set": name, "mood": "evening", "fps": 30, "size": [1080, 1920], "subtitle": [], "camera": [{"t": 0, "shot": "wide"}], "characters": []}
    video.write(d / "plan.json", {"id": "photo", "fps": 30, "total_duration": 1, "size": [1080, 1920], "rooms": [room]})
    f = video.node(d, "--stills", "0.5")["frame"][0]
    part = series.picture_file(name).with_suffix(".part")
    Image.open(f).convert("RGB").crop((0, 220, 540, 625)).save(part, "JPEG", quality=88)
    os.replace(part, series.picture_file(name))
    shutil.rmtree(d, ignore_errors=True)


if __name__ == "__main__":
    run(*sys.argv[1:4])
