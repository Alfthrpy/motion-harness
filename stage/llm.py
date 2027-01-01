"""Pemanggil LLM untuk penyedia berformat OpenAI. Alamat, kunci, dan model dari .env."""
import json
import time
import urllib.error
import urllib.request

from .environment import kunci

HARGA = {"muse-ember-1-1": (1500, 5500), "deepseek-v4-1-flash-1214": (1625, 3000)}  # rupiah per sejuta token di Kenari, diperiksa 2027-01-01
BAWAAN = "muse-ember-1-1"


def siap() -> bool:
    return bool(kunci("LLM_API_KEY"))


def model() -> str:
    return kunci("LLM_MODEL") or BAWAAN


def panggil(pesan: list, alat: list | None = None, maks: int = 30000) -> tuple[dict, dict]:
    """Balasan dan pemakaian. Harga None bila model tidak dikenal."""
    nama = model()
    alamat = (kunci("LLM_BASE_URL") or "https://kenari.id/v1").rstrip("/") + "/chat/completions"
    if not alamat.startswith(("https://", "http://localhost", "http://127.0.0.1")):
        raise RuntimeError("LLM_BASE_URL harus https, kecuali untuk localhost")
    isi = json.dumps({"model": nama, "messages": pesan, "max_tokens": maks, "temperature": 0.7, **({"reasoning_effort": "medium"} if "muse-ember" in nama else {}), **({"tools": alat} if alat else {})}).encode()
    for ke in range(4):
        try:
            r = urllib.request.Request(alamat, data=isi, headers={"Authorization": f"Bearer {kunci('LLM_API_KEY') or 'lokal'}", "Content-Type": "application/json", "User-Agent": "motion-harness"})
            with urllib.request.urlopen(r, timeout=900) as h:
                d = json.load(h)
            if not d.get("choices"):  # kadang HTTP 200 berisi galat penyedia (K-011)
                raise ConnectionError("balasan tanpa isi")
            break
        except urllib.error.HTTPError as e:
            if e.code in (401, 403):
                raise RuntimeError("kunci LLM ditolak penyedia. Periksa LLM_API_KEY di Pengaturan") from None
            if e.code == 402:
                raise RuntimeError("saldo LLM habis") from None
            if ke == 3 or e.code in (400, 404, 422):
                raise RuntimeError(f"LLM menolak permintaan (HTTP {e.code}). Periksa nama model: {nama}") from None
        except (urllib.error.URLError, TimeoutError, ConnectionError, ValueError):
            if ke == 3:
                raise RuntimeError("LLM tidak bisa dihubungi setelah empat kali mencoba") from None
        time.sleep(3 * (ke + 1))
    u, h = d.get("usage") or {}, HARGA.get(nama)
    a, c = u.get("prompt_tokens", 0), u.get("completion_tokens", 0)
    return d["choices"][0]["message"], {"masuk": a, "keluar": c, "rupiah": round((a * h[0] + c * h[1]) / 1e6, 2) if h else None, "henti": d["choices"][0].get("finish_reason")}
