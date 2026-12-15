"""discord_out.py — pesan pipeline ke Discord: percakapan tim di #aktivitas & kartu hasil di channel tiap karyawan.

Memakai token bot yang sama dengan discord-bot (REST API, tanpa koneksi gateway). Kegagalan Discord tidak boleh
menghentikan produksi: semua fungsi publik menelan error dan hanya mencatatnya.
"""
from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from pathlib import Path

import konfigurasi as konf  # noqa: E402

HOME = konf.DATA
TOKEN_FILE = konf.rahasia("discord") / "token"
CHANNELS_FILE = konf.rahasia("discord") / "channels.json"
AVATAR_BASE = f"{konf.URL_PANEL}/_gw/assets/avatars"
FILE_LIMIT = 9.5 * 1024 * 1024

# nama → (jabatan, channel, warna, avatar) — sama dengan discord/kantor_discord.py
TEAM = {
    "raka":  ("Manajer", "raka｜manajer", 0xCC785C),
    "dimas": ("Riset Konten", "dimas｜riset-konten", 0x4CAF50),
    "sekar": ("Penulis Naskah", "sekar｜penulis-naskah", 0xAB47BC),
    "bayu":  ("Pengisi Suara", "bayu｜pengisi-suara", 0xFF6F00),
    "nadia": ("Editor Video", "nadia｜editor-video", 0x2ECC71),
    "laras": ("Quality Control", "laras｜quality-control", 0x3498DB),
    "yoga":  ("Publisher", "yoga｜publisher", 0x607D8B),
    "tari":  ("Analis Data", "tari｜analis-data", 0xE91E63),
}
STATUS_STYLE = {  # status kartu hasil → (label, warna)
    "ok":      ("✅ Cukup — diserahkan ke tahap berikutnya", 0x22C55E),
    "revisi":  ("🔁 Menunggu revisi", 0xF59E0B),
    "ditolak": ("⛔ Ditolak / dihentikan", 0xEF4444),
    "tunggu":  ("⏳ Menunggu persetujuan Bos", 0x3B82F6),
}

_log = print


def set_logger(fn) -> None:
    global _log
    _log = fn


def _channels() -> dict:
    try:
        return json.loads(CHANNELS_FILE.read_text())
    except Exception:
        return {}


def mention(name_or_channel: str) -> str:
    """Tautan channel Discord (<#id>) untuk nama karyawan atau nama channel."""
    key = TEAM[name_or_channel][1] if name_or_channel in TEAM else name_or_channel
    cid = _channels().get(key)
    return f"<#{cid}>" if cid else f"#{key}"


def _author(name: str) -> dict:
    jab = TEAM[name][0]
    return {"name": f"{name.title()} · {jab}", "icon_url": f"{AVATAR_BASE}/{name}.png"}


def preview(f: Path) -> Path:
    """Video > batas lampiran Discord → salinan pratinjau 720p yang lebih kecil (file asli tidak diubah)."""
    if f.suffix.lower() != ".mp4" or f.stat().st_size <= FILE_LIMIT:
        return f
    out = f.with_name(f.stem + "-pratinjau.mp4")
    if not out.exists() or out.stat().st_mtime < f.stat().st_mtime:
        import subprocess
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(f), "-vf", "scale=720:-2",
                        "-c:v", "libx264", "-crf", "28", "-preset", "veryfast", "-c:a", "aac", "-b:a", "96k", str(out)],
                       check=False, timeout=300)
    return out if out.exists() else f


def _post(channel_key: str, payload: dict, files: list[Path] | None = None) -> dict:
    cid = _channels().get(channel_key)
    if not cid:
        raise RuntimeError(f"channel {channel_key} belum ada")
    token = TOKEN_FILE.read_text().strip()
    files = [preview(f) for f in (files or []) if f and f.is_file()]
    big = [f for f in files if f.stat().st_size > FILE_LIMIT]
    files = [f for f in files if f not in big]
    if big:
        payload.setdefault("embeds", [{}])[-1].setdefault("footer", {})["text"] = (
            "Terlalu besar untuk Discord, ada di VPS: " + ", ".join(f.name for f in big))
    boundary = f"----kantorai{time.time_ns()}"
    body = (f"--{boundary}\r\nContent-Disposition: form-data; name=\"payload_json\"\r\n"
            f"Content-Type: application/json\r\n\r\n").encode() + json.dumps(payload).encode() + b"\r\n"
    for i, f in enumerate(files):
        body += (f"--{boundary}\r\nContent-Disposition: form-data; name=\"files[{i}]\"; filename=\"{f.name}\"\r\n"
                 f"Content-Type: application/octet-stream\r\n\r\n").encode() + f.read_bytes() + b"\r\n"
    body += f"--{boundary}--\r\n".encode()
    req = urllib.request.Request(f"https://discord.com/api/v10/channels/{cid}/messages", data=body, method="POST", headers={
        "Authorization": f"Bot {token}", "Content-Type": f"multipart/form-data; boundary={boundary}",
        "User-Agent": f"KantorAI ({konf.URL_PANEL}, 1.0)"})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                isi = r.read()
            try:
                return json.loads(isi or b"{}")   # objek pesan Discord (id dipakai untuk menutup kartu persetujuan)
            except ValueError:
                return {}
        except urllib.error.HTTPError as e:
            if e.code == 429 and attempt < 2:  # rate limit
                time.sleep(float(json.loads(e.read() or b"{}").get("retry_after", 2)) + 0.5)
                continue
            raise


def say(name: str, text: str, files: list[Path] | None = None, channel: str = "aktivitas") -> None:
    """Percakapan: satu pesan dari karyawan (kartu nama + avatar) — default ke #aktivitas."""
    try:
        _post(channel, {"embeds": [{"author": _author(name), "description": text[:4000], "color": TEAM[name][2]}]}, files)
    except Exception as e:
        _log(f"   [discord] gagal kirim pesan {name}: {e}")


def approval_buttons(slug: str) -> list[dict]:
    """Tombol persetujuan Bos — ditangani bot discord (custom_id `kantor:ok|no:<slug>`)."""
    return [{"type": 1, "components": [
        {"type": 2, "style": 3, "label": "Setujui", "emoji": {"name": "✅"}, "custom_id": f"kantor:ok:{slug}"[:100]},
        {"type": 2, "style": 4, "label": "Tolak + alasan", "emoji": {"name": "❌"}, "custom_id": f"kantor:no:{slug}"[:100]},
    ]}]


def result(name: str, title: str, status: str, summary: str, fields: list[tuple[str, str]] | None = None,
           files: list[Path] | None = None, components: list[dict] | None = None) -> None:
    """Kartu hasil kerja di channel karyawan itu sendiri (file terlampir + status, opsional tombol)."""
    label, color = STATUS_STYLE[status]
    embed = {"author": _author(name), "title": title[:256], "description": summary[:4000], "color": color,
             "fields": [{"name": "Status", "value": label, "inline": False}]
             + [{"name": k[:256], "value": (v or "-")[:1024], "inline": len(v or "") < 40} for k, v in (fields or [])]}
    payload = {"embeds": [embed]}
    if components:
        payload["components"] = components
    try:
        pesan = _post(TEAM[name][1], payload, files)
    except Exception as e:
        _log(f"   [discord] gagal kirim hasil {name}: {e}")
        return
    slug = next((b["custom_id"].split(":", 2)[2] for baris in (components or []) for b in baris.get("components", [])
                 if str(b.get("custom_id", "")).startswith("kantor:ok:")), None)
    if slug and pesan.get("id") and (konf.OUTPUT / slug).is_dir():   # kartu bertombol ✅/❌ → simpan untuk ditutup nanti
        (konf.OUTPUT / slug / "kartu-discord.json").write_text(json.dumps(
            {"channel": TEAM[name][1], "id": pesan["id"], "embed": embed}, ensure_ascii=False), encoding="utf-8")


def tutup_kartu(slug: str, status: str, warna: int = 0x22C55E) -> None:
    """Ganti status kartu persetujuan & buang tombol ✅/❌ — dipakai saat diputuskan di luar tombol Discord
    (persetujuan otomatis, panel web). Kartu yang dibuat sebelum fitur ini (tanpa kartu-discord.json) dilewati."""
    f = konf.OUTPUT / slug / "kartu-discord.json"
    try:
        k = json.loads(f.read_text(encoding="utf-8"))
        cid = _channels().get(k["channel"])
        if not cid:
            return
        embed = dict(k["embed"], color=warna)
        embed["fields"] = [dict(x, value=status) if x.get("name") == "Status" else x for x in embed.get("fields", [])]
        req = urllib.request.Request(f"https://discord.com/api/v10/channels/{cid}/messages/{k['id']}", method="PATCH",
                                     data=json.dumps({"embeds": [embed], "components": []}).encode(), headers={
                                         "Authorization": f"Bot {TOKEN_FILE.read_text().strip()}",
                                         "Content-Type": "application/json", "User-Agent": f"KantorAI ({konf.URL_PANEL}, 1.0)"})
        with urllib.request.urlopen(req, timeout=30) as r:
            r.read()
    except FileNotFoundError:
        return
    except Exception as e:
        _log(f"   [discord] gagal menutup kartu {slug}: {e}")


def error(text: str) -> None:
    try:
        _post("error-log", {"embeds": [{"description": f"⚠️ {text}"[:4000], "color": 0xEF4444}]})
    except Exception as e:
        _log(f"   [discord] gagal kirim error: {e}")
