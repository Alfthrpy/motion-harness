"""The stage as a small world (SPEC-025): who stands where, who holds what, who is still here. No LLM and no pictures in this file.

play() performs what the model asked for and repairs what cannot happen; choose_shots() picks the camera. What the measurements say against a choice comes back as a penalty, and the choice is made again.
"""
import re
from collections import Counter
from itertools import product
from math import cos, hypot, pi, radians, sin

from .direction import DISHES

GAP_MIN, GAP_MAX, REACH = 0.9, 1.9, 0.9
ENTITY = ("stand", "sit")  # points where a person can be
DEEDS = {"come_in": "masuk dari luar", "walk": "berjalan ke titik atau orang (to)", "leave": "pergi keluar", "sit": "duduk", "stand": "bangkit", "take": "mengambil benda (prop), boleh dari tangan orang", "put": "menaruh benda yang dipegang (prop) di meja (to)",
         "give": "menyerahkan benda yang dipegang (prop) kepada orang (to)", "eat": "memakan benda yang dipegang", "show": "mengangkat benda yang dipegang supaya terlihat", "use": "memakai benda yang dipegang: memutar kunci, mengutak-atik, mengelap; to = hal di ruangan yang dikerjakan, misalnya pintu", "hide": "menyembunyikan benda yang dipegang ke belakang badan"}
PROP_MOTIONS = {  # made by the hand that holds the prop
    "show": {"name": "show_prop", "steps": [{"duration": 0.4, "hand_right": {"side": 0.4, "top": -0.12, "front": 0.7}, "body": {"lean": 0.1}}, {"duration": 1.9, "hand_right": {"side": 0.4, "top": -0.1, "front": 0.72}}]},
    "use": {"name": "use_prop", "steps": [{"duration": 0.4, "hand_right": {"side": 0.1, "top": -0.1, "front": 0.85}, "head": {"lift": -12}}, {"duration": 0.35, "hand_right": {"side": 0.4, "top": 0.0, "front": 0.85}}, {"duration": 0.35, "hand_right": {"side": -0.05, "top": -0.15, "front": 0.85}}, {"duration": 0.35, "hand_right": {"side": 0.35, "top": 0.0, "front": 0.85}}]},
    "hide": {"name": "hide_prop", "steps": [{"duration": 0.3, "hand_right": {"side": 0.5, "top": -0.8, "front": -0.5}, "body": {"lean": -0.1}}, {"duration": 1.5, "hand_right": {"side": 0.3, "top": -0.8, "front": -0.6}}]}}
SECONDS = {"take": 1.1, "put": 1.0, "give": 1.2, "eat": 2.4, "sit": 0.8, "stand": 0.7, "show": 2.4, "use": 1.7, "hide": 1.4}
STAGING = {"terlalu_rapat", "kepala_bertabrakan", "pembicara_tidak_ada", "benda_terlalu_jauh", "beri_terlalu_jauh", "wajah_tertutup"}
SERIOUS = STAGING | {"wajah_terpotong", "benda_tak_terlihat", "pembicara_membelakangi", "depan_penuh"}


def spots(points: dict) -> dict[str, tuple[float, float]]:
    return {n: (v["pos"][0], v["pos"][2]) for n, v in points.items() if v["kind"] in ENTITY}


def surfaces(points: dict) -> dict[str, tuple[float, float]]:
    return {n: (v["pos"][0], v["pos"][2]) for n, v in points.items() if v["kind"] == "surface"}


def sights(points: dict) -> dict[str, tuple[float, float]]:
    """Things on the wall or floor that people work on or look at: a door, a board."""
    return {n: (v["pos"][0], v["pos"][2]) for n, v in points.items() if v["kind"] == "look"}


def away(a, b) -> float:
    return hypot(a[0] - b[0], a[1] - b[1])


def in_furniture(obstacles: list, x: float, z: float, slack: float) -> bool:
    """The same test as hitsFurniture in engine/route.js."""
    for hx, hz, h, w, d, *y in obstacles:
        if y and y[0] > 0.5:
            continue
        a, dx, dz = radians(h), x - hx, z - hz
        u, v = dx * cos(a) - dz * sin(a), dx * sin(a) + dz * cos(a)
        if abs(u) < w / 2 + slack and abs(v) < d / 2 + slack:
            return True
    return False


def foothold(room: dict, here, goal, reach: float, people: list):
    """The same search as createFoothold in engine/route.js: where someone can stand to reach the goal without leaning on anyone."""
    b = room.get("bounds")
    for space in (0.95, 0.78):
        if away(here, goal) <= reach and all(away(o, here) >= space for o in people):
            return here
        found = []
        for k in range(int((reach - 0.45) / 0.1 + 1e-6) + 1):
            for i in range(24):
                r, a = 0.45 + 0.1 * k, i / 24 * 2 * pi
                p = (goal[0] + sin(a) * r, goal[1] + cos(a) * r)
                if b and not (b[0] + 0.25 <= p[0] <= b[1] - 0.25 and b[2] + 0.25 <= p[1] <= b[3] - 1):
                    continue
                if not in_furniture(room.get("obstacles") or [], *p, 0.16) and all(away(o, p) >= space for o in people):
                    found.append((away(p, here) + abs(r - 0.7) * 0.5, p))
        if found:
            return min(found)[1]
    return None


def start_places(wish: dict, points: dict, penalty: dict) -> dict:
    """Starting points close to what was asked, far enough apart to read both faces and near enough to talk."""
    S, people = spots(points), [n for n, p in wish.items() if p != "outside"]
    best, cost = None, 1e9
    for combo in product(S, repeat=len(people)):
        if len(set(combo)) < len(combo):
            continue
        c = sum(0 if p == wish[n] else 1.0 + 0.25 * away(S[p], S[wish[n]]) + 1.5 * (points[p]["kind"] != points[wish[n]]["kind"]) for n, p in zip(people, combo))
        gaps = [away(S[a], S[b]) for i, a in enumerate(combo) for b in combo[i + 1:]]
        c += sum(8 * max(0, GAP_MIN - g) + (4 if g < 0.74 else 0) for g in gaps) + 1.2 * max(0, min(gaps, default=0) - 2.6)
        c += 0.8 * sum(abs(S[a][0] - S[b][0]) < 0.35 for i, a in enumerate(combo) for b in combo[i + 1:])  # one behind the other hides a face
        c += sum(v for key, v in penalty.items() if key[0] == "start" and key[1] <= set(zip(people, combo)))
        if c < cost:
            best, cost = dict(zip(people, combo)), c
    return {n: (best or wish).get(n, "outside") for n in wish}


class World:
    def __init__(self, start: dict, props: dict, points: dict, penalty: dict | None = None, room: dict | None = None):
        self.room = room or {}
        self.arm = self.room.get("arms") or {}  # arm length per person, as in the engine
        self.points, self.S, self.T, self.penalty = points, spots(points), surfaces(points), penalty or {}
        self.sights, self.kinds = sights(points), {b: v.get("kind", b) for b, v in props.items()}
        self.pos = {n: None if p == "outside" else self.S[p] for n, p in start.items()}
        self.spot = {n: None if p == "outside" else p for n, p in start.items()}
        self.seated = {n: p != "outside" and points[p]["kind"] == "sit" for n, p in start.items()}
        self.held = {n: [] for n in start}
        self.at, self.gone, self.repairs = {}, set(), []
        for b, v in props.items():
            if v.get("held_by") in self.held and len(self.held[v["held_by"]]) < 2:
                self.held[v["held_by"]].append(b)
            else:
                self.at[b] = v.get("at") or next(iter(self.T), None)

    def note(self, where, text):
        self.repairs.append(f"baris {where}: {text}")

    def holder(self, prop):
        return next((n for n, B in self.held.items() if prop in B), None)

    def present(self) -> list[str]:
        return [n for n, p in self.pos.items() if p is not None]

    def free(self, name, near, row, kind="stand", slack=0.74):
        """The free point closest to a place; points that measured badly cost more."""
        others = [p for n, p in self.pos.items() if n != name and p is not None]
        C = [(away(p, near) + self.penalty.get(("walk", row, name, n), 0), n) for n, p in self.S.items() if self.points[n]["kind"] == kind and all(away(p, q) >= slack for q in others)]
        return min(C)[1] if C else None

    def move(self, name, to):
        """Where a person ends up. To a person or prop the engine stops a step short."""
        here = self.pos[name]
        if to in self.S:
            self.pos[name], self.spot[name] = self.S[to], to
        else:
            others = [p for n, p in self.pos.items() if n not in (name, to) and p]
            if to in self.pos:
                goal = self.pos[to]
                k = max(0, 1 - min(1, self.arm.get(name, 0.5) + 0.5) / (away(goal, here) or 1))
                spot = (here[0] + (goal[0] - here[0]) * k, here[1] + (goal[1] - here[1]) * k)
                if in_furniture(self.room.get("obstacles") or [], *spot, 0.12) or any(away(o, spot) < 0.85 for o in others):
                    spot = foothold(self.room, here, goal, 1.1, [*others, goal]) or spot
            else:
                goal = self.T[to] if to in self.T else self.place(to)
                spot = foothold(self.room, here, goal, self.arm.get(name, 0.6) + 0.4, others) or here
            self.pos[name], self.spot[name] = spot, None
        return away(here, self.pos[name])

    def limit(self, name: str) -> float:
        """How far this person can take something from, as in Actor.reach."""
        return self.arm.get(name, 0.5) + 0.53

    def place(self, prop):
        h = self.holder(prop)
        return self.pos[h] if h else self.T.get(self.at.get(prop), (0, 0))

    def door(self):
        from .direction import _door
        return self.S.get(_door(self.points), (0, 0))


def deed(W: World, row: int, d: dict, last_use: dict, early: bool = False) -> list[tuple[dict, float]]:
    """One wish as engine actions with their seconds; whatever must happen first comes first."""
    who, do, prop, to, out = d["who"], d["do"], d.get("prop"), d.get("to"), []

    def act(seconds, **a):
        out.append(({"who": who, **a}, seconds))

    def walk(goal):
        if W.seated[who]:
            act(SECONDS["stand"], do="stand")
            W.seated[who] = False
        if goal in W.pos and W.penalty.get(("walk", row, who, goal), 0) > 0:
            beside = W.free(who, W.pos[goal], row, slack=GAP_MIN)
            goal = beside if beside and away(W.S[beside], W.pos[goal]) < 1.6 else goal
        act(0.5 + 0.8 * W.move(who, goal) + W.penalty.get(("slow", row), 0), do="walk", to=goal)

    def make_room(prop):
        """Two people do not fit in front of one thing: whoever stands there without business steps aside first."""
        goal = W.place(prop) if prop in W.at else W.T[prop]
        for n in W.present():
            if n != who and not W.seated[n] and away(W.pos[n], goal) < 1.15 and away(W.pos[who], goal) > REACH:
                S = [(away(p, W.pos[n]) + W.penalty.get(("walk", row, n, x), 0), x) for x, p in W.S.items() if W.points[x]["kind"] == "stand" and 1.2 <= away(p, goal) < 3.2 and all(away(p, q) >= GAP_MIN for m, q in W.pos.items() if m != n and q)]
                if S:
                    aside = min(S)[1]
                    out.append(({"who": n, "do": "walk", "to": aside}, 0.45 + 0.75 * W.move(n, aside)))
                    W.note(row, f"{n} minggir ke {aside} supaya {who} sampai ke {prop}")

    def drop(reason):
        W.note(row, f"{who} {do} {prop or to or ''} dilewati: {reason}".replace("  ", " "))
        return out
    if who in W.gone:
        return drop("sudah pergi")
    if W.pos[who] is None:
        if do == "leave":
            return out
        W.pos[who], W.spot[who] = W.door(), None
        goal = to if do in ("come_in", "walk") and to in W.S and W.points[to]["kind"] == "stand" and all(away(W.S[to], p) >= 0.74 for n, p in W.pos.items() if n != who and p) else None
        partner = next((W.pos[n] for n in W.present() if n != who), W.door())
        goal = goal or W.free(who, partner, row, slack=GAP_MIN) or W.free(who, W.door(), row)
        if not goal:
            goal = next((n for n in W.present() if n != who), None)
        if goal:
            act(0.9 + 0.75 * W.move(who, goal), do="walk", to=goal)
        if do in ("come_in", "walk"):
            return out
        W.note(row, f"{who} disuruh masuk dulu")
    if do == "come_in":
        return out
    if do == "leave":
        if row < last_use.get(who, -1):
            return drop(f"masih dibutuhkan sampai baris {last_use[who]}")
        if W.seated[who]:
            act(SECONDS["stand"], do="stand")
        act(1.6, do="walk", to="outside")
        W.pos[who], W.spot[who] = None, None
        W.gone.add(who)
        return out
    if do == "walk":
        if to == who or to is None or to == W.spot[who]:
            return drop("sudah di situ")
        if to in W.pos:
            if W.pos[to] is None:
                return drop(f"{to} tidak ada di tempat")
            if away(W.pos[to], W.pos[who]) < 1.1:
                return drop("sudah dekat")
            walk(to)
        elif to in W.S:
            busy = any(away(W.S[to], p) < 0.74 for n, p in W.pos.items() if n != who and p) or W.penalty.get(("walk", row, who, to), 0) > 0 or W.points[to]["kind"] != "stand"
            goal = W.free(who, W.S[to], row) if busy else to
            if not goal or goal == W.spot[who]:
                return drop("tidak ada tempat kosong di dekat situ")
            if goal != to:
                W.note(row, f"{who} berjalan ke {goal}, bukan {to}")
            walk(goal)
        elif to in W.at or W.holder(to):
            walk(to)
        else:
            return drop("tujuan tidak dikenal")
        return out
    if do == "sit":
        if W.seated[who]:
            return drop("sudah duduk")
        seat = W.free(who, W.S[to] if to in W.S else W.pos[who], row, "sit", 0.55)
        if not seat:
            return drop("tidak ada tempat duduk kosong")
        if away(W.S[seat], W.pos[who]) > 0.3:
            walk(seat)
        act(SECONDS["sit"], do="sit", at=seat)
        W.seated[who] = True
        return out
    if do == "stand":
        if not W.seated[who]:
            return drop("sudah berdiri")
        act(SECONDS["stand"], do="stand")
        W.seated[who] = False
        return out
    # from here on a prop is involved
    if prop is None and len(W.held[who]) == 1:
        prop = W.held[who][0]
    if prop is None or (prop not in W.at and not W.holder(prop)):
        return drop("bendanya tidak ada")
    owner = W.holder(prop)
    if do == "give":
        to = to if to in W.pos and to != who else next((n for n in W.present() if n != who), None)
        if not to or W.pos[to] is None:
            return drop("penerimanya tidak ada")
        if owner == to:
            return drop(f"{to} sudah memegangnya")
        if len(W.held[to]) >= 2:
            return drop(f"kedua tangan {to} penuh")
    if do == "put" and owner != who:
        return drop("tidak sedang memegangnya")
    if do == "take" and owner == who:
        return drop("sudah memegangnya")
    if owner != who:  # everything else needs the prop in hand
        if len(W.held[who]) >= 2:
            extra = W.held[who][0]
            table = min(W.T, key=lambda n: away(W.T[n], W.pos[who]), default=None)
            if not table:
                return drop("kedua tangan penuh")
            act(SECONDS["put"] + max(0, away(W.T[table], W.pos[who]) - REACH) * 0.75, do="put", prop=extra, at=table)
            W.held[who].remove(extra)
            W.at[extra] = table
            W.note(row, f"{who} menaruh {extra} dulu karena tangannya penuh")
        if away(W.place(prop), W.pos[who]) > W.limit(who):
            if not owner:
                make_room(prop)
            walk(owner or prop)
        act(SECONDS["take"], do="take", prop=prop, **({"from": owner} if owner else {}))
        if owner:
            W.held[owner].remove(prop)
        W.at.pop(prop, None)
        W.held[who].append(prop)
        if do != "take":
            W.note(row, f"{who} mengambil {prop} dulu")
    if do == "give":
        if away(W.pos[to], W.pos[who]) > 1.15:
            if W.penalty.get(("walk", row, who, to), 0) > 0 and W.penalty.get(("walk", row, to, who), 0) == 0 and not W.seated[to]:
                out.append(({"who": to, "do": "walk", "to": who}, 0.5 + 0.8 * W.move(to, who) + W.penalty.get(("slow", row), 0)))  # too crowded over there: the other one comes here
            else:
                walk(to)
        act(SECONDS["give"], do="give", prop=prop, to=to)
        W.held[who].remove(prop)
        W.held[to].append(prop)
    elif do == "put":
        table = to if to in W.T else min(W.T, key=lambda n: away(W.T[n], W.pos[who]), default=None)
        if not table:
            return drop("tidak ada tempat menaruh")
        if away(W.T[table], W.pos[who]) > W.limit(who):
            make_room(table)
            walk(table)
        act(SECONDS["put"], do="put", prop=prop, at=table)
        W.held[who].remove(prop)
        W.at[prop] = table
    elif do == "eat":
        act(SECONDS["eat"], do="eat", prop=prop)
        if W.kinds.get(prop, prop) not in DISHES:
            W.held[who].remove(prop)
    elif do in PROP_MOTIONS:
        if do == "use" and to in W.sights:  # a key is turned at the door, not in the air
            goal = W.free(who, W.sights[to], row)
            if goal and goal != W.spot[who] and away(W.S[goal], W.sights[to]) < away(W.pos[who], W.sights[to]) - 0.2:
                walk(goal)
            act(0.25, do="look", to=to)
        act(SECONDS[do], do=PROP_MOTIONS[do], prop=prop)
    return out


def goes_anyway(later: list[dict], who: str) -> bool:
    """A walk right before a deed that brings its own walk would make the person zigzag."""
    d = next((d for d in later if d["who"] == who), None)
    return bool(d) and (d["do"] in ("walk", "take", "give", "put", "sit", "leave") or d["do"] == "use" and bool(d.get("to")))


def once(L: list[dict]) -> list[dict]:
    """One moment, one errand per prop: what is taken or put down twice, or used again after it was put down, was a second plate the writer imagined."""
    done, kept = set(), []
    for d in L:
        who, do, prop = d["who"], d["do"], d.get("prop")
        if prop and ((who, do, prop) in done or (do in PROP_MOTIONS and (who, "put", prop) in done)):
            continue
        done.add((who, do, prop))
        kept.append(d)
    return kept


def play(rows: list[dict], wishes: dict, start: dict, props: dict, points: dict, penalty: dict | None = None, room: dict | None = None) -> tuple[list[dict], list[str]]:
    """The scene line by line. rows: {"who", "text"} or {"note"}. Returns one or more shots-to-be per row: {"row", "deeds": [(action, start, seconds)], "need", "present", "holding", ...} and the repairs."""
    wishes = {i: once(L) for i, L in wishes.items()}
    W, out, people = World(start, props, points, penalty, room), [], list(start)
    last_use = {}
    for i, r in enumerate(rows):
        for n in [r.get("who"), *(d["who"] for d in wishes.get(i, []) if d["do"] != "leave"), *(d.get("to") for d in wishes.get(i, []) if d["do"] in ("give", "walk"))]:
            if n in people:
                last_use[n] = i
    leaving = {}
    for i, L in wishes.items():  # leaving too early moves to after the last thing that person does
        for d in L:
            if d["do"] == "leave" and i < last_use.get(d["who"], -1):
                leaving[d["who"]] = last_use[d["who"]]
                W.note(i, f"{d['who']} baru pergi sesudah baris {last_use[d['who']]}, karena masih bicara atau dibutuhkan")

    def silent(row):
        """A moment without words before this row: the previous silent one, or a new one."""
        if out and out[-1]["silent"] and out[-1]["need"] < 3:
            return out[-1]
        out.append({"row": row, "silent": True, "deeds": [], "need": 0.0, "clock": {}, "made": True})
        return out[-1]

    def put_in(shot, steps):
        """One person's deeds follow each other; a deed also waits for whoever last handled its prop, and for the person it goes to."""
        clock = shot["clock"]
        for a, seconds in steps:
            waits = [clock.get(a["who"], 0.0), *(clock.get(n, 0.0) for n in (a.get("to") if a["do"] == "give" else None, a.get("from"), *((x["who"] for x, _, _ in shot["deeds"]) if a["do"] == "walk" and a["to"] not in people else ())) if n), *(t + n for x, t, n in shot["deeds"] if a.get("prop") and x.get("prop") == a["prop"])]
            begin = max(waits)
            shot["deeds"].append((a, round(begin, 2), seconds))
            for n in {a["who"], a.get("to") if a["do"] == "give" else None, a.get("from")} - {None}:
                clock[n] = begin + seconds
            a.pop("from", None)
            shot["need"] = max(shot["need"], begin + seconds)

    for i, r in enumerate(rows):
        speaker, L = r.get("who"), [d for d in wishes.get(i, []) if not (d["do"] == "leave" and d["who"] in leaving)]
        L = [d for n, d in enumerate(L) if not (d["do"] == "walk" and W.pos.get(d["who"]) is not None and goes_anyway(L[n + 1:], d["who"]))]
        if speaker and W.pos.get(speaker, 0) is None and speaker not in W.gone:  # whoever speaks is in the room
            mine = next((d for d in L if d["who"] == speaker and d["do"] in ("come_in", "walk")), None)
            L = [d for d in L if d is not mine]
            shot = silent(i)
            put_in(shot, deed(W, i, mine or {"who": speaker, "do": "come_in"}, last_use))
            shot["present"] = W.present()
        steps = [s for d in L for s in deed(W, i, d, last_use)]
        if speaker:
            # a chain that is longer than the sentence happens before it; only its last deed lands inside
            ready, room = [], 0.4 * len(r["text"].split())
            while len(steps) > 1 and sum(x for _, x in steps) > room:
                ready.append(steps.pop(0))
            if ready:
                shot = silent(i)
                put_in(shot, ready)
                shot["present"] = W.present()
        shot = {"row": i, "silent": not speaker, "deeds": [], "need": 0.0, "clock": {}, "made": False}
        out.append(shot)
        put_in(shot, steps)
        everyone = set(W.present()) | {a["who"] for a, _, _ in shot["deeds"]}
        shot["present"] = [n for n in people if n in everyone]
        shot["holding"] = {n: list(B) for n, B in W.held.items() if B}
        for n in [n for n, k in leaving.items() if k == i]:
            goodbye = {"row": i, "silent": True, "deeds": [], "need": 0.0, "clock": {}, "made": True, "present": W.present(), "holding": {}}
            put_in(goodbye, deed(W, i, {"who": n, "do": "leave"}, last_use))
            out.append(goodbye)
    for s in out:
        s.setdefault("present", W.present())
        s.setdefault("holding", {})
    return [s for s in out if not (s["made"] and not s["deeds"])], W.repairs


# ---------------------------------------------------------------- camera
def shot_options(s: dict) -> list[tuple[str, float]]:
    """Shots that tell this moment, best first, with the cost of settling for a later one. s: present, speaker, listener, show, weight, silent, deeds, opening."""
    here, a, b = s["present"], s.get("speaker"), s.get("listener")
    a = a if a in here else None
    b = b if b in here and b != a else next((n for n in here if n != a), None)
    two = [f"two_{x}_{y}" for x, y in ((a, b), (b, a)) if x and y]
    verbs = {d["do"] if isinstance(d["do"], str) else "prop": d for d, _, _ in s.get("deeds") or []}
    mover = next((verbs[v]["who"] for v in ("walk", "sit", "stand") if v in verbs), None)
    handler = next((verbs[v]["who"] for v in ("take", "put", "eat", "prop") if v in verbs), None)
    place = any(d["do"] == "look" for d, _, _ in s.get("deeds") or [])  # something in the room is being worked on
    if "give" in verbs or ("take" in verbs and s.get("from_hand")):
        x, y = (verbs["give"]["who"], verbs["give"]["to"]) if "give" in verbs else (verbs["take"]["who"], s["from_hand"])
        L = [f"two_{x}_{y}", f"two_{y}_{x}", f"medium_{x}", f"medium_{y}", "wide"]
    elif s.get("opening"):
        L = ["wide", *two] if mover or len(here) != 2 else [*two, "wide"]
        L += [f"full_{a}", f"medium_{a}"]
    elif place and s["silent"] and handler:
        L = ["wide", f"full_{handler}", *two, f"medium_{handler}"]
    elif mover and handler and s["silent"]:  # the one with business, not the one who steps aside
        L = [f"full_{handler}", *two, f"medium_{handler}", "wide"]
    elif mover and s["silent"]:
        L = [f"full_{mover}", *two, "wide", f"medium_{mover}"]
    elif handler or s.get("show") == "hands":
        x = handler or a or b
        L = [f"medium_{x}", *two, f"full_{x}", "wide"]
    elif s["silent"]:
        x = a or b
        L = [f"extreme_close_{x}", f"close_{x}", f"medium_{x}"] if s.get("weight") == "peak" else [f"close_{x}", f"medium_{x}", *two]
        L = [*two, "wide", f"medium_{x}"] if s.get("show") == "both" and two else L
    elif s.get("show") == "listener" and b:
        L = [f"close_{b}", f"medium_{b}", *([f"shoulder_{a}_{b}"] if a else []), *two]
    elif s.get("show") == "both" and two:
        L = [*two, *([f"shoulder_{b}_{a}"] if a else []), f"medium_{a}" if a else "wide"]
    elif a:
        over = [f"shoulder_{b}_{a}"] if b else []
        L = {"peak": [f"close_{a}", f"extreme_close_{a}", f"medium_{a}", *over], "strong": [f"close_{a}", f"medium_{a}", *over, *two]}.get(s.get("weight"), [f"medium_{a}", *over, f"close_{a}", *two[:1]])
        L += [f"full_{a}"]
    else:
        L = [*two, "wide"]
    L = [x for x in dict.fromkeys(L) if "None" not in x]
    return [(x, 0.55 * i) for i, x in enumerate(L or ["wide"])]


def choose_shots(S: list[dict], penalty: dict | None = None, width: int = 80) -> list[str]:
    """The cheapest sequence: what each moment wants, minus boring repetition, minus what measured badly."""
    penalty, limit = penalty or {}, max(2, int(0.3 * len(S)))
    beam = [(0.0, [])]
    for s in S:
        grown = []
        for cost, path in beam:
            used = Counter(path)
            for name, base in shot_options(s):
                c = cost + base + penalty.get((s["key"], name), 0)
                c += 2.2 if path and path[-1] == name else 0
                c += 0.5 if len(path) > 1 and path[-2] == name else 0
                c += 1.0 if len(path) > 3 and path[-4:-1:2][-1:] == [name] and path[-4:][0] == name else 0
                c += 2.5 * max(0, used[name] + 1 - limit) + 0.12 * used[name]
                c += 1.5 if name.startswith("extreme") and any(x.startswith("extreme") for x in path) else 0
                grown.append((c, [*path, name]))
        beam = sorted(grown, key=lambda x: x[0])[:width]
    return beam[0][1] if beam else []


def weigh(findings: list[dict]) -> float:
    return sum(3 if f["kind"] in SERIOUS else 1 for f in findings)


def line_number(where: str | None) -> tuple[int, int]:
    m = re.match(r"scenes\[(\d+)\]\.lines\[(\d+)\]", where or "")
    return (int(m[1]), int(m[2])) if m else (0, 0)
