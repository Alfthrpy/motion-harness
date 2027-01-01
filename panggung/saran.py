"""Pesan galat yang bisa langsung diperbaiki model kecil: letak, masalah, pilihan terdekat."""
from difflib import get_close_matches


def pilihan(nilai: str, ada, apa: str = "Pilih", batas: int = 12) -> str:
    ada = list(ada)
    dekat = get_close_matches(str(nilai), ada, 1, 0.55)
    if dekat:
        return f'Maksudmu "{dekat[0]}"?'
    lain = f", dan {len(ada) - batas} lainnya" if len(ada) > batas else ""
    return f"{apa}: {', '.join(ada[:batas])}{lain}" if ada else "Belum ada pilihan yang tersedia"
