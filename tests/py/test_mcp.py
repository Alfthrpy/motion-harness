"""Server MCP dijalankan sungguhan lewat stdio, dengan perilaku sama seperti CLI."""
import asyncio
import json
import shutil
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from panggung.lingkungan import AKAR

ID = "tes-mcp"


async def _sesi(f):
    async with stdio_client(StdioServerParameters(command=sys.executable, args=["-m", "panggung", "mcp"], cwd=str(AKAR))) as (r, w), ClientSession(r, w) as s:
        await s.initialize()
        return await f(s)


def _isi(h):
    return json.loads(h.content[0].text)


def test_alur_dan_ingatan():
    shutil.rmtree(AKAR / "video" / ID, ignore_errors=True)
    A = json.loads((AKAR / "contoh/kopi-utang.json").read_text("utf8"))

    async def awal(s):
        nama = {t.name for t in (await s.list_tools()).tools}
        assert {"mulai", "panduan", "cari", "tulis_arahan", "suara", "lihat", "buat", "periksa", "render", "serahkan", "jawab_catatan"} == nama, "persetujuan pemilik tidak boleh ada di MCP"
        assert _isi(await s.call_tool("mulai", {"id": ID, "kebutuhan": "lucu, 20 detik"}))["baru"]
        rusak = {**A, "set": "warkop"}
        h = _isi(await s.call_tool("tulis_arahan", {"id": ID, "arahan": rusak}))
        assert "warkop@1" in h["galat"]
        h = _isi(await s.call_tool("tulis_arahan", {"id": ID, "arahan": json.dumps(A)[:-3]}))
        assert "JSON rusak" in h["galat"]
        assert _isi(await s.call_tool("tulis_arahan", {"id": ID, "arahan": json.dumps(A)}))["baris"] == 11
        assert "tidak sah" in _isi(await s.call_tool("mulai", {"id": "../luar"}))["galat"]

    async def lupa(s):  # agen baru tanpa ingatan
        h = _isi(await s.call_tool("mulai", {"id": ID}))
        assert h["arahan"]["adegan"] == A["adegan"], "agen yang lupa harus bisa membaca arahannya"
        b = {**A["adegan"][0]["baris"][2], "emosi": "marah"}
        assert "baris" in _isi(await s.call_tool("tulis_arahan", {"id": ID, "arahan": b, "baris": "0.2"}))
        assert _isi(await s.call_tool("mulai", {"id": ID}))["arahan"]["adegan"][0]["baris"][2]["emosi"] == "marah"
        assert "tidak ada" in _isi(await s.call_tool("tulis_arahan", {"id": ID, "arahan": b, "baris": "0.99"}))["galat"]
        assert h["kebutuhan"] == "lucu, 20 detik" and h["sudah_ada"]["arahan"] and "serahkan" in h["langkah_berikutnya"]
    try:
        asyncio.run(_sesi(awal))
        asyncio.run(_sesi(lupa))
    finally:
        shutil.rmtree(AKAR / "video" / ID, ignore_errors=True)


def test_naskah_pemilik_terkunci():
    import pytest
    from panggung import alat
    try:
        alat.mulai("tes-naskah", naskah="RAKA: Halo.")
        with pytest.raises(ValueError, match="tidak boleh diubah"):
            alat.mulai("tes-naskah", naskah="RAKA: Hai.")
        with pytest.raises(ValueError, match="Halo"):
            alat.tulis_arahan("tes-naskah", {"tokoh": ["raka@1"], "set": "warkop@1", "adegan": [{"niat": "x", "posisi": {"raka": "kasir"}, "baris": [{"tokoh": "raka", "teks": "Hai."}]}]})
    finally:
        shutil.rmtree(AKAR / "video/tes-naskah", ignore_errors=True)
