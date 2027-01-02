"""The `stage` command. Behaves the same as the MCP tools."""
import argparse
import json
import sys
from pathlib import Path


def _print(d) -> None:
    print(d if isinstance(d, str) else json.dumps(d, ensure_ascii=False))


def _json(s: str):
    return json.loads(Path(s[1:]).read_text("utf8") if s.startswith("@") else s)


def run_cli(arguments=None) -> int:
    p = argparse.ArgumentParser(prog="stage", description="Harness video motion: tokoh 2D hidup di ruang 3D")
    s = p.add_subparsers(dest="command", required=True)
    b = lambda n, h: s.add_parser(n, help=h)
    b("doctor", "periksa kelengkapan PC dan cara memasang yang kurang")
    q = b("download-models", "unduh model suara (sekitar 0,9 GB)")
    q.add_argument("--needed", action="store_true", help="hanya yang wajib, sekitar 0,54 GB")
    b("mcp", "jalankan server MCP lewat stdio")
    q = b("app", "buka aplikasi di peramban (localhost)")
    q.add_argument("--port", type=int, default=4173), q.add_argument("--no-open", action="store_true")
    q = b("agent", "jalankan agen bawaan untuk satu video; butuh kunci LLM")
    q.add_argument("id"), q.add_argument("--steps", type=int, default=40), q.add_argument("--free", action="store_true", help="lewati sutradara bertahap")
    q = b("start", "mulai atau lanjutkan video")
    q.add_argument("id"), q.add_argument("--request", default=""), q.add_argument("--script", help="file naskah pemilik")
    q = b("guide", "panduan per topik")
    q.add_argument("topic", nargs="?", default="")
    q = b("search", "cari tokoh, set, aksi, emosi, benda, bunyi, modul, gerak, kamera, musik, benda_set")
    q.add_argument("kind"), q.add_argument("words", nargs="*")
    q = b("direction", "periksa dan simpan arahan dari file")
    q.add_argument("id"), q.add_argument("file"), q.add_argument("--line", default="", help="ganti satu baris saja, misalnya 0.2")
    q = b("voice", "check, list, suggest, choose, cost, create")
    q.add_argument("action"), q.add_argument("id", nargs="?", default=""), q.add_argument("--provider", default=""), q.add_argument("--character", default=""), q.add_argument("--choice", default="")
    q = b("preview", "lembar frame")
    q.add_argument("id"), q.add_argument("--times", help="detik dipisah koma"), q.add_argument("--line", default="", help="misalnya 0.2")
    q = b("create", "buat tokoh, figuran, gerak, modul, atau set dari JSON")
    q.add_argument("kind"), q.add_argument("content", help="JSON, atau @file.json"), q.add_argument("--code", help="file .js untuk modul")
    q = b("redraw", "gambar ulang video setelah gayanya diganti, lalu serahkan ke pemilik")
    q.add_argument("id")
    q = b("check", "pemeriksaan teknis video")
    q.add_argument("id")
    q = b("render", "buat MP4")
    q.add_argument("--skip-review", action="store_true", help="pemilik melewati persetujuan draf"), q.add_argument("id"), q.add_argument("--mode", default="draft", choices=["draft", "final"]), q.add_argument("--from", dest="from_", type=float), q.add_argument("--to", type=float)
    q = b("set", "panggang set dari file denah")
    q.add_argument("layout"), q.add_argument("--samples", type=int), q.add_argument("--atlas", type=int, default=2048)
    q = b("photo", "foto set dan denah atas")
    q.add_argument("set")
    q = b("sheet", "lembar tokoh; beberapa id = perbandingan siluet")
    q.add_argument("characters", nargs="+")
    q = b("approve", "pemilik menyetujui tokoh, set, gerak, atau modul (tidak tersedia untuk agen di MCP)")
    q.add_argument("name")
    a = p.parse_args(arguments)
    from . import environment
    c = a.command
    if c == "doctor":
        missing = 0
        print(environment.machine())
        for k in environment.check():
            missing += k["required"] and not k["has"]
            print(f"{'ada   ' if k['has'] else 'KURANG' if k['required'] else 'tidak '} {k['name']}: {k['info'] if k['has'] else k['how']}")
        return 1 if missing else 0
    if c == "download-models":
        environment.download_models(a.needed)
        return 0
    if c == "mcp":
        from .server import server
        server.run()
        return 0
    if c == "app":
        from .app import serve
        serve(a.port, not a.no_open)
        return 0
    if c == "agent":
        from .agent import run_agent
        _print(run_agent(a.id, a.steps, a.free))
        return 0
    from . import tools
    if c == "start":
        _print(tools.start(a.id, a.request, Path(a.script).read_text("utf8") if a.script else ""))
    elif c == "guide":
        _print(tools.guide(a.topic))
    elif c == "search":
        _print(tools.search(a.kind, " ".join(a.words)))
    elif c == "direction":
        _print(tools.write_direction(a.id, Path(a.file).read_text("utf8"), a.line))
    elif c == "voice":
        _print(tools.voice(a.action, a.id, a.provider, a.character, a.choice))
    elif c == "preview":
        _print(tools.preview(a.id, [float(x) for x in a.times.split(",")] if a.times else None, a.line))
    elif c == "create":
        content = _json(a.content)
        if a.code:
            content["code"] = Path(a.code).read_text("utf8")
        _print(tools.create(a.kind, content))
    elif c == "redraw":
        from . import review
        _print(review.redraw(a.id))
    elif c == "check":
        _print(tools.check(a.id))
    elif c == "render":
        from . import review, video
        if a.mode == "final" and not a.skip_review:
            review.guard(a.id, "final")
        _print(video.render(a.id, a.mode, a.from_, a.to))
    elif c == "set":
        from .factory.set import build
        gpu = next(k["has"] for k in environment.check() if k["name"] == "GPU NVIDIA") if a.samples is None else False
        from .factory.photo import photo
        layout = json.loads(Path(a.layout).read_text("utf8"))
        _print({**build(layout, samples=a.samples or (256 if gpu else 24), atlas=a.atlas), **photo(layout["id"])})
    elif c == "photo":
        from .factory.photo import photo
        _print(photo(a.set))
    elif c == "sheet":
        from . import characters
        _print(characters.sheet(*a.characters))
    elif c == "approve":
        from . import assets
        _print(assets.approve_by_name(a.name))
    return 0


def main() -> None:
    try:
        raise SystemExit(run_cli())
    except (ValueError, RuntimeError, FileNotFoundError) as e:
        print(f"GALAT: {e}", file=sys.stderr)
        raise SystemExit(1) from None


if __name__ == "__main__":
    main()
