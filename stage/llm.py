"""LLM caller for OpenAI-style providers. Address, key, and model come from .env."""
import difflib
import json
import re
import time
import urllib.error
import urllib.request

from .environment import env_key

PRICES = {"muse-ember-1-1": (1500, 5500), "deepseek-v4-1-flash-1214": (1625, 3000)}  # rupiah per million tokens at Kenari, checked 2027-01-01
DEFAULT = "muse-ember-1-1"


class Refused(RuntimeError):
    """The provider did not accept the shape of the request; a simpler request may still work."""


def is_ready() -> bool:
    return bool(env_key("LLM_API_KEY"))


def model() -> str:
    return env_key("LLM_MODEL") or DEFAULT


def call(messages: list, tools: list | None = None, max: int = 30000, name: str = "", schema: dict | None = None) -> tuple[dict, dict]:
    """The reply and its usage. Price is None when the model is unknown. With a schema the provider only lets the model write JSON of that shape."""
    name = name or model()
    url = (env_key("LLM_BASE_URL") or "https://kenari.id/v1").rstrip("/") + "/chat/completions"
    if not url.startswith(("https://", "http://localhost", "http://127.0.0.1")):
        raise RuntimeError("LLM_BASE_URL harus https, kecuali untuk localhost")
    content = json.dumps({"model": name, "messages": messages, "max_tokens": max, "temperature": 0.7, **({"reasoning_effort": "medium"} if "muse-ember" in name else {}), **({"tools": tools} if tools else {}), **({"response_format": {"type": "json_schema", "json_schema": {"name": "reply", "strict": True, "schema": schema}}} if schema else {})}).encode()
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
                raise (Refused if e.code in (400, 422) else RuntimeError)(f"LLM menolak permintaan (HTTP {e.code}). Periksa nama model: {name}") from None
        except (urllib.error.URLError, TimeoutError, ConnectionError, ValueError):
            if attempt == 3:
                raise RuntimeError("LLM tidak bisa dihubungi setelah empat kali mencoba") from None
        time.sleep(3 * (attempt + 1))
    u, h = d.get("usage") or {}, PRICES.get(name)
    a, c = u.get("prompt_tokens", 0), u.get("completion_tokens", 0)
    return d["choices"][0]["message"], {"tokens_in": a, "exit": c, "rupiah": round((a * h[0] + c * h[1]) / 1e6, 2) if h else None, "stop_reason": d["choices"][0].get("finish_reason")}


# ---------------------------------------------------------------- answers in a fixed shape
def obj(properties: dict) -> dict:
    return {"type": "object", "additionalProperties": False, "required": list(properties), "properties": properties}


def one_of(names) -> dict:
    return {"type": "string", "enum": list(names)}


def maybe(schema: dict) -> dict:
    return {"anyOf": [schema, {"type": "null"}]}


TEXT = {"type": "string"}


def fit(schema: dict, value, where: str = "", defs: dict | None = None):
    """The value in the shape of the schema: nearby names are snapped, unknown keys dropped, broken optional parts become null. Raises ValueError only for what cannot be saved."""
    defs = schema.get("$defs", defs or {})
    if "$ref" in schema:
        return fit(defs[schema["$ref"].split("/")[-1]], value, where, defs)
    if "anyOf" in schema:
        try:
            return None if value is None else fit(schema["anyOf"][0], value, where, defs)
        except ValueError:
            return None
    if "enum" in schema:
        names, tidy = schema["enum"], lambda x: re.sub(r"[^\w@]+", "_", str(x).strip().lower()).strip("_")
        if value in names:
            return value
        near = {tidy(n): n for n in names}
        close = difflib.get_close_matches(tidy(value), list(near), 1, 0.72) if value not in (None, "") else []
        if close:
            return near[close[0]]
        raise ValueError(f'{where or "jawaban"}: "{value}" tidak ada. Pilih: {", ".join(map(str, names[:30]))}')
    if schema["type"] == "object":
        if not isinstance(value, dict):
            raise ValueError(f"{where or 'jawaban'}: harus objek dengan kunci {', '.join(list(schema['properties'])[:12])}")
        return {k: fit(s, value.get(k), f"{where}.{k}".strip("."), defs) for k, s in schema["properties"].items()}
    if schema["type"] == "array":
        kept = []
        for i, x in enumerate(value if isinstance(value, list) else []):
            try:
                kept.append(fit(schema["items"], x, f"{where}[{i}]", defs))
            except ValueError:
                pass  # one broken item does not spoil the rest
        return kept
    return str(value or "").strip()


NO_SCHEMA: set[str] = set()  # models whose provider turned the schema down in this process


def ask(messages: list, schema: dict, name: str = "", tries: int = 3, max: int = 30000) -> tuple[dict, list[dict]]:
    """One question, one answer in the given shape, and the usage of every attempt."""
    name, used, error = name or model(), [], ""
    for _ in range(tries):
        m = list(messages)
        if name in NO_SCHEMA:
            m[0] = {**m[0], "content": f"{m[0]['content']}\n\nJawab hanya JSON yang sah menurut skema ini:\n{json.dumps(schema, ensure_ascii=False)}"}
        if error:
            m.append({"role": "user", "content": f"Jawaban sebelumnya belum bisa dipakai: {error}. Kirim ulang lengkap."})
        try:
            reply, u = call(m, max=max, name=name, **({} if name in NO_SCHEMA else {"schema": schema}))
        except Refused:
            if name in NO_SCHEMA:
                raise
            NO_SCHEMA.add(name)
            continue
        used.append(u)
        text = reply.get("content") or ""
        try:
            return fit(schema, json.loads(text[text.index("{"):text.rindex("}") + 1])), used
        except ValueError as e:
            error = "JSON tidak terbaca" if isinstance(e, json.JSONDecodeError) or "substring" in str(e) else str(e)[:600]
    raise RuntimeError(f"model tidak memberi jawaban yang bisa dipakai setelah {tries} kali: {error}")
