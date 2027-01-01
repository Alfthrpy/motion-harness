"""Server MCP. Galat dikembalikan sebagai teks yang bisa langsung diperbaiki."""
import functools
import io
from contextlib import redirect_stdout

from mcp.server.mcpserver import Image, MCPServer

from . import alat

server = MCPServer("panggung", instructions="Membuat video motion dengan tokoh 2D di ruang 3D. Mulai dengan mulai(id), lalu panduan('arahan'). Arahan menempel ke kata, bukan detik. Jangan mengubah naskah pemilik. Jangan menyatakan hasil bagus; minta pemilik menilai.")


def _alat(f):
    @functools.wraps(f)
    def aman(*a, **k):
        try:
            with redirect_stdout(io.StringIO()):  # stdout milik protokol
                return f(*a, **k)
        except (ValueError, RuntimeError, FileNotFoundError, KeyError) as e:
            return {"galat": str(e)[:3000], "langkah_berikutnya": "Perbaiki sesuai pesan, lalu panggil lagi"}
    return server.tool()(aman)


for f in (alat.mulai, alat.panduan, alat.cari, alat.tulis_arahan, alat.suara, alat.buat, alat.periksa, alat.render):
    _alat(f)


@server.tool()
def lihat(id: str, waktu: list[float] | None = None, baris: str = "") -> list:
    """Lembar frame sebagai gambar. baris="0.2" menampilkan enam frame dari adegan 0 baris 2."""
    try:
        with redirect_stdout(io.StringIO()):
            h = alat.lihat(id, waktu, baris)
        return [str(h), Image(path=h["lembar"])]
    except (ValueError, RuntimeError) as e:
        return [f"GALAT: {str(e)[:2000]}"]
