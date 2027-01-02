"""The app's built-in agent: uses the same tools as MCP and stops at the owner's review points. Its work log is in video/<id>/agent.jsonl."""
import asyncio
import json
import time

from . import eyes, llm, modules, review
from .video import folder

SYSTEM = """Kamu penulis dan sutradara drama pendek: tokoh 2D yang bermain di ruang 3D. Selalu mulai dengan start(id), lalu ikuti next_step di setiap jawaban alat.
Bawaannya drama bertokoh dengan dialog dan perbuatan. Bentuk lain (penjelasan, teks bergerak, tanpa tokoh) hanya bila pemilik memintanya; panduannya di guide free. Panduan dan contoh adalah bekal, bukan cetakan; ide dan kata-kata pemilik selalu menang.
Drama adalah perbuatan: penonton harus paham siapa mau apa dari yang dilakukan tokoh, bukan hanya dari yang dikatakan.
Sebelum menulis arahan pertama, kuasai guide writing, story, direction, dan camera. Susun rencana ceritanya menurut writing dulu, baru dialognya, baru gerak dan kameranya; bila membuat bahan sendiri, baca create atau character. Lihat bahan lewat search; yang belum ada, buat.
Pemilik meninjau pekerjaanmu. Setelah submit() berhasil, jawab satu kalimat tanpa memanggil alat. Bila ada catatan pemilik, ubah hanya baris yang dicatat kecuali catatannya untuk seluruh video, lalu jawab tiap nomor dengan jujur."""
SIGHT = {"none": "Kamu tidak bisa melihat gambar; andalkan check.",
         "model": "Kamu tidak melihat gambar langsung, tetapi look() melihatkannya untukmu dan melapor per panel. Pakai setelah check bersih dan sebelum render, dengan pertanyaan yang jelas; lihat ulang baris yang kamu ubah. Laporannya bisa keliru, jadi timbang dengan maksudmu.",
         "owner": "Kamu tidak bisa melihat gambar; pemilik yang menjadi matamu. Setelah check bersih, serahkan papan cerita dengan submit(stage='board', ask=[...]) berisi pertanyaan singkat tentang hal yang tidak bisa kamu pastikan, dengan bahasa sehari-hari tanpa istilah kode."}
LABELS = {"look": "Melihat hasil gambarnya", "start": "Melihat keadaan video", "guide": "Membaca panduan", "search": "Memilih tokoh, tempat, dan gerak", "write_direction": "Menulis adegan", "check": "Memeriksa video", "render": "Merender draf", "create": "Membuat bahan baru", "submit": "Menyiapkan untuk ditinjau", "answer_note": "Menjawab catatanmu"}


HANDBOOK = "\n\n--- Bekal menulis ---\n"


def handbook(id_: str) -> str:
    """What every first draft needs, given at once: fetching it piece by piece took a quarter of the steps."""
    from . import tools
    if (folder(id_) / "direction.json").is_file():
        return ""
    guides = "\n\n".join(tools.guide(k) for k in ("writing", "story", "direction", "camera"))
    stock = "\n".join(json.dumps(tools.search(k)[k], ensure_ascii=False) for k in ("characters", "set", "actions", "emotion", "props"))
    return f"{HANDBOOK}Panduan writing, story, direction, dan camera serta daftar bahan ada di bawah ini, lengkap. Jangan memanggil guide atau search untuk hal yang sama.\n\n{guides}\n\n# Bahan: tokoh, set, aksi, emosi, benda\n{stock}"


def lighten(messages: list, keep: int = 6) -> None:
    """Every step resends the conversation. Once the first draft has a voice the handbook has done its work, and answers about older versions of the direction only mislead."""
    messages[0]["content"] = messages[0]["content"].split(HANDBOOK)[0]
    for m in [m for m in messages if m["role"] == "tool"][:-keep]:
        if len(m["content"]) > 700:
            m["content"] = m["content"][:160] + " ... (jawaban lama dipotong; keadaan sekarang ada di start(id))"


def run_agent(id_: str, steps: int = 60, free: bool = False) -> dict:
    """A new drama goes to the staged director (SPEC-025). Everything else, and whatever the director hands back, is done by the free agent below."""
    if not free:
        from . import director
        review.ensure(id_)
        if director.takes(id_) and (h := director.direct(id_)) is not None:
            return h
    from .server import TOOLS, server
    modules.WORKING_ON = id_
    d = folder(id_)
    C = json.loads((d / "notes.json").read_text("utf8"))
    limit, n, result, rupiah = C.get("rupiah_limit", 3000), 0, "langkah habis", 0.0
    sight = review.read(id_).get("eyes") or "none"
    tool_specs = [{"type": "function", "function": {"name": t.name, "description": t.description, "parameters": getattr(t, "input_schema", None) or t.inputSchema}} for t in asyncio.run(server.list_tools()) if t.name in TOOLS and (t.name != "look" or sight == "model")]
    messages = [{"role": "system", "content": f"{SYSTEM}\n{SIGHT[sight]}{handbook(id_)}"}, {"role": "user", "content": f"id: {id_}\nKebutuhan: {C.get('request') or 'lanjutkan'}"}]
    spent_before = spending(id_)
    with (d / "agent.jsonl").open("a", encoding="utf8") as f:
        def write(**k):
            f.write(json.dumps({"at": round(time.time(), 1), **k}, ensure_ascii=False) + "\n")
            f.flush()
        write(kind="start", activity="Agen mulai bekerja", model=llm.model())
        try:
            for n in range(1, steps + 1):
                rupiah = spending(id_) - spent_before  # includes what looking cost
                if spent_before + rupiah >= limit:
                    result = f"batas biaya Rp{limit} tercapai"
                    break
                if n == steps - 9:
                    messages.append({"role": "user", "content": "Langkahmu tinggal 10. Berhenti memoles: betulkan hanya yang merusak cerita, lalu selesaikan sampai diserahkan."})
                write(kind="think", activity="Agen berpikir")
                m, u = llm.call(messages, tool_specs)
                P = m.get("tool_calls") or []
                messages.append({"role": "assistant", "content": m.get("content") or "", **({"tool_calls": P} if P else {})})
                write(kind="cost", **u)
                if not P:
                    if review.waiting_stage(review.read(id_)) or ((d / "final.mp4").is_file() and not review.open_notes(review.read(id_))):
                        result = "submitted"
                        break
                    messages.append({"role": "user", "content": "Jawaban terpotong. Pikirkan lebih singkat dan langsung panggil alat." if u["stop_reason"] == "length" else "Belum ada yang diserahkan. Panggil start(id) dan ikuti next_step."})
                for c in P:
                    name = c["function"]["name"]
                    write(kind="tool", tool=name, activity=LABELS.get(name, "Bekerja") if name != "voice" else "Merekam suara")
                    try:
                        content = json.loads(c["function"]["arguments"] or "{}")
                        if name not in TOOLS:
                            raise ValueError(f'alat "{name}" tidak ada. Pilih: {", ".join(TOOLS)}')
                        if name not in ("guide", "search", "create") and content.setdefault("id", id_) != id_:
                            raise ValueError(f'kamu hanya boleh mengerjakan id "{id_}"')
                        if name == "voice" and "character" in content:
                            content["character"] = content.pop("character")
                        if name in ("render", "create"):
                            content["wait"] = 7200  # waiting here is free; asking repeatedly through the LLM is not
                        h = TOOLS[name](**content)
                        if name == "voice" and content.get("action") == "create":  # checking always follows, and every step resends the whole conversation
                            lighten(messages)
                            write(kind="tool", tool="check", activity=LABELS["check"])
                            h = {**h, "check": (found := TOOLS["check"](id=id_)), "next_step": "Pemeriksaannya sudah ikut di kunci check, tidak perlu check() lagi. " + str(found.get("next_step") or "").replace(", lalu voice('create') dan check() lagi", ", lalu voice('create')")}
                    except (ValueError, TypeError, RuntimeError, FileNotFoundError, KeyError, AttributeError, IndexError) as e:
                        h = {"error": str(e)[:3000]}
                    if isinstance(h, dict) and h.get("error"):
                        write(kind="error", tool=name, content=h["error"][:600])
                    messages.append({"role": "tool", "tool_call_id": c["id"], "content": h if isinstance(h, str) else json.dumps(h, ensure_ascii=False)})
        except RuntimeError as e:
            result = str(e)
        if result == "langkah habis" and (d / "direction.json").is_file():  # a direction that exists always becomes a video
            from . import director
            try:
                h = director.finish(id_, write)
                result = "submitted" if h.get("submitted") else "selesai"
            except (director.Stop, RuntimeError, ValueError) as e:
                result = f"langkah habis: {e}"
        rupiah = spending(id_) - spent_before
        h = {"id": id_, "steps": n, "rupiah": round(rupiah, 2), "result": result}
        write(kind="end", activity={"submitted": "Diserahkan kepadamu", "selesai": "Videonya selesai"}.get(result, "Agen berhenti"), **{k: v for k, v in h.items() if k != "id"})
    return h


def spending(id_: str) -> float:
    f = folder(id_) / "agent.jsonl"
    return sum(json.loads(x).get("rupiah") or 0 for x in f.read_text("utf8").splitlines() if '"cost"' in x) if f.is_file() else 0.0
