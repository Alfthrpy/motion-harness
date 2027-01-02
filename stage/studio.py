"""Asset studio (SPEC-018): the addresses under /api/assets. The work is in assets.py, asset_jobs.py, and asset_pictures.py."""
import re

from . import asset_jobs, asset_pictures, assets, llm
from .labels import show

ITEM = rf"({'|'.join(assets.KINDS)})/(.+)"


def _with_picture(x: dict) -> dict:
    x["picture"] = asset_pictures.ready(x["kind"], x["id"])
    return x


def _library() -> dict:
    L = [_with_picture(x) for x in assets.listing()]
    return {"assets": L, "categories": assets.read_catalog()["categories"], "jobs": asset_jobs.listing(), "drawing": asset_pictures.start(), "trash": len(assets.trash()), "llm": llm.is_ready()}


def _item(kind: str, id_: str) -> dict:
    d = _with_picture(assets.detail(kind, id_))
    d["all_categories"] = assets.read_catalog()["categories"]
    d["pictures"] = [{"view": v, "version": asset_pictures.ready(kind, id_, v), "name": {"card": "Gambar", "sheet": "Semua sisi dan wajah", "layout": "Denah", "motion": "Gerak"}.get(v) or show({"evening": "sore", "morning": "pagi", "tense": "tegang", "night": "malam"}[v]).capitalize()} for v in asset_pictures.views(kind, id_)]
    d["drawing"] = asset_pictures.start()
    d["llm"] = llm.is_ready()
    return d


def get(path: str, query: dict):
    """Answer a GET under /api/assets. A dict becomes JSON, a Path becomes a file, None means not found."""
    if path == "":
        return _library()
    if path == "/trash":
        return {"trash": assets.trash()}
    if path == "/new":
        return {"llm": llm.is_ready(), "limits": asset_jobs.LIMITS, "limit": asset_jobs.DEFAULT_LIMIT, "assets": [_with_picture(x) for x in assets.listing() if x["kind"] in assets.CREATED]}
    if path == "/message":
        kind = query.get("kind", "")
        if kind not in asset_jobs.KINDS:
            raise LookupError("jenis itu tidak ada")
        base = query.get("base", "")
        if base:
            assets.find(kind, base)
        return {"message": asset_jobs.message_for_agent(kind, query.get("sentence", "")[:600], base)}
    if m := re.fullmatch(r"/job/([^/]+)", path):
        return asset_jobs.state(m[1])
    if m := re.fullmatch(rf"/picture/{ITEM}/([a-z]+)", path):
        kind, id_, view = m.groups()
        assets.find(kind, id_)
        if view not in asset_pictures.views(kind, id_):
            raise LookupError("gambar itu tidak ada")
        return asset_pictures.path(kind, id_, view)
    if m := re.fullmatch(rf"/item/{ITEM}", path):
        return _item(*m.groups())
    return None


def post(path: str, j: dict) -> dict | None:
    """Answer a POST under /api/assets. None means not found."""
    if path == "/category":
        return assets.edit_category(str(j.get("action") or ""), str(j.get("id") or ""), str(j.get("name") or ""))
    if path == "/organise":
        return {"count": assets.organise(j.get("items"), {k: v for k, v in j.items() if k != "items"})}
    if path == "/generate":
        return asset_jobs.start(j)
    if path == "/pictures":
        return {"drawing": asset_pictures.start(retry=True)}
    if path == "/restore":
        return assets.restore(str(j.get("id") or ""))
    if m := re.fullmatch(r"/job/([^/]+)", path):
        return asset_jobs.control(m[1], str(j.get("action") or ""))
    if m := re.fullmatch(rf"/approve/{ITEM}", path):
        return assets.approve(*m.groups())
    if m := re.fullmatch(rf"/delete/{ITEM}", path):
        return assets.delete(*m.groups())
    return None
