"""Who looks at the pictures (SPEC-024): nobody, a model that reads images, or the owner. Never required."""
import base64
import io
import json
import re
import time

from . import llm, review, video
from .environment import env_key
from .suggest import choices

EYES = {"none": "Tidak ada", "model": "Model AI", "owner": "Pemilik"}
MAX_HOLDS = 3  # how often a draft is held back between two turns of the owner
MAX_LOOKS = 8  # between two turns of the owner
WIDTH, PER_SHEET = 360, 6

ASK = """Kamu menjadi mata bagi pembuat video yang tidak bisa melihat gambar. Gambar yang dikirim adalah frame video tegak, tiap panel berlabel detiknya.
Laporkan hanya yang benar-benar tampak. Cari masalah yang bisa diperbaiki:
- tokoh, benda, atau tulisan terpotong tepi, saling menutupi, atau terlalu kecil
- bentuk yang salah atau tidak dikenali, bagian yang lepas atau melayang
- gambar yang tidak cocok dengan kalimat atau maksud adegannya
- warna yang membuat sesuatu tidak terbaca; bagian kosong berurutan yang lebih tinggi dari sepertiga panel (bingkai dan warna latar dihitung kosong); panel berurutan yang sama persis padahal seharusnya bergerak
Bukan masalah: tulisan muncul kata demi kata mengikuti suara, jadi kalimat yang belum lengkap itu wajar selama kata yang sudah terucap tampak; latar, kerumunan, dan bidikan dekat boleh melewati tepi; tangan yang sesaat melewati tepi saat bergerak itu wajar, kecuali sedang memegang atau menyerahkan benda; tulisan boleh meringkas kalimatnya.
Jangan menilai bagus atau jelek, jangan mengusulkan cerita lain, dan jangan mengarang masalah. Bila panel tidak bermasalah, kosongkan "problem". Sebut letaknya (atas, kiri, tengah) dan perkiraan besarnya.
Jawab JSON saja: {"answer": "jawaban atas pertanyaan, satu dua kalimat", "panels": [{"t": 1.2, "seen": "apa yang tampak, singkat", "problem": "masalah dan letaknya, atau kosong"}]}"""


def default() -> str:
    e = env_key("STAGE_EYES")
    return e if e in EYES else "none"


def vision_model() -> str:
    return env_key("LLM_VISION_MODEL") or llm.model()


def _picture(frames: list[str], times: list[float]) -> str:
    """Frames side by side with their second, as a data URL."""
    from PIL import Image, ImageDraw

    from .factory.textures import font
    G = []
    for f in frames:
        with Image.open(f) as i:
            G.append(i.convert("RGB").resize((WIDTH, round(i.height * WIDTH / i.width))))
    per_row = min(3, len(G))
    L = Image.new("RGB", (per_row * (WIDTH + 8), -(-len(G) // per_row) * (G[0].height + 40)), "#ffffff")
    d = ImageDraw.Draw(L)
    for i, (g, t) in enumerate(zip(G, times)):  # the label sits above the picture, so it never hides anything
        x, y = i % per_row * (WIDTH + 8), i // per_row * (g.height + 40)
        d.text((x + 6, y + 6), f"detik {t:.2f}", font=font(24), fill="#000000")
        L.paste(g, (x, y + 36))
    b = io.BytesIO()
    L.save(b, "JPEG", quality=85)
    return "data:image/jpeg;base64," + base64.b64encode(b.getvalue()).decode()


def _context(R: dict, A: dict, times: list[float]) -> str:
    """What each panel was meant to show. Without this a reader only describes; with it, it can compare."""
    L = []
    for t in times:
        b = max((x for x in R["lines"] if x["start"] <= t + 0.01), key=lambda x: x["start"], default=R["lines"][0] if R["lines"] else None)
        if not b:
            continue
        i = int(re.search(r"\d+", b["at"])[0])
        s = A["scenes"][i]
        words = b.get("words") or []
        said = " ".join(w["text"] for w in words if w.get("start", 0) <= t)
        L.append(f'detik {t:.2f}: {b["character"] or "tanpa suara"}: "{b["text"]}"' + (f' (baru terucap: "{said}")' if words and len([w for w in words if w.get("start", 0) <= t]) < len(words) else "") + (f' (maksud adegan: {s["intent"]})' if s.get("intent") else ""))
    return "\n".join(L)


def _read(content: str) -> dict:
    """The JSON of the reply; a reader that answers in prose is still useful."""
    try:
        d = json.loads(content[content.index("{"):content.rindex("}") + 1])
        P = [p for p in d["panels"] if isinstance(p, dict)]
        return {"answer": str(d.get("answer") or "")[:600], "panels": [{"t": p.get("t"), "seen": str(p.get("seen") or "")[:300], **({"problem": x[:400]} if (x := str(p.get("problem") or "").strip()) and x.lower().strip(" .-") not in ("", "kosong", "tidak ada", "none") else {})} for p in P]}
    except (ValueError, KeyError, TypeError, AttributeError):
        return {"answer": content.strip()[:3000], "panels": []}


def look(id: str, question: str = "", line: str = "", times: list[float] | None = None) -> dict:
    """Lihat hasil gambarnya dan terima laporan tertulis per panel. Tanpa line dan times: seluruh video. line="0.2": enam gambar sepanjang satu baris, untuk memeriksa gerak. question: hal yang kamu ragukan."""
    T = review.read(id)
    eyes = T.get("eyes") or "none"
    if eyes == "owner":
        raise ValueError(f"pemilik yang menjadi matamu. Panggil submit(id='{id}', stage='board', ask=[{{\"line\": \"0.0\", \"question\": \"...\"}}]), lalu berhenti")
    if eyes != "model":
        raise ValueError("video ini dikerjakan tanpa penglihatan. Andalkan check(); bila kamu sendiri bisa membaca gambar, pakai preview()")
    if T.get("looks", 0) >= MAX_LOOKS:
        raise ValueError(f"sudah {MAX_LOOKS} kali melihat sejak giliran pemilik. Lanjutkan: render('draft')")
    from .tools import _ensure_fresh
    _ensure_fresh(id)
    R, A = video.load(id, "plan.json"), video.load(id)
    end = R["total_duration"] - 0.04
    if line:
        b = next((x for x in R["lines"] if review.line_id(x["at"]) == line), None)
        if not b:
            raise ValueError(f'baris "{line}" tidak ada. {choices(line, [review.line_id(x["at"]) for x in R["lines"]])}')
        times = [b["start"] + (b["end"] - b["start"]) * i / 5 for i in range(6)]
    elif not times:
        times = [b["start"] + (b["end"] - b["start"]) * 0.85 for b in R["lines"]] or [end * (i + 0.5) / 6 for i in range(6)]
        if len(times) > 12:
            times = [times[round(i * (len(times) - 1) / 11)] for i in range(12)]
    times = [round(min(max(0, float(t)), end), 2) for t in times][:12]
    F = video.preview(id, times, sheet=False)
    frames = F["frame"]
    content = [{"type": "text", "text": f"{_context(R, A, times)}\n\nPertanyaan: {str(question)[:800] or 'adakah yang salah?'}"}]
    content += [{"type": "image_url", "image_url": {"url": _picture(frames[i:i + PER_SHEET], times[i:i + PER_SHEET])}} for i in range(0, len(frames), PER_SHEET)]
    name = vision_model()
    with review._edit(id) as T:
        T["looks"] = T.get("looks", 0) + 1
    try:
        m, u = llm.call([{"role": "system", "content": ASK}, {"role": "user", "content": content}], max=6000, name=name)
    except RuntimeError as e:
        with review._edit(id) as T:
            T["looks"] = MAX_LOOKS  # the work goes on without eyes instead of asking again and again
        raise ValueError(f"penglihatan gagal: {e}. Model {name} mungkin tidak bisa membaca gambar. Lanjutkan tanpa melihat, andalkan check()") from None
    report = _read(m.get("content") or "")
    with (video.folder(id) / "agent.jsonl").open("a", encoding="utf8") as f:
        f.write(json.dumps({"at": round(time.time(), 1), "kind": "cost", "for": "look", "model": name, **u, "question": str(question)[:300], "report": report}, ensure_ascii=False) + "\n")  # what was seen is kept, so the owner can tell a wrong eye from a wrong fix
    with review._edit(id) as T:
        T["looked"] = review.fingerprint(id, "board")
        T["found"] = [f'detik {p["t"]}: {p["problem"]}' for p in report["panels"] if "problem" in p]
        T.pop("held", None)
    found = len(T["found"])
    return {**report, "problems": found, "warnings": F.get("warnings") or [], "looks_left": MAX_LOOKS - T["looks"],
            "next_step": "Mata bisa keliru: perbaiki yang memang tidak sesuai maksudmu, lalu voice('create'), check(), dan look(line=...) pada baris itu. Naskah pemilik tidak diubah" if found or not report["panels"] else review.for_agent(id)[1] or "render('draft')"}


def before_render(id_: str) -> None:
    """Hold a draft back once when the last look still had problems, or nobody saw the changes. The agent may insist: eyes can be wrong."""
    T = review.read(id_)
    if T.get("eyes") != "model" or T.get("looks", 0) >= MAX_LOOKS or T.get("holds", 0) >= MAX_HOLDS:
        return
    now = review.fingerprint(id_, "board")
    if T.get("held") == now:
        return
    if T.get("looked") != now:
        message = "gambar berubah sejak terakhir dilihat" if T.get("looked") else "hasilnya belum pernah dilihat"
        message += ". Panggil look() dulu"
    elif T.get("found"):
        message = "laporan terakhir masih menyebut masalah: " + "; ".join(x[:220] for x in T["found"][:6]) + ". Perbaiki, lalu look() lagi"
    else:
        return
    with review._edit(id_) as T:
        T["held"], T["holds"] = now, T.get("holds", 0) + 1  # every edit gives a new picture, so the count is what ends this
    raise ValueError(f"{message}. Bila memang disengaja, panggil render('draft') sekali lagi")
