#!/usr/bin/env python3
"""Pelacak proyek. Status hanya ditulis di file tiket; papan dibuat dari situ.

python3 tools/project.py next     posisi terakhir dan tiket yang siap
python3 tools/project.py board    buat ulang papan tiket, daftar kesalahan, dan status di INDEX.md
python3 tools/project.py check    periksa konsistensi; keluar dengan kode 1 bila ada masalah
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STATUS = ("todo", "doing", "blocked", "tinjau", "done")
SETTLED = ("tinjau", "done")  # tinjau: only the [pemilik] or [lokal] criteria are left
START, END = "<!-- otomatis: mulai -->", "<!-- otomatis: akhir -->"


def read(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    match = re.match(r"---\n(.*?)\n---\n", text, re.S)
    data = {}
    for line in match[1].splitlines() if match else []:
        key, _, value = line.partition(":")
        data[key.strip()] = value.strip()
    return data | {"path": path, "teks": text}


def load(root: Path):
    milestone = [read(p) for p in sorted((root / "milestones").glob("M*.md"))]
    spec = [read(p) for p in sorted((root / "specs").glob("*/SPEC-*.md"))]
    tickets = [read(p) for p in sorted((root / "tickets").glob("*/T-*.md"))]
    return milestone, spec, sorted(tickets, key=lambda t: t.get("id", ""))


def needs(t: dict) -> list[str]:
    return [x.strip() for x in t.get("butuh", "").split(",") if x.strip()]


def ready(tickets: list[dict]) -> list[dict]:
    finished = {t.get("id") for t in tickets if t.get("status") in SETTLED}
    return [t for t in tickets if t.get("status") == "todo" and set(needs(t)) <= finished]


def last_log(root: Path) -> Path | None:
    logs = sorted((root / "logs").glob("[0-9]*.md"))
    return logs[-1] if logs else None


def section(text: str, title: str) -> str:
    match = re.search(rf"^## {re.escape(title)}\n(.*?)(?=^## |\Z)", text, re.S | re.M)
    return match[1].strip() if match else ""


def rel(path: Path, start: Path) -> str:
    return path.relative_to(start).as_posix()


def outputs(root: Path) -> dict[Path, str]:
    milestone, spec, tickets = load(root)
    board = ["# Papan tiket", "", "Dibuat oleh `python3 tools/project.py board`. Jangan disunting; ubah status di file tiket.", ""]
    summarise = ["| Milestone | Isi | Spec | Selesai | Ditinjau |", "|---|---|---|---|---|"]
    for m in milestone:
        has = [t for t in tickets if t.get("milestone") == m["id"]]
        board += [f"## {m['id']}: {m['judul']}", "", "| Tiket | Judul | Spec | Butuh | Status |", "|---|---|---|---|---|"]
        board += [f"| [{t['id']}]({rel(t['path'], root / 'tickets')}) | {t['judul']} | {t['spec']} | {t.get('butuh') or '-'} | {t['status']} |"
                  for t in has]
        board.append("")
        link = ", ".join(f"[{s['id']}]({rel(s['path'], root)})" for s in spec if s.get("milestone") == m["id"])
        review = sum(t["status"] == "tinjau" for t in has)
        summarise.append(f"| [{m['id']}]({rel(m['path'], root)}) | {m['judul']} | {link} | "
                       f"{sum(t['status'] == 'done' for t in has)}/{len(has)} | {review} |")
    log = last_log(root)
    if log:
        summarise += ["", f"Log terakhir: [{log.stem}]({rel(log, root)})"]
    index = (root / "INDEX.md").read_text(encoding="utf-8")
    if START not in index or END not in index:
        raise SystemExit(f"INDEX.md: penanda {START} dan {END} harus ada")
    first, remaining = index.split(START, 1)
    index = first + START + "\n" + "\n".join(summarise) + "\n" + END + remaining.split(END, 1)[1]

    wrong = ["# Kesalahan dan pelajaran", "",
             "Cari kata kunci pekerjaanmu di sini sebelum mulai. Salin [_TEMPLATE.md](_TEMPLATE.md) untuk menambah.",
             "`terbuka` = belum ada pencegah yang terbukti; `dicegah` = sudah menjadi aturan atau tes.", "",
             "Dibuat oleh `python3 tools/project.py board`. Jangan disunting.", "",
             "| # | Pelajaran | Kata kunci | Status |", "|---|---|---|---|"]
    for p in sorted((root / "mistakes").glob("K-*.md")):
        text = p.read_text(encoding="utf-8")
        take = lambda pattern: (re.search(pattern, text, re.M) or ["", "?"])[1]
        wrong.append(f"| [{p.stem[:5]}]({p.name}) | {take(r'^# K-[0-9]+: (.+)$')} | {take(r'^Kata kunci: (.+)$')} | {take(r'^Status: (.+)$')} |")
    return {root / "tickets/README.md": "\n".join(board).rstrip() + "\n",
            root / "mistakes/README.md": "\n".join(wrong) + "\n",
            root / "INDEX.md": index}


def check(root: Path) -> list[str]:
    milestone, spec, tickets = load(root)
    problems = []
    for kind, items, required in (("milestone", milestone, ("id", "judul")),
                                 ("spec", spec, ("id", "judul", "milestone", "status")),
                                 ("tiket", tickets, ("id", "judul", "milestone", "spec", "status"))):
        visible = set()
        for d in items:
            where = rel(d["path"], root)
            missing = [k for k in required if not d.get(k)]
            if missing:
                problems.append(f"{where}: bagian atas kurang {', '.join(missing)}")
            if d.get("id") in visible:
                problems.append(f"{where}: id {d['id']} dipakai dua kali")
            visible.add(d.get("id"))
    if problems:  # the other checks need complete basic data
        return problems

    line_map_m, line_map_s, line_map_t = ({d["id"]: d for d in x} for x in (milestone, spec, tickets))
    for d in spec + tickets:
        where = rel(d["path"], root)
        if d["milestone"] not in line_map_m:
            problems.append(f"{where}: milestone {d['milestone']} tidak ada")
        elif d["path"].parent.name != line_map_m[d["milestone"]]["path"].stem:
            problems.append(f"{where}: harus berada di folder {line_map_m[d['milestone']]['path'].stem}")
        if not d["path"].name.startswith(d["id"] + "-"):
            problems.append(f"{where}: nama file harus diawali {d['id']}-")
    for s in spec:
        if not any(t["spec"] == s["id"] for t in tickets):
            problems.append(f"{rel(s['path'], root)}: belum punya tiket")
    for t in tickets:
        where = rel(t["path"], root)
        if t["status"] not in STATUS:
            problems.append(f"{where}: status \"{t['status']}\" tidak dikenal. Pilih: {', '.join(STATUS)}")
        if t["spec"] not in line_map_s:
            problems.append(f"{where}: {t['spec']} tidak ada")
        elif line_map_s[t["spec"]]["milestone"] != t["milestone"]:
            problems.append(f"{where}: milestone berbeda dengan {t['spec']}")
        for b in needs(t):
            if b not in line_map_t:
                problems.append(f"{where}: butuh {b}, tetapi tiket itu tidak ada")
            elif t["status"] == "done" and line_map_t[b]["status"] != "done":
                problems.append(f"{where}: done, padahal {b} belum done. Pakai tinjau")
            elif t["status"] in ("doing", "tinjau") and line_map_t[b]["status"] not in SETTLED:
                problems.append(f"{where}: {t['status']}, padahal {b} belum tinjau atau done")
        criteria = section(t["teks"], "Kriteria selesai")
        if not re.search(r"^- \[[ x]\] ", criteria, re.M):
            problems.append(f"{where}: kriteria selesai kosong")
        if t["status"] == "done":
            if "- [ ]" in criteria:
                problems.append(f"{where}: done, tetapi masih ada kriteria yang belum dicentang")
        if t["status"] == "tinjau":
            remaining = [b for b in criteria.splitlines() if b.startswith("- [ ]")]
            if any("**[pemilik]**" not in b and "**[lokal]**" not in b for b in remaining):
                problems.append(f"{where}: tinjau, tetapi ada kriteria terbuka yang bukan [pemilik] atau [lokal]")
            if not remaining and all(line_map_t[b]["status"] == "done" for b in needs(t) if b in line_map_t):
                problems.append(f"{where}: semua kriteria sudah dicentang. Ubah status menjadi done")
        if t["status"] in SETTLED and section(t["teks"], "Bukti") in ("", "Belum ada."):
            problems.append(f"{where}: {t['status']}, tetapi bagian Bukti kosong")

    def has_cycle(i, path=()):
        return i in path or any(has_cycle(b, path + (i,)) for b in needs(line_map_t[i]) if b in line_map_t)
    cycles = [i for i in line_map_t if has_cycle(i)]
    if cycles:
        problems.append(f"tickets: saling menunggu tanpa ujung: {', '.join(cycles)}")
    active = [t["id"] for t in tickets if t["status"] == "doing"]
    if len(active) > 1:
        problems.append(f"tickets: hanya boleh satu doing, sekarang {', '.join(active)}")

    for p in sorted((root / "logs").glob("[0-9]*.md")):
        if not re.match(r"\d{4}-\d\d-\d\d-\d\d-[a-z0-9-]+\.md$", p.name):
            problems.append(f"{rel(p, root)}: nama harus YYYY-MM-DD-NN-topik.md")
        if not section(p.read_text(encoding="utf-8"), "Posisi sekarang"):
            problems.append(f"{rel(p, root)}: bagian \"Posisi sekarang\" kosong")
    if not last_log(root):
        problems.append("logs: belum ada log sesi")

    for p in sorted(root.rglob("*.md")):
        if any(x in p.parts for x in ("node_modules", ".venv", "out", "models")):
            continue
        for aim in re.findall(r"\]\(([^)#\s]+)[^)]*\)", p.read_text(encoding="utf-8")):
            if not re.match(r"[a-z]+:", aim) and not (p.parent / aim).exists():
                problems.append(f"{rel(p, root)}: tautan rusak {aim}")
    for p, content in outputs(root).items():
        if not p.exists() or p.read_text(encoding="utf-8") != content:
            problems.append(f"{rel(p, root)}: belum mutakhir. Jalankan: python3 tools/project.py board")
    return problems


def show_next(root: Path) -> str:
    _, _, tickets = load(root)
    log = last_log(root)
    out = [f"LOG TERAKHIR: {rel(log, root)}" if log else "LOG TERAKHIR: belum ada"]
    if log:
        text = log.read_text(encoding="utf-8")
        out += [section(text, "Posisi sekarang"), "", "BELUM / JEBAKAN", section(text, "Belum / jebakan") or "-"]
    for title, items in (("SEDANG DIKERJAKAN", [t for t in tickets if t.get("status") == "doing"]),
                          ("MENUNGGU PEMILIK ATAU LOKAL", [t for t in tickets if t.get("status") == "tinjau"]),
                          ("TERTAHAN", [t for t in tickets if t.get("status") == "blocked"]),
                          ("SIAP DIKERJAKAN", ready(tickets))):
        out += ["", title] + ([f"- {t['id']} {t['judul']} ({rel(t['path'], root)})" for t in items] or ["-"])
    return "\n".join(out)


def main() -> int:
    command = sys.argv[1] if len(sys.argv) == 2 else ""
    if command == "next":
        print(show_next(ROOT))
    elif command == "board":
        for p, content in outputs(ROOT).items():
            p.write_text(content, encoding="utf-8")
        print("Papan diperbarui.")
    elif command == "check":
        problems = check(ROOT)
        print("\n".join(problems) if problems else "Semua konsisten.")
        return bool(problems)
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
