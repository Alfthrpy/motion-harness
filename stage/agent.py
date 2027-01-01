"""The app's built-in agent: uses the same tools as MCP and stops at the owner's review points. Its work log is in video/<id>/agen.jsonl."""
import asyncio
import json
import time

from . import llm, review
from .video import folder

SYSTEM = """Kamu membuat video motion dengan alat panggung. Selalu mulai dengan start(id), lalu ikuti langkah_berikutnya di setiap jawaban alat.
Sebelum menulis arahan pertama, baca guide direction, story, dan camera, dan lihat bahan lewat search. Kamu tidak bisa melihat gambar; andalkan check.
Pemilik meninjau pekerjaanmu. Setelah submit() berhasil, jawab satu kalimat tanpa memanggil alat. Bila ada catatan pemilik, ubah hanya baris yang dicatat kecuali catatannya untuk seluruh video, lalu jawab tiap nomor dengan jujur."""
LABELS = {"start": "Melihat keadaan video", "guide": "Membaca panduan", "search": "Memilih tokoh, tempat, dan gerak", "write_direction": "Menulis adegan", "check": "Memeriksa video", "render": "Merender draf", "create": "Membuat bahan baru", "submit": "Menyiapkan untuk ditinjau", "answer_note": "Menjawab catatanmu"}


def run_agent(id_: str, steps: int = 40) -> dict:
    from .server import TOOLS, server
    d = folder(id_)
    C = json.loads((d / "catatan.json").read_text("utf8"))
    limit, n, result, rupiah = C.get("batas_rupiah", 3000), 0, "langkah habis", 0.0
    tool_specs = [{"type": "function", "function": {"name": t.name, "description": t.description, "parameters": getattr(t, "input_schema", None) or t.inputSchema}} for t in asyncio.run(server.list_tools()) if t.name in TOOLS]
    messages = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": f"id: {id_}\nKebutuhan: {C.get('kebutuhan') or 'lanjutkan'}"}]
    spent_before = spending(id_)
    with (d / "agen.jsonl").open("a", encoding="utf8") as f:
        def write(**k):
            f.write(json.dumps({"pada": round(time.time(), 1), **k}, ensure_ascii=False) + "\n")
            f.flush()
        write(jenis="mulai", sebut="Agen mulai bekerja", model=llm.model())
        try:
            for n in range(1, steps + 1):
                if spent_before + rupiah >= limit:
                    result = f"batas biaya Rp{limit} tercapai"
                    break
                write(jenis="pikir", sebut="Agen berpikir")
                m, u = llm.call(messages, tool_specs)
                rupiah += u["rupiah"] or 0
                P = m.get("tool_calls") or []
                messages.append({"role": "assistant", "content": m.get("content") or "", **({"tool_calls": P} if P else {})})
                write(jenis="biaya", **u)
                if not P:
                    if review.waiting_stage(review.read(id_)) or ((d / "final.mp4").is_file() and not review.open_notes(review.read(id_))):
                        result = "diserahkan"
                        break
                    messages.append({"role": "user", "content": "Jawaban terpotong. Pikirkan lebih singkat dan langsung panggil alat." if u["henti"] == "length" else "Belum ada yang diserahkan. Panggil start(id) dan ikuti langkah_berikutnya."})
                for c in P:
                    name = c["function"]["name"]
                    write(jenis="alat", alat=name, sebut=LABELS.get(name, "Bekerja") if name != "voice" else "Merekam suara")
                    try:
                        content = json.loads(c["function"]["arguments"] or "{}")
                        if name not in TOOLS:
                            raise ValueError(f'alat "{name}" tidak ada. Pilih: {", ".join(TOOLS)}')
                        if name not in ("guide", "search", "create") and content.setdefault("id", id_) != id_:
                            raise ValueError(f'kamu hanya boleh mengerjakan id "{id_}"')
                        if name == "voice" and "tokoh" in content:
                            content["character"] = content.pop("tokoh")
                        if name == "render":
                            content["wait"] = 7200  # waiting here is free; asking repeatedly through the LLM is not
                        h = TOOLS[name](**content)
                    except (ValueError, TypeError, RuntimeError, FileNotFoundError, KeyError, AttributeError, IndexError) as e:
                        h = {"galat": str(e)[:3000]}
                    if isinstance(h, dict) and h.get("galat"):
                        write(jenis="galat", alat=name, isi=h["galat"][:600])
                    messages.append({"role": "tool", "tool_call_id": c["id"], "content": h if isinstance(h, str) else json.dumps(h, ensure_ascii=False)})
        except RuntimeError as e:
            result = str(e)
        h = {"id": id_, "langkah": n, "rupiah": round(rupiah, 2), "hasil": result}
        write(jenis="selesai", sebut="Agen berhenti" if result != "diserahkan" else "Diserahkan kepadamu", **{k: v for k, v in h.items() if k != "id"})
    return h


def spending(id_: str) -> float:
    f = folder(id_) / "agen.jsonl"
    return sum(json.loads(x).get("rupiah") or 0 for x in f.read_text("utf8").splitlines() if '"biaya"' in x) if f.is_file() else 0.0
