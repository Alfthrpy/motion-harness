"""Timing of each script word, from what Whisper heard or from the provider's per-character times."""
import re
from difflib import SequenceMatcher

import numpy as np


def split(text: str) -> dict:
    """A shown word = a piece between spaces that contains a letter or digit. Loose punctuation attaches to the previous word."""
    shown = []
    for k in text.split():
        if re.search(r"\w", k) or not shown:
            shown.append(k)
        else:
            shown[-1] += " " + k
    return {"tampil": shown}


def plain(word: str) -> str:
    return re.sub(r"[^\w]", "", word, flags=re.U).lower()


def _spoken(word: str, spelling: dict) -> str:
    """The letters actually spoken for one script word."""
    from dalang.judge import canonical
    from dalang.normalize import normalize
    return canonical(normalize(word, spelling or None)) or canonical(word)


def align(text: str, heard: list[tuple[str, float, float]], x: np.ndarray, sr: int, spelling: dict | None = None) -> tuple[list[dict], float]:
    """Match the letters of the script with the letters heard, then fill the gaps evenly.

    Returns the words and the matched share of letters (0-1). A Whisper mishearing only shifts times, it does not change words."""
    shown = split(text)["tampil"]
    spoken = [_spoken(k, spelling or {}) or "a" for k in shown]
    chars = "".join(spoken)
    hd, char_times = "", []
    for w, a, b in heard:
        u = _spoken(w, {})
        hd += u
        char_times += [(a + (b - a) * i / len(u), a + (b - a) * (i + 1) / len(u)) for i in range(len(u))]
    loud = np.flatnonzero(np.abs(x) > 0.02)
    first, last = (loud[0] / sr, loud[-1] / sr) if len(loud) else (0.0, len(x) / sr)
    anchors = {0: first, len(chars): last}
    matched = 0
    for m in SequenceMatcher(None, chars, hd, autojunk=False).get_matching_blocks():
        if m.size < 2 and len(chars) > 3:
            continue
        matched += m.size
        for i in range(m.size):
            anchors.setdefault(m.a + i, char_times[m.b + i][0])
        if m.size:
            anchors.setdefault(m.a + m.size, char_times[m.b + m.size - 1][1])
    k = sorted(anchors)
    v = np.maximum.accumulate(np.clip([anchors[i] for i in k], first, last))
    where = np.interp(np.arange(len(chars) + 1), k, v)
    result, i = [], 0
    for t, u in zip(shown, spoken):
        a, b = float(where[i]), float(where[i + len(u)])
        # the end of a word must not stick to the next word when there is silence between them
        j = i + len(u)
        if j - 1 in anchors and j > i + 1:
            b = min(b, float(where[j - 1]) + max(0.05, (float(where[j - 1]) - a) / max(1, len(u) - 1) * 1.6))
        result.append({"teks": t, "mulai": round(a, 3), "selesai": round(max(b, a + 0.04), 3)})
        i = j
    return tidy(result, x, sr), matched / max(1, len(chars))


def tidy(words: list[dict], x: np.ndarray, sr: int) -> list[dict]:
    """Move the start of a word after silence to where the sound really begins."""
    hop = max(1, int(sr * 0.01))
    n = len(x) // hop
    if n < 3:
        return words
    e = np.sqrt((x[:n * hop].reshape(n, hop) ** 2).mean(1))
    threshold = max(0.004, float(np.percentile(e, 90)) * 0.08)
    quiet = e < threshold
    # the boundary between words moves to the nearest energy valley
    smooth = np.convolve(e, np.ones(3) / 3, "same")
    for p, q in zip(words, words[1:]):
        j = int(q["mulai"] * 100)
        a, b = max(int(p["mulai"] * 100) + 4, j - 9), min(n - 1, j + 9, int(q["selesai"] * 100) - 4)
        if b > a + 2:
            m = a + int(np.argmin(smooth[a:b] + 0.02 * np.abs(np.arange(a, b) - j) / 9 * smooth.max()))
            if smooth[m] < smooth[min(j, n - 1)] * 0.6:
                if p["selesai"] > m / 100 - 0.06:
                    p["selesai"] = round(m / 100, 3)
                q["mulai"] = round(m / 100, 3)
    for k in words:
        # a long silence inside one word means the pause was counted too: pick the longer side
        a, b = int(k["mulai"] * 100), min(n, int(k["selesai"] * 100))
        j = a
        while j < b:
            if not quiet[j]:
                j += 1
                continue
            m = j
            while m < b and quiet[m]:
                m += 1
            if m - j >= (8 if j - a > 3 else 2):
                if b - m >= j - a and b - m >= 3:
                    k["mulai"] = round(m / 100, 3)
                elif j - a >= 3:
                    k["selesai"] = round(j / 100, 3)
                    break
            j = m
    for a, b in zip(words, words[1:]):
        a["selesai"] = round(min(a["selesai"], max(b["mulai"], a["mulai"] + 0.02)), 3)
    return words


def from_characters(text: str, chars: list[str], starts: list[float], ends: list[float]) -> list[dict]:
    """Assemble word times from per-character times. The provider's characters must equal the text that was sent."""
    if "".join(chars) != text:
        m = SequenceMatcher(None, text, "".join(chars), autojunk=False).get_matching_blocks()
        index_map = {b.a + i: b.b + i for b in m for i in range(b.size)}
    else:
        index_map = {i: i for i in range(len(text))}
    result, i = [], 0
    for k in split(text)["tampil"]:
        a = re.compile(r"\s+".join(map(re.escape, k.split()))).search(text, i)
        i = a.end()
        indexes = [index_map[j] for j in range(a.start(), a.end()) if j in index_map and text[j].isalnum()] or [index_map[j] for j in range(a.start(), a.end()) if j in index_map]
        if not indexes:
            t = result[-1]["selesai"] if result else 0.0
            result.append({"teks": k, "mulai": t, "selesai": t + 0.05})
            continue
        result.append({"teks": k, "mulai": round(starts[indexes[0]], 3), "selesai": round(max(ends[indexes[-1]], starts[indexes[0]] + 0.04), 3)})
    return result
