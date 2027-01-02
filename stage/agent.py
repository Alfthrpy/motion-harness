"""The app's built-in agent: uses the same tools as MCP and stops at the owner's review points. Its work log is in video/<id>/agent.jsonl."""
import asyncio
import json
import time

from . import llm, review
from .video import folder

SYSTEM = """Kamu membuat video motion dengan alat panggung. Selalu mulai dengan start(id), lalu ikuti next_step di setiap jawaban alat.
Bentuk videonya bebas: dialog, narasi, penjelasan, teks bergerak, tanpa kata, atau campuran. Tentukan dulu gagasan dan bentuk yang paling pas dengan permintaan, baru pilih alatnya. Panduan dan contoh adalah bekal, bukan cetakan; ide dan kata-kata pemilik selalu menang.
Sebelum menulis arahan pertama, baca guide direction dan free. Untuk cerita bertokoh baca juga story dan camera; bila membuat bahan sendiri, baca create atau character. Lihat bahan lewat search; yang belum ada, buat. Kamu tidak bisa melihat gambar; andalkan check.
Pemilik meninjau pekerjaanmu. Setelah submit() berhasil, jawab satu kalimat tanpa memanggil alat. Bila ada catatan pemilik, ubah hanya baris yang dicatat kecuali catatannya untuk seluruh video, lalu jawab tiap nomor dengan jujur."""
LABELS = {"start": "Melihat keadaan video", "guide": "Membaca panduan", "search": "Memilih tokoh, tempat, dan gerak", "write_direction": "Menulis adegan", "check": "Memeriksa video", "render": "Merender draf", "create": "Membuat bahan baru", "submit": "Menyiapkan untuk ditinjau", "answer_note": "Menjawab catatanmu"}


def run_agent(id_: str, steps: int = 40) -> dict:
    from .server import TOOLS, server
    d = folder(id_)
    C = json.loads((d / "notes.json").read_text("utf8"))
    limit, n, result, rupiah = C.get("rupiah_limit", 3000), 0, "langkah habis", 0.0
    tool_specs = [{"type": "function", "function": {"name": t.name, "description": t.description, "parameters": getattr(t, "input_schema", None) or t.inputSchema}} for t in asyncio.run(server.list_tools()) if t.name in TOOLS]
    messages = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": f"id: {id_}\nKebutuhan: {C.get('request') or 'lanjutkan'}"}]
    spent_before = spending(id_)
    with (d / "agent.jsonl").open("a", encoding="utf8") as f:
        def write(**k):
            f.write(json.dumps({"at": round(time.time(), 1), **k}, ensure_ascii=False) + "\n")
            f.flush()
        write(kind="start", activity="Agen mulai bekerja", model=llm.model())
        try:
            for n in range(1, steps + 1):
                if spent_before + rupiah >= limit:
                    result = f"batas biaya Rp{limit} tercapai"
                    break
                write(kind="think", activity="Agen berpikir")
                m, u = llm.call(messages, tool_specs)
                rupiah += u["rupiah"] or 0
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
                        if name == "render":
                            content["wait"] = 7200  # waiting here is free; asking repeatedly through the LLM is not
                        h = TOOLS[name](**content)
                    except (ValueError, TypeError, RuntimeError, FileNotFoundError, KeyError, AttributeError, IndexError) as e:
                        h = {"error": str(e)[:3000]}
                    if isinstance(h, dict) and h.get("error"):
                        write(kind="error", tool=name, content=h["error"][:600])
                    messages.append({"role": "tool", "tool_call_id": c["id"], "content": h if isinstance(h, str) else json.dumps(h, ensure_ascii=False)})
        except RuntimeError as e:
            result = str(e)
        h = {"id": id_, "steps": n, "rupiah": round(rupiah, 2), "result": result}
        write(kind="end", activity="Agen berhenti" if result != "submitted" else "Diserahkan kepadamu", **{k: v for k, v in h.items() if k != "id"})
    return h


def spending(id_: str) -> float:
    f = folder(id_) / "agent.jsonl"
    return sum(json.loads(x).get("rupiah") or 0 for x in f.read_text("utf8").splitlines() if '"cost"' in x) if f.is_file() else 0.0
