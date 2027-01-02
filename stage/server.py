"""MCP server. Errors are returned as text that can be fixed right away."""
import functools
import io
from contextlib import redirect_stdout

from mcp.server.mcpserver import Image, MCPServer

from . import eyes, tools, review

server = MCPServer("stage", instructions="Membuat drama pendek: tokoh 2D yang bermain di ruang 3D. Mulai dengan start(id), lalu guide('writing') dan guide('story') untuk ceritanya dan guide('direction') untuk bentuknya. Bentuk lain (narasi, grafik, teks bergerak) ada di guide('free'), dipakai bila pemilik memintanya. Arahan menempel ke kata, bukan detik. Jangan mengubah naskah pemilik. Setelah submit(), berhenti dan tunggu pemilik. Jangan menyatakan hasil bagus.")


def start(id: str, request: str = "", script: str = "") -> dict:
    h = tools.start(id, request, script)
    return {**tools.start(id), "new": h["new"]} if review.ensure(id) else h


def write_direction(id: str, direction: dict | str, line: str = "") -> dict:
    review.guard(id, "direction")
    h = tools.write_direction(id, direction, line)
    return {**h, "next_step": review.for_agent(id)[1] or h["next_step"]}


def voice(action: str, id: str = "", provider: str = "", character: str = "", choice: str = "") -> dict:
    if action == "create":
        review.guard(id, "voice")
    return tools.voice(action, id, provider, character, choice)


def render(id: str, mode: str = "draft", wait: int = 50) -> dict:
    review.guard(id, "final" if mode == "final" else "draft")
    if mode == "draft" or "draft" not in review.order(review.read(id)):  # without a review, the final is as far as anyone looks
        eyes.before_render(id)
    return tools.render(id, mode, wait)


def check(id: str) -> dict:
    h = tools.check(id)
    return h if h["count"] else {**h, "next_step": review.for_agent(id)[1] or h["next_step"]}


for f in (start, write_direction, voice, render, check):  # agent version of the same tools, with the owner's review points
    f.__doc__ = getattr(tools, f.__name__).__doc__
TOOLS = {f.__name__: f for f in (start, tools.guide, tools.search, write_direction, voice, tools.create, check, eyes.look, render, review.submit, review.answer_note)}


def _tool(f):
    @functools.wraps(f)
    def safe(*a, **k):
        try:
            with redirect_stdout(io.StringIO()):  # stdout belongs to the protocol
                return f(*a, **k)
        except (ValueError, RuntimeError, FileNotFoundError, KeyError) as e:
            return {"error": str(e)[:3000], "next_step": "Perbaiki sesuai pesan, lalu panggil lagi"}
    return server.tool()(safe)


for f in TOOLS.values():
    _tool(f)


@server.tool()
def preview(id: str, times: list[float] | None = None, line: str = "") -> list:
    """Lembar frame sebagai gambar. line="0.2" menampilkan enam frame dari adegan 0 baris 2."""
    try:
        with redirect_stdout(io.StringIO()):
            h = tools.preview(id, times, line)
        return [str(h), Image(path=h["sheet"])]
    except (ValueError, RuntimeError) as e:
        return [f"GALAT: {str(e)[:2000]}"]
