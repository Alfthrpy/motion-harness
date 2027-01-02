"""Series studio (SPEC-019): one theme or story world that holds many videos."""


def get(path: str, query: dict):
    """Answer a GET under /api/series. A dict becomes JSON, a Path becomes a file, None means not found."""
    return None


def post(path: str, j: dict) -> dict | None:
    """Answer a POST under /api/series. None means not found."""
    return None
