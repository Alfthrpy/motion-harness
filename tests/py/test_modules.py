import json

import pytest
from stage import modules, characters
from stage.environment import AKAR

BAIK = "export function bangun(alat, isi) { const { THREE, grup } = alat; const m = new THREE.Mesh(new THREE.BoxGeometry(1,1,1), new THREE.MeshBasicMaterial({color:'#f00'})); grup.add(m); return { gambar(t) { m.position.set(Math.sin(t), 1, 0); } }; }"
ISI = "return { gambar(t) {} }; }"


@pytest.mark.parametrize("jahat", [
    "fetch('https://contoh.id')", "new WebSocket('wss://x')", "new XMLHttpRequest()", "import('https://x/y.js')", "navigator.sendBeacon('/x')", "new RTCPeerConnection()",
    "window['fe'+'tch']('/x')", "globalThis.x = 1", "[].constructor.constructor('return 1')()", "eval('1')", "document.cookie", "Math.random()", "Date.now()", "performance.now()", "setTimeout(()=>{}, 1)", "localStorage.a = 1",
])
def test_larangan(jahat):
    assert modules.periksa_kode("export function bangun(alat, isi) { " + jahat + "; " + ISI)


def test_kata_di_komentar_boleh():
    assert modules.periksa_kode("// tanpa fetch dan window\n" + BAIK) == []


def _uji(kode, nama):
    f = AKAR / "modules" / f"_tes_{nama}.js"
    f.parent.mkdir(exist_ok=True)
    f.write_text(kode, "utf8")
    try:
        return modules.uji(f, {}, "uji@1")
    finally:
        f.unlink()


def test_lolos_di_peramban():
    h = _uji(BAIK, "baik")
    assert h["lolos"], h


@pytest.mark.parametrize("nama,kode,cari", [
    ("menumpuk", BAIK.replace("m.position.set(Math.sin(t), 1, 0)", "m.position.x += 0.1; m.position.y = 1"), "urutannya dibalik"),
    ("hilang", BAIK.replace("grup.add(m);", ""), "tidak terlihat"),
    ("tenggelam", BAIK.replace("Math.sin(t), 1, 0", "Math.sin(t), 0.1, 0"), "tenggelam"),
    ("kecil", BAIK.replace("BoxGeometry(1,1,1)", "BoxGeometry(0.02,0.02,0.02)"), "nyaris tidak terlihat"),
    ("salah", BAIK.replace("Math.sin(t)", "tidakAda(t)"), "tidakAda"),
    ("tanpa_gambar", "export function bangun() { return {}; }", "gambar"),
    ("abadi", BAIK.replace("m.position.set(Math.sin(t), 1, 0)", "while (true) {}"), "detik"),
])
def test_cacat_tertangkap(nama, kode, cari):
    h = _uji(kode, nama)
    assert not h["lolos"] and cari in " ".join(h["galat"]), h


@pytest.mark.parametrize("serang", ["fetch('https://example.com/')", "fetch('http://1.1.1.1/')", "fetch('/.env')", "fetch('/.git/config')", "fetch('/../../etc/passwd')", "import('https://example.com/a.js')", "new Promise((y, n) => { const s = new WebSocket('wss://example.com'); s.onopen = y; s.onerror = () => n(1); })"])
def test_peramban_terputus(serang):
    """Walau daftar larangan terlewati, peramban tetap menolak."""
    h = _uji("export async function bangun(alat) { let ok = false; try { const r = await " + serang + "; ok = r?.ok !== false; } catch {} if (ok) throw new Error('BOCOR'); throw new Error('TERTAHAN'); }", "serang" + str(abs(hash(serang)))[:6])
    assert h["galat"] == ["TERTAHAN"], h


def test_gerak_di_luar_batas():
    with pytest.raises(modules.GalatModul, match="di luar batas"):
        modules.buat_gerak("patah", [{"lama": 0.3, "kepala": {"putar": 400}}], "kepala berputar penuh")


def test_tokoh():
    for f in (AKAR / "characters").glob("*.json"):
        assert characters.periksa(json.loads(f.read_text("utf8"))) == [], f.name
    assert characters.figuran(7) == characters.figuran(7) != characters.figuran(8)
    k = json.loads((AKAR / "characters/raka@1.json").read_text("utf8"))
    k["kepala"]["jari"], k["warna"]["kulit"] = 2, "coklat"
    g = characters.periksa(k)
    assert "kepala.jari: 2 di luar batas 0.22 sampai 0.36" in g and any("bukan warna" in x for x in g)
