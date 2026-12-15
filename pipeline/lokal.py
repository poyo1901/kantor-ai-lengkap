"""lokal.py — channel TANPA YouTube (perubahan pemilik 2026-12-15).

Channel lokal diperlakukan seperti channel YouTube di seluruh kantor (profil, jadwal, produksi, persetujuan), tetapi:
- tidak punya token Google; penandanya berkas `lokal.json` di ~/.kantor-youtube/kanal/<id>/ (id berbentuk UC… agar lolos
  semua pemeriksa id channel yang ada);
- setelah Bos menekan ✅ Setujui, video TIDAK diunggah: video + teks (judul, deskripsi, tag) disalin ke folder
  `[lokal] folder_video` di kantor.toml (bawaan: Desktop\\Video Kantor AI\\<nama channel>\\) untuk diunggah Bos sendiri
  ke TikTok/Instagram/platform lain;
- tidak ikut sinkron YouTube, statistik, atau analisis kurva (tidak ada datanya).

Catatan pembaruan: berkas ini dan sisipan bertanda "channel lokal" di publish.py, kanal.py, sync_youtube.py, putuskan.py,
web/akun.py, web/kantor_api.py, dan office/app/src/components/Panel.tsx adalah perubahan pemilik — pasang ulang bila
tertimpa pembaruan resmi (lihat PERUBAHAN-LOKAL.md).
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import secrets
import shutil
from pathlib import Path

import konfigurasi as konf  # noqa: E402

KANAL = konf.rahasia("youtube") / "kanal"
PENANDA = "lokal.json"


def adalah_lokal(kid: str | None) -> bool:
    return bool(kid) and (KANAL / str(kid) / PENANDA).is_file()


def daftar() -> list[str]:
    return [d.name for d in sorted(KANAL.glob("*")) if (d / PENANDA).is_file()] if KANAL.is_dir() else []


def _desktop() -> Path:
    rumah = Path(os.environ.get("USERPROFILE") or Path.home())
    for p in (rumah / "OneDrive" / "Desktop", rumah / "Desktop"):
        if p.is_dir():
            return p
    return rumah


def folder_video() -> Path:
    isi = konf.nilai("lokal.folder_video", "")
    return Path(os.path.expandvars(str(isi))).expanduser() if isi else _desktop() / "Video Kantor AI"


def buat(nama: str) -> str:
    """Buat channel lokal baru (status profil: draf). Kembalikan id-nya."""
    nama = re.sub(r"\s+", " ", str(nama or "")).strip()[:60]
    if not nama:
        raise ValueError("nama channel wajib diisi")
    if any((json.loads((KANAL / k / "info.json").read_text(encoding="utf-8")).get("judul") or "").lower() == nama.lower()
           for k in daftar() if (KANAL / k / "info.json").is_file()):
        raise ValueError(f"channel '{nama}' sudah ada")
    kid = "UClokal_" + secrets.token_hex(8)  # "UC" + 22 karakter
    d = KANAL / kid
    d.mkdir(parents=True, exist_ok=True)
    kini = dt.datetime.now().isoformat(timespec="seconds")
    (d / PENANDA).write_text(json.dumps({"lokal": True, "dibuat": kini}, ensure_ascii=False, indent=1), encoding="utf-8")
    (d / "info.json").write_text(json.dumps({"id": kid, "judul": nama, "handle": "tanpa YouTube", "lokal": True,
                                             "ditambahkan": kini, "diperbarui": kini}, ensure_ascii=False, indent=1), encoding="utf-8")
    utama = konf.rahasia("youtube") / "channel.json"
    if not utama.is_file():
        utama.write_text(json.dumps({"id": kid, "title": nama}, ensure_ascii=False), encoding="utf-8")
    return kid


def judul(kid: str) -> str:
    try:
        return json.loads((KANAL / kid / "info.json").read_text(encoding="utf-8")).get("judul") or kid
    except Exception:
        return kid


def _aman(s: str, n: int = 70) -> str:
    s = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "", str(s or "")).strip().rstrip(".")
    return s[:n].strip() or "video"


def ekspor(slug: str, meta: dict, kanal: str, log=print) -> dict:
    """Ganti unggah YouTube: salin video + teks ke folder video channel lokal. Kembalikan isi youtube.json."""
    out = konf.OUTPUT / slug
    video = out / "video.mp4"
    if not video.is_file():
        raise RuntimeError(f"video.mp4 tidak ditemukan di {out}")
    tujuan = folder_video() / _aman(judul(kanal), 60)
    tujuan.mkdir(parents=True, exist_ok=True)
    dasar = f"{slug[:10]} - {_aman(meta.get('judul'))}"
    mp4 = tujuan / f"{dasar}.mp4"
    shutil.copy2(video, mp4)
    tags = [str(t).strip() for t in (meta.get("tags") or []) if str(t).strip()]
    hashtag = " ".join("#" + re.sub(r"\W+", "", t) for t in tags if re.sub(r"\W+", "", t))
    teks = (f"JUDUL\n{meta.get('judul', '')}\n\nDESKRIPSI / CAPTION\n{meta.get('deskripsi', '').strip()}\n\n"
            f"HASHTAG\n{hashtag}\n\nTAG (dipisah koma)\n{', '.join(tags)}\n\n"
            f"Produksi: {slug} · disiapkan {dt.datetime.now():%Y-%m-%d %H:%M} · jam tayang rencana: {meta.get('publish_at') or '-'}\n")
    (tujuan / f"{dasar}.txt").write_text(teks, encoding="utf-8")
    if (out / "thumbnail.jpg").is_file():
        shutil.copy2(out / "thumbnail.jpg", tujuan / f"{dasar}.jpg")
    log(f"   tersimpan (tanpa YouTube): {mp4}")
    return {"id": None, "url": str(mp4), "status": "tersimpan", "publish_at": None, "terkunci": False,
            "lokal": True, "berkas": str(mp4), "folder": str(tujuan), "judul": meta.get("judul"),
            "tersimpan": dt.datetime.now().isoformat(timespec="seconds")}
