"""The MCP server is really run over stdio, with the same behaviour as the CLI."""
import asyncio
import json
import shutil
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from stage.environment import ROOT

ID = "tes-mcp"


async def _session(f):
    async with stdio_client(StdioServerParameters(command=sys.executable, args=["-m", "stage", "mcp"], cwd=str(ROOT))) as (r, w), ClientSession(r, w) as s:
        await s.initialize()
        return await f(s)


def _content(h):
    return json.loads(h.content[0].text)


def test_flow_and_memory():
    shutil.rmtree(ROOT / "video" / ID, ignore_errors=True)
    A = json.loads((ROOT / "examples/kopi-utang.json").read_text("utf8"))

    async def first(s):
        name = {t.name for t in (await s.list_tools()).tools}
        assert {"start", "guide", "search", "write_direction", "voice", "preview", "create", "check", "render", "submit", "answer_note"} == name, "persetujuan pemilik tidak boleh ada di MCP"
        assert _content(await s.call_tool("start", {"id": ID, "request": "lucu, 20 detik"}))["baru"]
        corrupt = {**A, "set": "warkop"}
        h = _content(await s.call_tool("write_direction", {"id": ID, "direction": corrupt}))
        assert "warkop@1" in h["galat"]
        h = _content(await s.call_tool("write_direction", {"id": ID, "direction": json.dumps(A)[:-3]}))
        assert "JSON rusak" in h["galat"]
        assert _content(await s.call_tool("write_direction", {"id": ID, "direction": json.dumps(A)}))["baris"] == 11
        assert "tidak sah" in _content(await s.call_tool("start", {"id": "../luar"}))["galat"]

    async def forget(s):  # a new agent without memory
        h = _content(await s.call_tool("start", {"id": ID}))
        assert h["arahan"]["adegan"] == A["adegan"], "agen yang lupa harus bisa membaca arahannya"
        b = {**A["adegan"][0]["baris"][2], "emosi": "marah"}
        assert "baris" in _content(await s.call_tool("write_direction", {"id": ID, "direction": b, "line": "0.2"}))
        assert _content(await s.call_tool("start", {"id": ID}))["arahan"]["adegan"][0]["baris"][2]["emosi"] == "marah"
        assert "tidak ada" in _content(await s.call_tool("write_direction", {"id": ID, "direction": b, "line": "0.99"}))["galat"]
        assert h["kebutuhan"] == "lucu, 20 detik" and h["sudah_ada"]["arahan"] and "submit" in h["langkah_berikutnya"]
    try:
        asyncio.run(_session(first))
        asyncio.run(_session(forget))
    finally:
        shutil.rmtree(ROOT / "video" / ID, ignore_errors=True)


def test_owner_script_is_locked():
    import pytest
    from stage import tools
    try:
        tools.start("tes-naskah", script="RAKA: Halo.")
        with pytest.raises(ValueError, match="tidak boleh diubah"):
            tools.start("tes-naskah", script="RAKA: Hai.")
        with pytest.raises(ValueError, match="Halo"):
            tools.write_direction("tes-naskah", {"tokoh": ["raka@1"], "set": "warkop@1", "adegan": [{"niat": "x", "posisi": {"raka": "kasir"}, "baris": [{"tokoh": "raka", "teks": "Hai."}]}]})
    finally:
        shutil.rmtree(ROOT / "video/tes-naskah", ignore_errors=True)
