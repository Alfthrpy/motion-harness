import json

import pytest
from stage import modules, characters
from stage.environment import ROOT

GOOD = "export function build(api, data) { const { THREE, group } = api; const m = new THREE.Mesh(new THREE.BoxGeometry(1,1,1), new THREE.MeshBasicMaterial({color:'#f00'})); group.add(m); return { draw(t) { m.position.set(Math.sin(t), 1, 0); } }; }"
CONTENT = "return { draw(t) {} }; }"


@pytest.mark.parametrize("evil", [
    "fetch('https://contoh.id')", "new WebSocket('wss://x')", "new XMLHttpRequest()", "import('https://x/y.js')", "navigator.sendBeacon('/x')", "new RTCPeerConnection()",
    "window['fe'+'tch']('/x')", "globalThis.x = 1", "[].constructor.constructor('return 1')()", "eval('1')", "document.cookie", "Math.random()", "Date.now()", "performance.now()", "setTimeout(()=>{}, 1)", "localStorage.a = 1",
])
def test_forbidden(evil):
    assert modules.check_code("export function build(api, data) { " + evil + "; " + CONTENT)


def test_words_in_comments_are_allowed():
    assert modules.check_code("// tanpa fetch dan window\n" + GOOD) == []


def _trial(code, name):
    f = ROOT / "modules" / f"_tes_{name}.js"
    f.parent.mkdir(exist_ok=True)
    f.write_text(code, "utf8")
    try:
        return modules.trial(f, {}, "uji@1")
    finally:
        f.unlink()


def test_passes_in_browser():
    h = _trial(GOOD, "baik")
    assert h["passed"], h


@pytest.mark.parametrize("name,code,search", [
    ("menumpuk", GOOD.replace("m.position.set(Math.sin(t), 1, 0)", "m.position.x += 0.1; m.position.y = 1"), "urutannya dibalik"),
    ("vanishes", GOOD.replace("group.add(m);", ""), "tidak terlihat"),
    ("tenggelam", GOOD.replace("Math.sin(t), 1, 0", "Math.sin(t), 0.1, 0"), "tenggelam"),
    ("kecil", GOOD.replace("BoxGeometry(1,1,1)", "BoxGeometry(0.02,0.02,0.02)"), "nyaris tidak terlihat"),
    ("salah", GOOD.replace("Math.sin(t)", "tidakAda(t)"), "tidakAda"),
    ("tanpa_gambar", "export function build() { return {}; }", "draw"),
    ("abadi", GOOD.replace("m.position.set(Math.sin(t), 1, 0)", "while (true) {}"), "detik"),
])
def test_defects_are_caught(name, code, search):
    h = _trial(code, name)
    assert not h["passed"] and search in " ".join(h["error"]), h


@pytest.mark.parametrize("attack", ["fetch('https://example.com/')", "fetch('http://1.1.1.1/')", "fetch('/.env')", "fetch('/.git/config')", "fetch('/../../etc/passwd')", "import('https://example.com/a.js')", "new Promise((y, n) => { const s = new WebSocket('wss://example.com'); s.onopen = y; s.onerror = () => n(1); })"])
def test_browser_is_offline(attack):
    """Even if the forbidden list is bypassed, the browser still refuses."""
    h = _trial("export async function build(api) { let ok = false; try { const r = await " + attack + "; ok = r?.ok !== false; } catch {} if (ok) throw new Error('BOCOR'); throw new Error('TERTAHAN'); }", "serang" + str(abs(hash(attack)))[:6])
    assert h["error"] == ["TERTAHAN"], h


def test_gesture_out_of_range():
    with pytest.raises(modules.ModuleError, match="di luar batas"):
        modules.create_gesture("patah", [{"duration": 0.3, "head": {"turn": 400}}], "kepala berputar penuh")


def test_characters():
    for f in (ROOT / "characters").glob("*.json"):
        assert characters.check(json.loads(f.read_text("utf8"))) == [], f.name
    assert characters.extra_character(7) == characters.extra_character(7) != characters.extra_character(8)
    k = json.loads((ROOT / "characters/raka@1.json").read_text("utf8"))
    k["head"]["radius"], k["color"]["skin"] = 2, "coklat"
    g = characters.check(k)
    assert "head.radius: 2 di luar batas 0.22 sampai 0.36" in g and any("bukan warna" in x for x in g)
