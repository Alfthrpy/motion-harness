"""Error messages a small model can fix right away: place, problem, nearest choices."""
from difflib import get_close_matches


def choices(value: str, options, label: str = "Pilih", limit: int = 12) -> str:
    options = list(options)
    closest = get_close_matches(str(value), options, 1, 0.55)
    if closest:
        return f'Maksudmu "{closest[0]}"?'
    others = f", dan {len(options) - limit} lainnya" if len(options) > limit else ""
    return f"{label}: {', '.join(options[:limit])}{others}" if options else "Belum ada pilihan yang tersedia"
