"""File locations, keys from .env, and the requirements check."""
import importlib.util
import os
import platform
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODEL = Path(os.getenv("STAGE_MODEL_DIR", ROOT / "models"))
VOICE_MODELS = {
    "supertonic-3": ("supertone-oss-archive/supertonic-3", "aafc6e32416a594460b32413efc49d7fe4ce6d46"),
    "whisper-base": ("Systran/faster-whisper-base", None),
    "whisper-small": ("Systran/faster-whisper-small", None),
}


def env_key(name: str) -> str:
    """Take a secret from the environment or .env. Its value must never be printed or logged."""
    if os.getenv(name):
        return os.environ[name]
    env_file = ROOT / ".env"
    for line in env_file.read_text(encoding="utf-8").splitlines() if env_file.is_file() else []:
        k, equals, value = line.partition("=")
        if equals and k.strip() == name:
            return value.strip().strip("\"'")
    return ""


def _run(*command: str) -> str:
    try:
        result = subprocess.run(command, capture_output=True, text=True, timeout=30, cwd=ROOT)
        return (result.stdout or result.stderr).strip() if result.returncode == 0 else ""
    except (OSError, subprocess.TimeoutExpired):
        return ""


def check() -> list[dict]:
    """One entry per requirement: name, present, info, required, how to install."""
    result = []

    def add(name, info, required, how):
        result.append({"name": name, "has": bool(info), "info": info or "", "required": required, "how": how})

    node = _run("node", "--version")
    add("Node.js 22+", node if node and int(node.lstrip("v").split(".")[0]) >= 22 else "", True, "https://nodejs.org")
    add("Three.js dan Playwright", "terpasang" if (ROOT / "node_modules/three").is_dir()
          and (ROOT / "node_modules/playwright").is_dir() else "", True, "npm ci")
    browser = _run("node", "-e", "import('playwright').then(async p=>{const b=await p.chromium.launch();"
                      "console.log('Chromium '+b.version());await b.close()})")
    add("Chromium", browser, True, "npx playwright install chromium")
    ffmpeg = _run("ffmpeg", "-version")
    add("ffmpeg", ffmpeg.splitlines()[0][:40] if ffmpeg else "", True,
          "Windows: winget install ffmpeg. Linux: apt install ffmpeg. macOS: brew install ffmpeg")
    for name in VOICE_MODELS:
        add(f"Model {name}", "ada" if any((MODEL / name).glob("*")) else "", name != "whisper-small",
              "uv run stage download-models")
    add("dalang", "terpasang" if importlib.util.find_spec("dalang") else "", True, "uv sync")
    try:
        from .factory.set import blender_command
        blender = blender_command()
        info = "paket bpy" if blender[-1] != "-P" else blender[0]
    except ValueError:
        info = ""
    add("Blender", info, False, "pasang Blender lalu isi BLENDER=<jalur blender> di .env, atau: uv sync --extra blender. Hanya untuk membuat set baru")
    gpu = _run("nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader")
    add("GPU NVIDIA", gpu, False, "tanpa GPU tetap bisa, tetapi render jauh lebih lambat")
    add("Kunci ElevenLabs", "terpasang" if env_key("ELEVENLABS_API_KEY") else "", False,
          "isi ELEVENLABS_API_KEY di .env bila ingin memakai suara awan")
    return result


def machine() -> str:
    return f"{platform.system()} {platform.machine()}, {os.cpu_count()} inti, Python {platform.python_version()}"


def download_models() -> None:
    from huggingface_hub import snapshot_download

    for name, (repo, revision) in VOICE_MODELS.items():
        print(f"{name} dari {repo}")
        snapshot_download(repo, revision=revision, local_dir=MODEL / name)


def require(program: str) -> str:
    found = shutil.which(program)
    if not found:
        raise RuntimeError(f"{program} tidak ditemukan. Jalankan `uv run stage doctor` untuk cara memasangnya")
    return found
