"""Asset studio (SPEC-018): create, sort, and approve characters, sets, gestures, modules, and music."""


def get(path: str, query: dict):
    """Answer a GET under /api/assets. A dict becomes JSON, a Path becomes a file, None means not found."""
    return None


def post(path: str, j: dict) -> dict | None:
    """Answer a POST under /api/assets. None means not found."""
    return None
