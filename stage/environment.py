"""Letak file, kunci dari .env, dan pemeriksa kelengkapan."""
import importlib.util
import os
import platform
import shutil
import subprocess
from pathlib import Path

AKAR = Path(__file__).resolve().parents[1]
MODEL = Path(os.getenv("PANGGUNG_MODEL_DIR", AKAR / "models"))
MODEL_SUARA = {
    "supertonic-3": ("supertone-oss-archive/supertonic-3", "aafc6e32416a594460b32413efc49d7fe4ce6d46"),
    "whisper-base": ("Systran/faster-whisper-base", None),
    "whisper-small": ("Systran/faster-whisper-small", None),
}


def kunci(nama: str) -> str:
    """Ambil rahasia dari environment atau .env. Nilainya jangan pernah dicetak atau dicatat."""
    if os.getenv(nama):
        return os.environ[nama]
    berkas = AKAR / ".env"
    for baris in berkas.read_text(encoding="utf-8").splitlines() if berkas.is_file() else []:
        k, sama, nilai = baris.partition("=")
        if sama and k.strip() == nama:
            return nilai.strip().strip("\"'")
    return ""


def _jalan(*perintah: str) -> str:
    try:
        hasil = subprocess.run(perintah, capture_output=True, text=True, timeout=30, cwd=AKAR)
        return (hasil.stdout or hasil.stderr).strip() if hasil.returncode == 0 else ""
    except (OSError, subprocess.TimeoutExpired):
        return ""


def periksa() -> list[dict]:
    """Satu entri per kebutuhan: nama, ada, info, wajib, cara memasang."""
    hasil = []

    def catat(nama, info, wajib, cara):
        hasil.append({"nama": nama, "ada": bool(info), "info": info or "", "wajib": wajib, "cara": cara})

    node = _jalan("node", "--version")
    catat("Node.js 22+", node if node and int(node.lstrip("v").split(".")[0]) >= 22 else "", True, "https://nodejs.org")
    catat("Three.js dan Playwright", "terpasang" if (AKAR / "node_modules/three").is_dir()
          and (AKAR / "node_modules/playwright").is_dir() else "", True, "npm ci")
    peramban = _jalan("node", "-e", "import('playwright').then(async p=>{const b=await p.chromium.launch();"
                      "console.log('Chromium '+b.version());await b.close()})")
    catat("Chromium", peramban, True, "npx playwright install chromium")
    ffmpeg = _jalan("ffmpeg", "-version")
    catat("ffmpeg", ffmpeg.splitlines()[0][:40] if ffmpeg else "", True,
          "Windows: winget install ffmpeg. Linux: apt install ffmpeg. macOS: brew install ffmpeg")
    for nama in MODEL_SUARA:
        catat(f"Model {nama}", "ada" if any((MODEL / nama).glob("*")) else "", nama != "whisper-small",
              "uv run panggung unduh-model")
    catat("dalang", "terpasang" if importlib.util.find_spec("dalang") else "", True, "uv sync")
    try:
        from .pabrik.set import perintah_blender
        blender = perintah_blender()
        info = "paket bpy" if blender[-1] != "-P" else blender[0]
    except ValueError:
        info = ""
    catat("Blender", info, False, "pasang Blender lalu isi BLENDER=<jalur blender> di .env, atau: uv sync --extra blender. Hanya untuk membuat set baru")
    gpu = _jalan("nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader")
    catat("GPU NVIDIA", gpu, False, "tanpa GPU tetap bisa, tetapi render jauh lebih lambat")
    catat("Kunci ElevenLabs", "terpasang" if kunci("ELEVENLABS_API_KEY") else "", False,
          "isi ELEVENLABS_API_KEY di .env bila ingin memakai suara awan")
    return hasil


def mesin() -> str:
    return f"{platform.system()} {platform.machine()}, {os.cpu_count()} inti, Python {platform.python_version()}"


def unduh_model() -> None:
    from huggingface_hub import snapshot_download

    for nama, (repo, revisi) in MODEL_SUARA.items():
        print(f"{nama} dari {repo}")
        snapshot_download(repo, revision=revisi, local_dir=MODEL / nama)


def butuh(program: str) -> str:
    ketemu = shutil.which(program)
    if not ketemu:
        raise RuntimeError(f"{program} tidak ditemukan. Jalankan `uv run panggung periksa` untuk cara memasangnya")
    return ketemu
