"""akun.py — Konektor kantor yang dikelola dari panel web: channel YouTube (OAuth Google, banyak channel) dan kunci API
layanan (ElevenLabs, Gemini, Discord, Cloudflare, OAuth client Google).

Prinsip keamanan:
- Nilai rahasia TIDAK PERNAH dikirim balik ke browser — hanya status, waktu diubah, dan 4 karakter terakhir.
- Kunci diuji ke layanannya dulu; bila gagal, kunci lama tetap dipakai (tidak ditimpa).
- File rahasia ditulis 0600 di folder 0700, di luar repo (~/.kantor-*). Isi kunci tidak pernah ditulis ke log/jurnal.
- OAuth memakai parameter `state` acak + PKCE; callback hanya diterima untuk state yang dibuat server ini.
"""
from __future__ import annotations

import datetime as dt
import importlib
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(next((p for p in (Path(__file__).resolve().parent.parent / n for n in ("kantor-pipeline", "pipeline")) if p.is_dir()), Path(__file__).resolve().parent)))
import konfigurasi as konf  # noqa: E402  (jalur, pemilik, zona waktu — kantor.toml)

HOME = konf.DATA
PIPE = konf.KODE
OUT = konf.OUTPUT
YT = konf.rahasia("youtube")
SITE = konf.URL_PANEL
CALLBACK = f"{SITE}/kantor-api/kanal/callback"
KANAL_RE = re.compile(r"^UC[A-Za-z0-9_-]{22}$")

os.environ.setdefault("OAUTHLIB_RELAX_TOKEN_SCOPE", "1")  # Google boleh mengembalikan urutan/alias scope berbeda
sys.path.insert(0, str(PIPE))

_cache: dict[str, tuple[float, object]] = {}
_oauth: dict[str, tuple[float, object]] = {}
_kunci_lock = threading.Lock()


def _publish():
    return importlib.import_module("publish")


def _kanal():
    return importlib.import_module("kanal")  # Profil Channel (pipeline/kanal.py)


def cached(key: str, ttl: float, fn):
    hit = _cache.get(key)
    if hit and time.time() - hit[0] < ttl:
        return hit[1]
    val = fn()
    _cache[key] = (time.time(), val)
    return val


def lupakan(prefix: str) -> None:
    for k in [k for k in _cache if k.startswith(prefix)]:
        _cache.pop(k, None)


def rjson(p: Path, default=None):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return default


def tulis_rahasia(p: Path, isi: str) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.parent.chmod(0o700)
    if p.parent.parent.name == "kanal":
        p.parent.parent.chmod(0o700)
    tmp = p.with_name(p.name + ".baru")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(isi)
    os.replace(tmp, p)


def http(url: str, headers: dict | None = None, data: bytes | None = None, timeout: int = 15) -> tuple[int, str]:
    req = urllib.request.Request(url, data=data, headers=headers or {}, method="POST" if data is not None else "GET")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")
    except Exception as e:
        return 0, str(e)


def jurnal(siapa: str, teks: str) -> None:
    try:
        sys.path.insert(0, str(konf.KODE_CHAT))
        importlib.import_module("kantor_chat").jurnal(siapa, teks)
    except Exception:
        pass


# ====================================================================== kunci API
def _uji_elevenlabs(v: dict) -> tuple[bool, str]:
    code, body = http("https://api.elevenlabs.io/v1/user/subscription", {"xi-api-key": v["api_key"]})
    if code == 200:
        d = json.loads(body)
        return True, f"Terhubung · paket {d.get('tier')} · {d.get('character_count')}/{d.get('character_limit')} kredit"
    if code == 401 and "missing_permissions" in body:  # key terbatas (tanpa izin baca akun) tetap bisa dipakai
        return True, "Key valid (tanpa izin membaca kuota akun)"
    return False, f"ElevenLabs menolak key ini (HTTP {code})"


def _uji_gemini(v: dict) -> tuple[bool, str]:
    code, body = http("https://generativelanguage.googleapis.com/v1beta/models?pageSize=200", {"x-goog-api-key": v["api_key"]})
    if code == 200:
        tts = [m["name"].split("/")[-1] for m in json.loads(body).get("models", []) if "tts" in m["name"]]
        return True, f"Terhubung · {len(tts)} model suara (TTS) tersedia"
    return False, f"Google AI Studio menolak key ini (HTTP {code})"


def _uji_discord(v: dict) -> tuple[bool, str]:
    code, body = http("https://discord.com/api/v10/users/@me", {"Authorization": f"Bot {v['token']}", "User-Agent": f"KantorAI ({konf.URL_PANEL}, 1)"})
    if code == 200:
        return True, f"Terhubung sebagai bot {json.loads(body).get('username')}"
    return False, f"Discord menolak token ini (HTTP {code})"


def _uji_cloudflare(v: dict) -> tuple[bool, str]:
    if not re.fullmatch(r"[0-9a-f]{32}", v["account_id"]):
        return False, "Account ID harus 32 karakter heksadesimal"
    code, _ = http(f"https://api.cloudflare.com/client/v4/accounts/{v['account_id']}/ai/models/search?per_page=1",
                   {"Authorization": f"Bearer {v['token']}"})
    return (True, "Terhubung ke Workers AI") if code == 200 else (False, f"Cloudflare menolak (HTTP {code}) — cek Account ID & izin Workers AI")


def _uji_google(v: dict) -> tuple[bool, str]:
    try:
        d = json.loads(v["json"])
    except Exception:
        return False, "Isi bukan file JSON yang valid"
    if "installed" in d:
        return False, "Ini OAuth client tipe Desktop. Buat yang tipe 'Web application' (lihat petunjuk di kartu ini)"
    w = d.get("web") or {}
    if not str(w.get("client_id", "")).endswith(".apps.googleusercontent.com") or not w.get("client_secret"):
        return False, "File ini bukan client_secret Google (tidak ada client_id/client_secret 'web')"
    if CALLBACK not in (w.get("redirect_uris") or []):
        return False, f"Tambahkan Authorized redirect URI: {CALLBACK} di Google Cloud, lalu unduh ulang JSON-nya"
    return True, f"OAuth client siap · project {w.get('project_id', '?')}"


def _uji_instagram_app(v: dict) -> tuple[bool, str]:
    """Meta tidak punya cara menguji App Secret Instagram tanpa login akun → periksa bentuknya; uji nyata saat Hubungkan."""
    if not re.fullmatch(r"\d{8,25}", v.get("app_id", "")):
        return False, "Instagram App ID harus berupa angka (lihat Instagram → API setup with Instagram login)"
    if not re.fullmatch(r"[0-9a-f]{32}", v.get("app_secret", "")):
        return False, "Instagram App Secret harus 32 karakter heksadesimal (tekan Show di dashboard Meta)"
    return True, "Format benar — uji sebenarnya saat menekan 'Hubungkan akun Instagram'"


def _ig():
    return importlib.import_module("instagram")  # pipeline/instagram.py


def _fb():
    return importlib.import_module("facebook")  # pipeline/facebook.py


def _uji_facebook_app(v: dict) -> tuple[bool, str]:
    """App ID + App Secret Facebook diuji sungguhan: minta app access token (client_credentials)."""
    if not re.fullmatch(r"\d{8,25}", v.get("app_id", "")):
        return False, "Facebook App ID harus berupa angka (App settings → Basic → App ID)"
    if not re.fullmatch(r"[0-9a-f]{32}", v.get("app_secret", "")):
        return False, "Facebook App Secret harus 32 karakter heksadesimal (App settings → Basic → App secret → Show)"
    fb = _fb()
    kode, res = fb._http("GET", f"{fb.GRAPH}/{fb.VERSI}/oauth/access_token", params={
        "client_id": v["app_id"], "client_secret": v["app_secret"], "grant_type": "client_credentials"})
    if kode != 200 or not res.get("access_token"):
        return False, f"Meta menolak App ID/Secret: {fb._pesan(res)[:160]}"
    return True, "App ID & Secret Facebook valid — lanjut tekan 'Hubungkan Halaman Facebook'"


def _setelah_discord() -> str:
    import sistem
    return " · bot dimulai ulang" if sistem.mulai_ulang_layanan("discord-bot") else " · mulai ulang bot gagal, coba dari Operasional"


KUNCI: dict[str, dict] = {
    "elevenlabs": {
        "nama": "ElevenLabs", "guna": "Efek suara & musik latar (suara narasi versi Inggris nanti)",
        "bidang": [{"id": "api_key", "label": "API key", "rahasia": True}],
        "file": {"api_key": konf.rahasia("elevenlabs") / "api_key"}, "uji": _uji_elevenlabs,
        "ambil": "https://elevenlabs.io/app/settings/api-keys",
    },
    "gemini": {
        "nama": "Google AI Studio (Gemini)", "guna": "Suara narasi (Gemini TTS, suara Achird)",
        "bidang": [{"id": "api_key", "label": "API key", "rahasia": True}],
        "file": {"api_key": konf.rahasia("gemini") / "api_key"}, "uji": _uji_gemini,
        "ambil": "https://aistudio.google.com/apikey",
    },
    **{f"gemini_{n}": {
        "nama": f"Google AI Studio (Gemini) — akun {n}", "guna": "Suara narasi cadangan: dipakai bergiliran saat akun lain kena batas",
        "bidang": [{"id": "api_key", "label": "API key (akun Google berbeda)", "rahasia": True}],
        "file": {"api_key": konf.rahasia("gemini") / f"api_key_{n}"}, "uji": _uji_gemini, "opsional": True,
        "ambil": "https://aistudio.google.com/apikey",
    } for n in (2, 3, 4)},
    "discord": {
        "nama": "Discord bot", "guna": "Laporan tim, chat per karyawan, tombol persetujuan ✅/❌",
        "bidang": [{"id": "token", "label": "Bot token", "rahasia": True}],
        "file": {"token": konf.rahasia("discord") / "token"}, "uji": _uji_discord, "setelah": _setelah_discord,
        "ambil": "https://discord.com/developers/applications",
    },
    "google_oauth": {
        "nama": "Google OAuth client (Web)", "guna": "Syarat tombol 'Hubungkan channel' YouTube dari website",
        "bidang": [{"id": "json", "label": "File client_secret_….json (tipe Web application)", "jenis": "berkas"}],
        "file": {"json": YT / "client_web.json"}, "uji": _uji_google,
        "ambil": "https://console.cloud.google.com/apis/credentials",
    },
    "instagram_app": {
        "nama": "Aplikasi Meta (Instagram)", "guna": "Syarat tombol 'Hubungkan akun Instagram' — Reels otomatis", "opsional": True,
        "bidang": [{"id": "app_id", "label": "Instagram App ID", "rahasia": False},
                   {"id": "app_secret", "label": "Instagram App Secret", "rahasia": True}],
        "file": {"app_id": konf.rahasia("instagram") / "app_id", "app_secret": konf.rahasia("instagram") / "app_secret"},
        "uji": _uji_instagram_app, "ambil": "https://developers.facebook.com/apps/",
    },
    "facebook_app": {
        "nama": "Aplikasi Meta (Facebook)", "guna": "Syarat tombol 'Hubungkan Halaman Facebook' — Reels & video Halaman otomatis",
        "opsional": True,
        "bidang": [{"id": "app_id", "label": "Facebook App ID", "rahasia": False},
                   {"id": "app_secret", "label": "Facebook App Secret", "rahasia": True}],
        "file": {"app_id": konf.rahasia("facebook") / "app_id", "app_secret": konf.rahasia("facebook") / "app_secret"},
        "uji": _uji_facebook_app, "ambil": "https://developers.facebook.com/apps/",
    },
    "cloudflare": {
        "nama": "Cloudflare Workers AI", "guna": "Opsional · generator gambar cadangan", "opsional": True,
        "bidang": [{"id": "account_id", "label": "Account ID", "rahasia": False}, {"id": "token", "label": "API token", "rahasia": True}],
        "file": {"account_id": konf.rahasia("cloudflare") / "account_id", "token": konf.rahasia("cloudflare") / "token"},
        "uji": _uji_cloudflare, "ambil": "https://dash.cloudflare.com/profile/api-tokens",
    },
}


# Panduan langkah demi langkah tiap kunci (Bos 2026-11-26: "setiap konektor beri tutornya"). Kunci dengan alamat
# callback (Google OAuth, aplikasi Meta) panduannya ada di panel karena memuat alamat callback server ini.
_GEMINI = [
    "Buka halaman Google AI Studio (tombol 'Buka halaman' di bawah) dan login dengan akun Google.",
    "Tekan 'Create API key'. Bila diminta, pilih atau buat project baru (nama bebas, mis. Kantor AI).",
    "Salin kunci yang muncul (diawali 'AIza…').",
    "Tempel di kolom di bawah lalu tekan Simpan — kunci langsung diuji. Gratis, kuotanya per akun Google per hari.",
]
PANDUAN: dict[str, list[str]] = {
    "gemini": _GEMINI,
    **{f"gemini_{n}": ["Pakai akun Google YANG LAIN (bukan akun kunci utama) — tiap akun punya kuota gratis sendiri, "
                       "jadi suara tidak berhenti saat satu akun kena batas.", *_GEMINI] for n in (2, 3, 4)},
    "elevenlabs": [
        "Daftar atau login di elevenlabs.io (paket gratis cukup untuk efek suara).",
        "Buka Settings → API Keys (tombol 'Buka halaman' di bawah) → 'Create API key', beri nama 'Kantor AI'.",
        "Izinkan akses Sound Effects dan Text to Speech, lalu buat.",
        "Salin kunci (diawali 'sk_…'), tempel di bawah, lalu Simpan — kunci langsung diuji.",
    ],
    "discord": [
        "Buka Discord Developer Portal (tombol 'Buka halaman') → 'New Application', beri nama 'Kantor AI'.",
        "Menu Bot → 'Reset Token' → salin token (hanya tampil sekali).",
        "Masih di menu Bot, nyalakan 'Message Content Intent' dan 'Server Members Intent', lalu Save.",
        "Menu OAuth2 → URL Generator: centang 'bot', lalu izin Send Messages, Read Message History, Manage Channels, "
        "Attach Files. Buka URL yang dibuat dan undang bot ke server Discord kantor.",
        "Tempel token di bawah lalu Simpan — bot langsung dicoba tersambung.",
    ],
    "cloudflare": [
        "Daftar atau login di dash.cloudflare.com (gratis).",
        "My Profile → API Tokens (tombol 'Buka halaman') → 'Create Token' → pakai template 'Workers AI'.",
        "Salin token yang dibuat.",
        "Account ID: buka halaman utama dashboard → Workers & Pages, lihat 'Account ID' di sisi kanan, lalu salin.",
        "Isi kedua kolom di bawah lalu Simpan — kunci langsung diuji.",
    ],
}
BOLEH_HAPUS = {"elevenlabs", "discord"}  # selain kunci opsional; Gemini utama & Google OAuth tidak bisa dihapus


def _baca(kid: str) -> dict | None:
    k = KUNCI[kid]
    if not all(f.is_file() for f in k["file"].values()):
        return None
    return {b: f.read_text(encoding="utf-8").strip() for b, f in k["file"].items()}


def _ujung(kid: str, v: dict) -> str:
    if kid == "google_oauth":
        cid = (rjson(KUNCI[kid]["file"]["json"], {}) or {}).get("web", {}).get("client_id", "")
        return f"client …{cid.split('-')[0][-4:]}" if cid else ""
    rahasia = next((b["id"] for b in KUNCI[kid]["bidang"] if b.get("rahasia")), None)
    return f"••••{v[rahasia][-4:]}" if rahasia and len(v.get(rahasia, "")) > 8 else "••••"


def daftar_kunci() -> list[dict]:
    out = []
    for kid, k in KUNCI.items():
        v = _baca(kid)
        f0 = next(iter(k["file"].values()))
        out.append({
            "id": kid, "nama": k["nama"], "guna": k["guna"], "opsional": k.get("opsional", False), "ambil": k["ambil"],
            "bidang": [{"id": b["id"], "label": b["label"], "rahasia": b.get("rahasia", True), "jenis": b.get("jenis", "teks")} for b in k["bidang"]],
            "tersimpan": v is not None, "ujung": _ujung(kid, v) if v else "",
            "diubah": dt.datetime.fromtimestamp(f0.stat().st_mtime).isoformat(timespec="minutes") if v else None,
            **({"callback": CALLBACK} if kid == "google_oauth" else {}),
            "panduan": PANDUAN.get(kid, []), "boleh_hapus": bool(k.get("opsional")) or kid in BOLEH_HAPUS,
            **({"callback": _ig().CALLBACK} if kid == "instagram_app" else {}),
            **({"callback": _fb().CALLBACK} if kid == "facebook_app" else {}),
        })
    return out


def uji_kunci(kid: str) -> dict:
    if kid not in KUNCI:
        raise ValueError("kunci tidak dikenal")
    v = _baca(kid)
    if not v:
        return {"ok": False, "pesan": "Belum disimpan"}
    ok, pesan = KUNCI[kid]["uji"](v)
    return {"ok": ok, "pesan": pesan}


def simpan_kunci(kid: str, data: dict) -> dict:
    if kid not in KUNCI:
        raise ValueError("kunci tidak dikenal")
    k = KUNCI[kid]
    v = {}
    for b in k["bidang"]:
        isi = str(data.get(b["id"], "")).strip()
        if not isi:
            raise ValueError(f"{b['label']} wajib diisi")
        if len(isi) > (16000 if b.get("jenis") == "berkas" else 4000) or ("\n" in isi and b.get("jenis") != "berkas"):
            raise ValueError(f"{b['label']} tidak valid")
        v[b["id"]] = isi
    ok, pesan = k["uji"](v)
    if not ok:
        raise ValueError(f"{pesan}. Kunci lama tetap dipakai.")
    with _kunci_lock:
        for b, f in k["file"].items():
            tulis_rahasia(f, v[b])
    if k.get("setelah"):
        pesan += k["setelah"]()
    lupakan("eleven")
    jurnal("Raka", f"(panel web) Bos memperbarui kunci {k['nama']} — {pesan}")
    return {"ok": True, "pesan": pesan}


def hapus_kunci(kid: str) -> dict:
    """Hapus kunci opsional dari server (Bos 2026-11-26). Kunci wajib tidak bisa dihapus agar produksi tidak berhenti."""
    if kid not in KUNCI:
        raise ValueError("kunci tidak dikenal")
    k = KUNCI[kid]
    if not (k.get("opsional") or kid in BOLEH_HAPUS):
        raise ValueError(f"{k['nama']} wajib untuk produksi — hanya bisa diganti, tidak bisa dihapus")
    with _kunci_lock:
        ada = False
        for f in k["file"].values():
            if f.is_file():
                f.unlink()
                ada = True
    if not ada:
        raise ValueError("kunci ini memang belum tersimpan")
    lupakan("eleven")
    lupakan("instagram")
    lupakan("facebook")
    jurnal("Raka", f"(panel web) Bos menghapus kunci {k['nama']} dari server")
    return {"ok": True, "pesan": f"Kunci {k['nama']} dihapus dari server."}


# ====================================================================== channel YouTube
def migrasi() -> None:
    """Token format lama (~/.kantor-youtube/token.json) → kanal/<id>/ — sekali, tanpa menghapus file lama."""
    lama, ch = YT / "token.json", rjson(YT / "channel.json", {}) or {}
    kid = ch.get("id")
    if lama.is_file() and kid and not (YT / "kanal" / kid / "token.json").is_file():
        tulis_rahasia(YT / "kanal" / kid / "token.json", lama.read_text(encoding="utf-8"))
        (YT / "kanal" / kid / "info.json").write_text(json.dumps(
            {"id": kid, "judul": ch.get("title"), "ditambahkan": dt.datetime.now().isoformat(timespec="seconds")},
            ensure_ascii=False, indent=1))


def _ids() -> list[str]:
    # channel lokal: berkas lokal.json menggantikan token.json (lihat pipeline/lokal.py)
    return [d.name for d in sorted((YT / "kanal").glob("*"))
            if ((d / "token.json").is_file() or (d / "lokal.json").is_file()) and KANAL_RE.match(d.name)]


def buat_kanal_lokal(nama: str) -> dict:
    """Channel tanpa YouTube (perubahan pemilik): video yang disetujui disimpan ke folder, tidak diunggah."""
    import lokal
    kid = lokal.buat(nama)
    lupakan("kanal-daftar")
    jurnal("Yoga", f"Channel tanpa YouTube '{lokal.judul(kid)}' dibuat Bos lewat panel web — video yang disetujui "
                   f"disimpan ke {lokal.folder_video()}")
    return {"ok": True, "id": kid, "pesan": f"Channel {lokal.judul(kid)} dibuat (tanpa YouTube). Isi profilnya lalu aktifkan."}


def _produksi_per_video() -> dict[str, str]:
    out = {}
    for f in OUT.glob("*/youtube.json"):
        y = rjson(f, {}) or {}
        if y.get("id"):
            out[y["id"]] = f.parent.name
    return out


def _angka(d: dict) -> dict:
    return {k: int(v) for k, v in (d or {}).items() if isinstance(v, str) and v.isdigit()}


def _live(kid: str) -> dict:
    pub = _publish()
    if (YT / "kanal" / kid / "lokal.json").is_file():  # channel lokal: tanpa YouTube API
        import lokal
        info = rjson(YT / "kanal" / kid / "info.json", {}) or {}
        return {"judul": info.get("judul"), "handle": "tanpa YouTube", "lokal": True, "statistik": {}, "views28": None,
                "deskripsi": f"Channel tanpa YouTube — video yang disetujui disimpan ke {lokal.folder_video()}",
                "analitik": {"pesan": "Channel tanpa YouTube: tidak ada statistik", "url": None}}
    try:
        s = pub.session(kid)
        it = (s.get("https://www.googleapis.com/youtube/v3/channels",
                    params={"part": "snippet,statistics,brandingSettings,contentDetails", "mine": "true"}, timeout=15).json().get("items") or [None])[0]
        if not it:
            return {"galat": "Channel tidak ditemukan (izin dicabut?) — hubungkan ulang"}
        sn = it["snippet"]
        th = sn.get("thumbnails", {})
        hasil = {
            "judul": sn["title"], "deskripsi": sn.get("description", ""), "handle": sn.get("customUrl"),
            "foto": (th.get("high") or th.get("medium") or th.get("default") or {}).get("url"),
            "banner": it.get("brandingSettings", {}).get("image", {}).get("bannerExternalUrl"),
            "negara": sn.get("country"), "dibuat": sn.get("publishedAt"),
            "statistik": _angka(it.get("statistics", {})),
            "uploads": it.get("contentDetails", {}).get("relatedPlaylists", {}).get("uploads"),
        }
        try:  # views 28 hari (YouTube Analytics; data 2–3 hari terakhir biasanya belum final)
            akhir = dt.date.today()
            r = s.get("https://youtubeanalytics.googleapis.com/v2/reports", timeout=15, params={
                "ids": "channel==MINE", "startDate": (akhir - dt.timedelta(days=28)).isoformat(), "endDate": akhir.isoformat(),
                "metrics": "views", "dimensions": "day", "sort": "day"}).json()
            if "error" in r:
                hasil["views28"] = None
                m = re.search(r"https://console\.developers\.google\.com/\S+?project=\d+", r["error"].get("message", ""))
                hasil["analitik"] = {"pesan": "YouTube Analytics API belum aktif di project Google" if m else r["error"].get("message", "")[:160],
                                     "url": m.group(0) if m else None}
            else:
                hasil["views28"] = [[row[0], int(row[1])] for row in r.get("rows", [])]
        except Exception:
            hasil["views28"] = None
        info_f = YT / "kanal" / kid / "info.json"
        info = rjson(info_f, {}) or {}
        if info.get("judul") != sn["title"] or info.get("handle") != sn.get("customUrl"):
            info_f.write_text(json.dumps(dict(info, judul=sn["title"], handle=sn.get("customUrl")), ensure_ascii=False, indent=1))
        return hasil
    except Exception as e:
        return {"galat": str(e)[:200]}


def daftar_kanal() -> list[dict]:
    migrasi()
    utama = _publish().kanal_utama()
    jml: dict[str, int] = {}  # video hasil kantor per channel (unggahan lama tanpa `kanal` = channel utama)
    for f in OUT.glob("*/youtube.json"):
        k = (rjson(f, {}) or {}).get("kanal") or utama
        jml[k] = jml.get(k, 0) + 1
    out = []
    for kid in _ids():
        info = rjson(YT / "kanal" / kid / "info.json", {}) or {}
        live = cached(f"kanal:{kid}", 600, lambda kid=kid: _live(kid))
        pr = _kanal().baca(kid)
        out.append({"id": kid, "judul": info.get("judul"), "handle": info.get("handle"), "ditambahkan": info.get("ditambahkan"),
                    **{k: v for k, v in live.items() if k != "uploads"}, "utama": kid == utama, "produksi": jml.get(kid, 0),
                    "profil": {"status": pr["status"], "jenis": pr["jenis"], "bahasa": pr["bahasa"], "urutan": pr["jadwal"]["urutan"],
                               "jam_tayang": pr["jadwal"]["jam_tayang"], "hari": pr["jadwal"]["hari"], "negara": pr["target"]["negara"]}})
    return out


def _detik(iso: str) -> int:
    m = re.fullmatch(r"P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", iso or "")
    if not m:
        return 0
    d, h, mi, s = (int(x or 0) for x in m.groups())
    return d * 86400 + h * 3600 + mi * 60 + s


def _video(kid: str, uploads: str | None) -> list[dict]:
    if not uploads:
        return []
    s = _publish().session(kid)
    pl = s.get("https://www.googleapis.com/youtube/v3/playlistItems", timeout=15,
               params={"part": "contentDetails", "playlistId": uploads, "maxResults": 50}).json()
    ids = [i["contentDetails"]["videoId"] for i in pl.get("items", [])]
    if not ids:
        return []
    vs = s.get("https://www.googleapis.com/youtube/v3/videos", timeout=15,
               params={"part": "snippet,statistics,contentDetails,status", "id": ",".join(ids)}).json().get("items", [])
    prod = _produksi_per_video()
    out = []
    for v in vs:
        sn, st, stat = v["snippet"], v.get("status", {}), _angka(v.get("statistics", {}))
        th = sn.get("thumbnails", {})
        out.append({
            "id": v["id"], "judul": sn["title"], "terbit": sn.get("publishedAt"), "url": f"https://youtu.be/{v['id']}",
            "thumb": (th.get("medium") or th.get("high") or th.get("default") or {}).get("url"),
            "durasi": _detik(v.get("contentDetails", {}).get("duration", "")), "status": st.get("privacyStatus"),
            "publish_at": st.get("publishAt"), "views": stat.get("viewCount", 0), "likes": stat.get("likeCount", 0),
            "comments": stat.get("commentCount", 0), "slug": prod.get(v["id"]),
        })
    out.sort(key=lambda x: x["publish_at"] or x["terbit"] or "", reverse=True)
    return out


def detail_kanal(kid: str) -> dict:
    if not KANAL_RE.match(kid) or kid not in _ids():
        raise ValueError("channel tidak terhubung")
    info = rjson(YT / "kanal" / kid / "info.json", {}) or {}
    live = cached(f"kanal:{kid}", 600, lambda: _live(kid))
    try:
        vids = cached(f"kanalvideo:{kid}", 300, lambda: _video(kid, live.get("uploads")))
    except Exception as e:
        vids, live = [], dict(live, galat=str(e)[:200])
    return {"id": kid, **info, **{k: v for k, v in live.items() if k != "uploads"},
            "utama": kid == _publish().kanal_utama(), "video": vids, "profil": _kanal().baca(kid),
            "pilihan_induk": [{"id": p["id"], "nama": p["nama"]} for p in _kanal().daftar() if p["id"] != kid]}


def hubungkan() -> dict:
    cfg = rjson(KUNCI["google_oauth"]["file"]["json"])
    if not cfg:
        raise ValueError("Simpan dulu 'Google OAuth client (Web)' di Konektor → Kunci API")
    from google_auth_oauthlib.flow import Flow
    flow = Flow.from_client_config(cfg, scopes=_publish().SCOPES, redirect_uri=CALLBACK, autogenerate_code_verifier=True)
    url, state = flow.authorization_url(access_type="offline", prompt="consent select_account")
    now = time.time()
    for st in [s for s, (t, _) in _oauth.items() if now - t > 900]:
        _oauth.pop(st, None)
    _oauth[state] = (now, flow)
    return {"url": url}


def callback(q: dict) -> str:
    """Selesaikan login Google → simpan token channel. Kembalikan alamat tujuan (redirect) di panel."""
    def balik(ok: bool, pesan: str, kid: str = "") -> str:
        qs = urllib.parse.urlencode({"hubung": "ok" if ok else "galat", "pesan": pesan[:200]})
        return f"/?{qs}#/kinerja{'/' + kid if kid else ''}"

    state, code = (q.get("state") or [""])[0], (q.get("code") or [""])[0]
    if (q.get("error") or [""])[0]:
        return balik(False, "Login Google dibatalkan")
    hit = _oauth.pop(state, None)
    if not hit or time.time() - hit[0] > 900:
        return balik(False, "Sesi menghubungkan sudah kedaluwarsa — ulangi dari tombol Hubungkan channel")
    flow = hit[1]
    try:
        flow.fetch_token(code=code)
    except Exception as e:
        return balik(False, f"Google menolak penukaran kode: {str(e)[:120]}")
    creds = flow.credentials
    diberi = set(creds.granted_scopes or (flow.oauth2session.token.get("scope") or []))
    kurang = [s.rsplit("/", 1)[-1] for s in _publish().SCOPES if diberi and s not in diberi]
    if kurang:
        return balik(False, f"Izin belum lengkap ({', '.join(kurang)}) — ulangi dan centang semua izin")
    if not creds.refresh_token:
        return balik(False, "Google tidak memberi refresh token — ulangi (pilih akun lagi)")
    from google.auth.transport.requests import AuthorizedSession
    items = AuthorizedSession(creds).get("https://www.googleapis.com/youtube/v3/channels",
                                         params={"part": "snippet", "mine": "true"}, timeout=15).json().get("items") or []
    if not items:
        return balik(False, "Akun/brand yang dipilih belum punya channel YouTube")
    kid = _publish().simpan_kanal(creds.to_json(), items[0])
    lupakan(f"kanal:{kid}")
    lupakan(f"kanalvideo:{kid}")
    jurnal("Yoga", f"Channel YouTube '{items[0]['snippet']['title']}' terhubung ke kantor lewat panel web")
    return balik(True, f"Channel {items[0]['snippet']['title']} terhubung", kid)


def putuskan_kanal(kid: str) -> dict:
    if not KANAL_RE.match(kid) or kid not in _ids():
        raise ValueError("channel tidak terhubung")
    pub = _publish()
    d = YT / "kanal" / kid
    info = rjson(d / "info.json", {}) or {}
    tok = rjson(d / "token.json", {}) or {}
    if tok.get("refresh_token"):  # cabut izin di sisi Google juga
        http("https://oauth2.googleapis.com/revoke", {"Content-Type": "application/x-www-form-urlencoded"},
             urllib.parse.urlencode({"token": tok["refresh_token"]}).encode())
    shutil.rmtree(d)
    if (rjson(YT / "channel.json", {}) or {}).get("id") == kid:
        (YT / "token.json").unlink(missing_ok=True)  # token format lama milik channel yang sama
        (YT / "channel.json").unlink(missing_ok=True)
        sisa = _ids()
        if sisa:
            pub.jadikan_utama(sisa[0], (rjson(YT / "kanal" / sisa[0] / "info.json", {}) or {}).get("judul", "?"))
    lupakan(f"kanal:{kid}")
    jurnal("Yoga", f"Channel YouTube '{info.get('judul', kid)}' diputuskan dari kantor lewat panel web")
    return {"ok": True, "pesan": f"Channel {info.get('judul', kid)} diputuskan"}


def jadikan_utama(kid: str) -> dict:
    if not KANAL_RE.match(kid) or kid not in _ids():
        raise ValueError("channel tidak terhubung")
    judul = (rjson(YT / "kanal" / kid / "info.json", {}) or {}).get("judul", "?")
    _publish().jadikan_utama(kid, judul)
    jurnal("Yoga", f"Channel utama kantor sekarang: {judul} (diubah Bos lewat panel web)")
    return {"ok": True, "pesan": f"{judul} sekarang channel utama"}


# ====================================================================== Profil Channel (dari panel web)
def ubah_profil(kid: str, perubahan: dict) -> dict:
    if not KANAL_RE.match(kid) or kid not in _ids():
        raise ValueError("channel tidak terhubung")
    if not isinstance(perubahan, dict) or not perubahan:
        raise ValueError("tidak ada perubahan")
    p, catatan = _kanal().ubah(kid, perubahan, oleh="Bos (panel web)")
    return {"ok": True, "profil": p, "pesan": ("Tersimpan: " + "; ".join(catatan)) if catatan else "Tidak ada yang berubah"}


def riset_jam(kid: str) -> dict:
    if not KANAL_RE.match(kid) or kid not in _ids():
        raise ValueError("channel tidak terhubung")
    r = subprocess.run([str(PIPE / "kantor"), "kanal", "riset-jam", kid], capture_output=True, text=True, timeout=30,
                       env=dict(os.environ, KANTOR_DARI="Bos (panel web): riset jam tayang terbaik untuk channel ini"))
    if r.returncode != 0:
        raise ValueError((r.stderr or r.stdout).strip()[-300:])
    return {"ok": True, "pesan": r.stdout.strip()}


# ====================================================================== akun Instagram (Reels otomatis — PRD-INSTAGRAM.md)
_oauth_ig: dict[str, float] = {}


def daftar_instagram() -> dict:
    st = _ig().status()
    pakai: dict[str, list] = {}
    semua = _kanal().daftar()
    for p in semua:
        a = (p.get("instagram") or {}).get("akun")
        if a:
            pakai.setdefault(a, []).append({"kanal": p["id"], "nama": p["nama"], "aktif": bool(p["instagram"].get("aktif"))})
    for a in st["akun"]:
        a["channel"] = pakai.get(a["id"]) or []
    st["kanal"] = [{"id": p["id"], "nama": p["nama"]} for p in semua if p["status"] != "draf"]
    return st


def hubungkan_instagram() -> dict:
    import secrets
    now = time.time()
    for s in [s for s, t in _oauth_ig.items() if now - t > 900]:
        _oauth_ig.pop(s, None)
    state = secrets.token_urlsafe(24)
    url = _ig().oauth_url(state)  # ValueError bila aplikasi Meta belum disimpan / bukan mode server
    _oauth_ig[state] = now
    return {"url": url}


def callback_instagram(q: dict) -> str:
    """Selesaikan login Instagram → simpan token 60 hari. Kembalikan alamat tujuan (redirect) di panel."""
    def balik(ok: bool, pesan: str) -> str:
        return "/?" + urllib.parse.urlencode({"hubung": "ok" if ok else "galat", "pesan": pesan[:200]}) + "#/konektor"

    if (q.get("error") or [""])[0]:
        return balik(False, "Login Instagram dibatalkan")
    state, code = (q.get("state") or [""])[0], (q.get("code") or [""])[0]
    t = _oauth_ig.pop(state, None)
    if not t or time.time() - t > 900 or not code:
        return balik(False, "Sesi menghubungkan sudah kedaluwarsa — ulangi dari tombol Hubungkan akun Instagram")
    try:
        info = _ig().tukar_kode(code)
    except Exception as e:
        return balik(False, str(e)[:180])
    lupakan("instagram")
    jurnal("Yoga", f"Akun Instagram @{info.get('username')} terhubung ke kantor lewat panel web")
    return balik(True, f"Instagram @{info.get('username')} terhubung — pilih di Profil Channel untuk mengaktifkan Reels")


def putuskan_instagram(ig: str) -> dict:
    for p in _kanal().daftar():
        if (p.get("instagram") or {}).get("akun") == ig:
            _kanal().ubah(p["id"], {"instagram.aktif": False, "instagram.akun": ""}, oleh="Bos (panel web: putuskan Instagram)")
    nama = _ig().putuskan(ig)
    jurnal("Yoga", f"Akun Instagram @{nama} diputuskan dari kantor lewat panel web")
    return {"ok": True, "pesan": f"@{nama} diputuskan. Posting Instagram channel terkait dimatikan."}


def instagram_aksi(aksi: str, slug: str) -> dict:
    ig = _ig()
    if aksi == "kirim":
        ig.kirim_ulang(slug)  # hanya video yang sudah ✅; diposting penjadwal ≤ 5 menit lagi
        jurnal("Yoga", f"Bos meminta {slug} dikirim (ulang) ke Instagram lewat panel web")
        return {"ok": True, "pesan": "Masuk antrean — diposting ke Instagram dalam ±5 menit"}
    if aksi == "lewati":
        ig.lewati(slug)
        jurnal("Yoga", f"Posting Instagram {slug} dilewati atas permintaan Bos")
        return {"ok": True, "pesan": "Posting Instagram video ini dilewati"}
    raise ValueError("aksi tidak dikenal")


# ====================================================================== Halaman Facebook (keputusan Bos 2026-11-26)
_oauth_fb: dict[str, float] = {}


def daftar_facebook() -> dict:
    st = _fb().status()
    pakai: dict[str, list] = {}
    for p in _kanal().daftar():
        a = (p.get("facebook") or {}).get("akun")
        if a:
            pakai.setdefault(a, []).append({"kanal": p["id"], "nama": p["nama"], "aktif": bool(p["facebook"].get("aktif"))})
    for a in st["akun"]:
        a["channel"] = pakai.get(a["id"]) or []
    st["kanal"] = [{"id": p["id"], "nama": p["nama"]} for p in _kanal().daftar() if p["status"] != "draf"]
    return st


def hubungkan_facebook() -> dict:
    import secrets
    now = time.time()
    for s_ in [s_ for s_, t in _oauth_fb.items() if now - t > 900]:
        _oauth_fb.pop(s_, None)
    state = secrets.token_urlsafe(24)
    url = _fb().oauth_url(state)
    _oauth_fb[state] = now
    return {"url": url}


def callback_facebook(q: dict) -> str:
    """Selesaikan login Facebook → simpan token tiap Halaman. Kembalikan alamat tujuan (redirect) di panel."""
    def balik(ok: bool, pesan: str) -> str:
        return "/?" + urllib.parse.urlencode({"hubung": "ok" if ok else "galat", "pesan": pesan[:200]}) + "#/konektor"

    if (q.get("error") or [""])[0]:
        return balik(False, "Login Facebook dibatalkan")
    state, code = (q.get("state") or [""])[0], (q.get("code") or [""])[0]
    t = _oauth_fb.pop(state, None)
    if not t or time.time() - t > 900 or not code:
        return balik(False, "Sesi menghubungkan sudah kedaluwarsa — ulangi dari tombol Hubungkan Halaman Facebook")
    try:
        hal = _fb().tukar_kode(code)
    except Exception as e:
        return balik(False, str(e)[:180])
    lupakan("facebook")
    nama = ", ".join(h.get("nama") or h["id"] for h in hal)
    jurnal("Yoga", f"Halaman Facebook terhubung ke kantor lewat panel web: {nama}")
    return balik(True, f"Halaman Facebook terhubung: {nama} — pilih di Profil Channel untuk mengaktifkan")


def putuskan_facebook(pid: str) -> dict:
    for p in _kanal().daftar():
        if (p.get("facebook") or {}).get("akun") == pid:
            _kanal().ubah(p["id"], {"facebook.aktif": False, "facebook.akun": ""}, oleh="Bos (panel web: putuskan Facebook)")
    nama = _fb().putuskan(pid)
    jurnal("Yoga", f"Halaman Facebook {nama} diputuskan dari kantor lewat panel web")
    return {"ok": True, "pesan": f"{nama} diputuskan. Posting Facebook channel terkait dimatikan."}


def facebook_aksi(aksi: str, slug: str) -> dict:
    fb = _fb()
    if aksi == "kirim":
        fb.kirim_ulang(slug)
        jurnal("Yoga", f"Bos meminta {slug} dikirim (ulang) ke Facebook lewat panel web")
        return {"ok": True, "pesan": "Masuk antrean — diposting ke Facebook dalam ±5 menit"}
    if aksi == "lewati":
        fb.lewati(slug)
        jurnal("Yoga", f"Posting Facebook {slug} dilewati atas permintaan Bos")
        return {"ok": True, "pesan": "Posting Facebook video ini dilewati"}
    raise ValueError("aksi tidak dikenal")
