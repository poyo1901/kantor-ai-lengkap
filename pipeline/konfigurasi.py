"""konfigurasi.py — satu sumber untuk semua jalur, identitas pemilik, zona waktu, & port Kantor AI.

Dibaca dari `kantor.toml` (contoh lengkap: kantor.contoh.toml di repo). Bila file tidak ada, semua nilai bawaan
netral (pemilik "Pemilik", panel localhost, Discord mati); jalur Linux = susunan VPS (data di ~, venv ~/kantor-tools/.venv).

Letak kantor.toml: env KANTOR_KONFIG → ~/KantorAI/kantor.toml (Windows) / ~/kantor.toml (Linux).
Modul lain cukup `import konfigurasi as k` lalu memakai k.DATA, k.TIM, k.OUTPUT, k.KODE, k.PYTHON, k.sekarang(), dst.
"""
from __future__ import annotations

import datetime as dt
import os
import sys
import tomllib
from pathlib import Path

WINDOWS = os.name == "nt"
RUMAH = Path.home()
KODE = Path(__file__).resolve().parent  # folder pipeline (~/kantor-pipeline di VPS, <instalasi>/pipeline di Windows)


def _lokasi_berkas() -> Path:
    if os.environ.get("KANTOR_KONFIG"):
        return Path(os.environ["KANTOR_KONFIG"]).expanduser()
    return RUMAH / "KantorAI" / "kantor.toml" if WINDOWS else RUMAH / "kantor.toml"


BERKAS = _lokasi_berkas()
try:
    _C: dict = tomllib.loads(BERKAS.read_text(encoding="utf-8")) if BERKAS.is_file() else {}
except (OSError, tomllib.TOMLDecodeError) as e:  # konfigurasi rusak → jangan diam-diam pakai bawaan untuk data penting
    raise SystemExit(f"kantor.toml tidak bisa dibaca ({BERKAS}): {e}") from e


def nilai(jalur: str, bawaan=None):
    """nilai("pemilik.nama") → isi kantor.toml, atau bawaan bila tidak diisi."""
    x = _C
    for b in jalur.split("."):
        if not isinstance(x, dict) or b not in x:
            return bawaan
        x = x[b]
    return x


def _jalur(isi, bawaan: Path) -> Path:
    return Path(os.path.expandvars(str(isi))).expanduser() if isi else bawaan


# ---------------------------------------------------------------- folder
DATA = _jalur(os.environ.get("KANTOR_DATA") or nilai("folder.data"), RUMAH / "KantorAI" if WINDOWS else RUMAH)
TIM = _jalur(nilai("folder.tim"), DATA / "kantor-ai")            # ruang kerja karyawan (CLAUDE.md, catatan/, docs/)
OUTPUT = _jalur(nilai("folder.output"), DATA / "kantor-output")  # hasil produksi, log, kunci produksi
DOCS = TIM / "docs"


def _kode_saudara(*nama: str) -> Path:
    for n in nama:  # VPS: ~/kantor-chat; repo/instalasi: <induk>/chat
        if (KODE.parent / n).is_dir():
            return KODE.parent / n
    return KODE.parent / nama[0]


KODE_CHAT = _kode_saudara("kantor-chat", "chat")
KODE_WEB = _kode_saudara("kantor-web", "web")


def rahasia(nama: str) -> Path:
    """Folder kunci layanan (gemini, elevenlabs, youtube, …) — di luar repo, tidak pernah ikut disalin."""
    return DATA / f".kantor-{nama}"


def _python_bawaan() -> str:
    if os.environ.get("KANTOR_PYTHON"):  # diisi peluncur (runtime/python di folder instalasi)
        return os.environ["KANTOR_PYTHON"]
    terpasang = KODE.parent.parent / "runtime" / "python" / "python.exe"
    if WINDOWS and terpasang.is_file():
        return str(terpasang)
    venv = RUMAH / "kantor-tools/.venv" / ("Scripts/python.exe" if WINDOWS else "bin/python")
    return str(venv) if venv.exists() else sys.executable


PYTHON = str(_jalur(nilai("program.python"), Path(_python_bawaan())))
CLAUDE_BIN = os.environ.get("CLAUDE_BIN") or str(_jalur(
    nilai("program.claude"), RUMAH / (".local/bin/claude.exe" if WINDOWS else ".local/bin/claude")))
if not os.environ.get("CLAUDE_BIN") and not nilai("program.claude") and not Path(CLAUDE_BIN).exists():
    import shutil
    CLAUDE_BIN = shutil.which("claude") or CLAUDE_BIN  # dipasang di lokasi lain (mis. npm global)
KANTOR_CLI = KODE / ("kantor.cmd" if WINDOWS else "kantor")
# Windows: subprocess tanpa shell tidak menemukan "npx" (yang ada npx.cmd) → [WinError 2] saat render Remotion.
NPX = "npx.cmd" if WINDOWS else "npx"

# Token login Claude jangka panjang (`claude setup-token`, ±1 tahun) — lebih awet daripada login biasa (±sebulan).
# Disimpan pemilik sendiri di berkas ini (izin 600); tidak pernah ditulis kode ini ke tempat lain.
TOKEN_CLAUDE = DATA / ".kantor-claude" / "oauth-token"
if not os.environ.get("CLAUDE_CODE_OAUTH_TOKEN"):
    try:
        _t = TOKEN_CLAUDE.read_text(encoding="utf-8").strip()
        if _t:
            os.environ["CLAUDE_CODE_OAUTH_TOKEN"] = _t
    except OSError:
        pass


def status_login_claude() -> dict:
    """{ok, jenis, kedaluwarsa (datetime|None), sisa_hari, ket} — dibaca Cek Setup & Saklar (tanpa membuka isi token)."""
    import json
    if os.environ.get("CLAUDE_CODE_OAUTH_TOKEN"):
        dibuat = dt.datetime.fromtimestamp(TOKEN_CLAUDE.stat().st_mtime) if TOKEN_CLAUDE.is_file() else None
        exp = dibuat + dt.timedelta(days=365) if dibuat else None  # setup-token berlaku ±1 tahun
        sisa = (exp - dt.datetime.now()).days if exp else None
        return {"ok": True, "jenis": "token jangka panjang", "kedaluwarsa": exp, "sisa_hari": sisa,
                "ket": f"Token jangka panjang · perkiraan habis {exp:%d %b %Y}" if exp else "Token jangka panjang"}
    f = RUMAH / ".claude" / ".credentials.json"
    try:
        o = json.loads(f.read_text(encoding="utf-8")).get("claudeAiOauth") or {}
    except (OSError, ValueError):
        return {"ok": False, "jenis": None, "kedaluwarsa": None, "sisa_hari": None, "ket": "Belum login akun Claude"}
    ms = o.get("refreshTokenExpiresAt")
    exp = dt.datetime.fromtimestamp(ms / 1000) if isinstance(ms, (int, float)) and ms else None
    if not o.get("refreshToken") or (exp and exp < dt.datetime.now()):
        return {"ok": False, "jenis": "login biasa", "kedaluwarsa": exp, "sisa_hari": 0,
                "ket": f"Login Claude KEDALUWARSA{f' sejak {exp:%d %b %H.%M}' if exp else ''} — login ulang"}
    sisa = (exp - dt.datetime.now()).days if exp else None
    return {"ok": True, "jenis": "login biasa", "kedaluwarsa": exp, "sisa_hari": sisa,
            "ket": f"Sudah login · berlaku sampai {exp:%d %b %Y}" if exp else "Sudah login"}

# ---------------------------------------------------------------- identitas & jaringan
PEMILIK = nilai("pemilik.nama", "Pemilik")
SAPAAN = nilai("pemilik.sapaan", f"Bos {PEMILIK}")
DISCORD_PEMILIK = str(os.environ.get("DISCORD_OWNER_ID") or nilai("pemilik.discord_id", "") or "")
URL_PANEL = str(os.environ.get("SITE_URL") or nilai("jaringan.url_panel", "http://localhost:3333")).rstrip("/")
PORT_API = int(os.environ.get("KANTOR_API_PORT") or nilai("jaringan.port_api", 3500))
PORT_PANEL = int(nilai("jaringan.port_panel", 3333))
MODE = nilai("mode", "lokal" if WINDOWS else "server")  # server = VPS + systemd; lokal = PC Windows + supervisor

# Nama tampilan karyawan — bisa diganti di [tim] kantor.toml (mis. raka = "Budi"); id folder & peran tetap.
NAMA_STAF_BAWAAN = {"raka": "Raka", "dimas": "Dimas", "sekar": "Sekar", "bayu": "Bayu", "nadia": "Nadia",
                    "laras": "Laras", "yoga": "Yoga", "tari": "Tari"}


def nama_staf(sid: str) -> str:
    return str(nilai(f"tim.{sid}") or NAMA_STAF_BAWAAN[sid])


# ---------------------------------------------------------------- zona waktu
ZONA_NAMA = nilai("waktu.zona", "Asia/Jakarta")
_SINGKATAN = {"Asia/Jakarta": ("WIB", 7), "Asia/Pontianak": ("WIB", 7), "Asia/Makassar": ("WITA", 8),
              "Asia/Jayapura": ("WIT", 9)}


def _zona() -> dt.tzinfo:
    try:
        from zoneinfo import ZoneInfo
        return ZoneInfo(ZONA_NAMA)
    except Exception:  # Windows tanpa paket tzdata: zona Indonesia tanpa musim panas → offset tetap
        jam = _SINGKATAN.get(ZONA_NAMA, ("", 7))[1]
        return dt.timezone(dt.timedelta(hours=jam), ZONA_NAMA)


ZONA = _zona()
OFFSET = (lambda z: f"{z[:3]}:{z[3:]}")(dt.datetime.now(ZONA).strftime("%z"))  # "+07:00" untuk publish_at
ZONA_LABEL = nilai("waktu.label", _SINGKATAN.get(ZONA_NAMA, (ZONA_NAMA,))[0])
if not WINDOWS and nilai("waktu.zona") and os.environ.get("TZ") != ZONA_NAMA:
    import time  # semua datetime.now() di proses ini & anak prosesnya ikut zona kantor
    os.environ["TZ"] = ZONA_NAMA
    time.tzset()


def jam_pc_cocok() -> bool:
    """Windows memakai jam PC: jadwal benar hanya bila zona PC = zona kantor (diperiksa di Cek Setup)."""
    now = dt.datetime.now().astimezone()
    return now.utcoffset() == dt.datetime.now(ZONA).utcoffset()


def sekarang() -> dt.datetime:
    """Waktu kantor sekarang (naif, dalam zona kantor) — pengganti datetime.now() agar PC berzona lain tetap benar."""
    return dt.datetime.now(ZONA).replace(tzinfo=None)


def ringkasan() -> dict:
    return {"berkas": str(BERKAS), "ada": BERKAS.is_file(), "mode": MODE, "data": str(DATA), "tim": str(TIM),
            "output": str(OUTPUT), "kode": str(KODE), "kode_chat": str(KODE_CHAT), "python": PYTHON,
            "claude": CLAUDE_BIN, "pemilik": PEMILIK, "sapaan": SAPAAN, "discord": bool(DISCORD_PEMILIK),
            "url_panel": URL_PANEL, "port_api": PORT_API, "zona": ZONA_NAMA, "zona_label": ZONA_LABEL, "offset": OFFSET}


if __name__ == "__main__":
    import json
    print(json.dumps(ringkasan(), ensure_ascii=False, indent=1))
