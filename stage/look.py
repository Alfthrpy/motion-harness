"""Style studio (SPEC-020): list, edit, and choose the drawing style. Styles are styles/<name>@<version>.json."""
import json

from .environment import ROOT

DIR = ROOT / "styles"
DEFAULT = "utama@1"
TITLES = {"utama@1": "Hangat", "kertas@1": "Kertas", "cetak@1": "Cetak"}  # kept out of the files: a changed file would void approved drafts


def styles() -> dict:
    return {f.stem: json.loads(f.read_text("utf8")) for f in sorted(DIR.glob("*@*.json"))}


def title(k: str) -> str:
    """The name the owner sees."""
    return TITLES.get(k) or styles().get(k, {}).get("title") or k


def get(path: str, query: dict):
    """Answer a GET under /api/styles."""
    if path in ("", "/"):
        return {"default": DEFAULT, "styles": [{"id": k, "name": title(k), "picture": f"/gambar/style-{k.split('@')[0]}.jpg"} for k in styles()]}
    return None


def post(path: str, j: dict) -> dict | None:
    """Answer a POST under /api/styles."""
    return None
