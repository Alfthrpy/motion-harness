"""LLM caller for OpenAI-style providers. Address, key, and model come from .env."""
import json
import time
import urllib.error
import urllib.request

from .environment import env_key

PRICES = {"muse-ember-1-1": (1500, 5500), "deepseek-v4-1-flash-1214": (1625, 3000)}  # rupiah per million tokens at Kenari, checked 2027-01-01
DEFAULT = "muse-ember-1-1"


def is_ready() -> bool:
    return bool(env_key("LLM_API_KEY"))


def model() -> str:
    return env_key("LLM_MODEL") or DEFAULT


def call(messages: list, tools: list | None = None, max: int = 30000, name: str = "") -> tuple[dict, dict]:
    """The reply and its usage. Price is None when the model is unknown."""
    name = name or model()
    url = (env_key("LLM_BASE_URL") or "https://kenari.id/v1").rstrip("/") + "/chat/completions"
    if not url.startswith(("https://", "http://localhost", "http://127.0.0.1")):
        raise RuntimeError("LLM_BASE_URL harus https, kecuali untuk localhost")
    content = json.dumps({"model": name, "messages": messages, "max_tokens": max, "temperature": 0.7, **({"reasoning_effort": "medium"} if "muse-ember" in name else {}), **({"tools": tools} if tools else {})}).encode()
    for attempt in range(4):
        try:
            r = urllib.request.Request(url, data=content, headers={"Authorization": f"Bearer {env_key('LLM_API_KEY') or 'lokal'}", "Content-Type": "application/json", "User-Agent": "motion-harness"})
            with urllib.request.urlopen(r, timeout=900) as h:
                d = json.load(h)
            if not d.get("choices"):  # sometimes HTTP 200 carries a provider error (K-011)
                raise ConnectionError("balasan tanpa isi")
            break
        except urllib.error.HTTPError as e:
            if e.code in (401, 403):
                raise RuntimeError("kunci LLM ditolak penyedia. Periksa LLM_API_KEY di Pengaturan") from None
            if e.code == 402:
                raise RuntimeError("saldo LLM habis") from None
            if attempt == 3 or e.code in (400, 404, 422):
                raise RuntimeError(f"LLM menolak permintaan (HTTP {e.code}). Periksa nama model: {name}") from None
        except (urllib.error.URLError, TimeoutError, ConnectionError, ValueError):
            if attempt == 3:
                raise RuntimeError("LLM tidak bisa dihubungi setelah empat kali mencoba") from None
        time.sleep(3 * (attempt + 1))
    u, h = d.get("usage") or {}, PRICES.get(name)
    a, c = u.get("prompt_tokens", 0), u.get("completion_tokens", 0)
    return d["choices"][0]["message"], {"tokens_in": a, "exit": c, "rupiah": round((a * h[0] + c * h[1]) / 1e6, 2) if h else None, "stop_reason": d["choices"][0].get("finish_reason")}
