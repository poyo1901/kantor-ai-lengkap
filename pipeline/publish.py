"""publish.py — tahap Yoga: unggah video ke YouTube (YouTube Data API v3, unggahan resumable).

- Hanya dijalankan setelah Bos menekan ✅ (dipanggil bot Discord) atau manual: publish.py <slug>
- Metadata dari paket Yoga (`~/kantor-output/<slug>/publikasi.json`).
- Proyek API yang BELUM lolos audit YouTube: video otomatis terkunci private (aturan Google). Setelah audit lolos,
  isi `audit_lolos: true` di ~/.kantor-youtube/config.json agar video dijadwalkan tayang (publishAt).
- Banyak channel: token tiap channel di ~/.kantor-youtube/kanal/<channel_id>/ (dihubungkan dari panel web).
  `channel.json` = channel utama (dipakai bila paket tidak menyebut `kanal`).
"""
from __future__ import annotations

import datetime as dt
import json
import sys
from pathlib import Path

import konfigurasi as konf  # noqa: E402

from google.auth.transport.requests import AuthorizedSession, Request
from google.oauth2.credentials import Credentials

DIR = konf.rahasia("youtube")
KANAL = DIR / "kanal"
OUTPUT = konf.OUTPUT
CHUNK = 8 * 1024 * 1024
SCOPES = ["https://www.googleapis.com/auth/youtube.upload",
          "https://www.googleapis.com/auth/youtube.readonly",
          "https://www.googleapis.com/auth/yt-analytics.readonly"]


def _tulis_rahasia(p: Path, isi: str) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.parent.chmod(0o700)
    if p.parent.parent == KANAL:
        KANAL.chmod(0o700)
    tmp = p.with_name(p.name + ".baru")
    tmp.touch(mode=0o600)
    tmp.chmod(0o600)
    tmp.write_text(isi, encoding="utf-8")
    tmp.replace(p)


def kanal_utama() -> str | None:
    """Id channel utama (channel.json), atau channel pertama yang terhubung."""
    try:
        return json.loads((DIR / "channel.json").read_text())["id"]
    except Exception:
        return next((d.name for d in sorted(KANAL.glob("*"))
                     if (d / "token.json").is_file() or (d / "lokal.json").is_file()), None)  # + channel lokal


def jadikan_utama(kanal: str, judul: str = "?") -> None:
    (DIR / "channel.json").write_text(json.dumps({"id": kanal, "title": judul}, ensure_ascii=False))


def simpan_kanal(token_json: str, item: dict) -> str:
    """Simpan token + info satu channel (item = hasil channels.list mine=true). Kembalikan channel id."""
    kid = item["id"]
    _tulis_rahasia(KANAL / kid / "token.json", token_json)
    info_f = KANAL / kid / "info.json"
    lama = json.loads(info_f.read_text()) if info_f.is_file() else {}
    info = dict(lama, id=kid, judul=item["snippet"]["title"], handle=item["snippet"].get("customUrl"),
                ditambahkan=lama.get("ditambahkan") or dt.datetime.now().isoformat(timespec="seconds"),
                diperbarui=dt.datetime.now().isoformat(timespec="seconds"))
    info_f.write_text(json.dumps(info, ensure_ascii=False, indent=1))
    if not (DIR / "channel.json").is_file():
        jadikan_utama(kid, info["judul"])
    return kid


def judul_kanal(kanal: str | None) -> str:
    kanal = kanal or kanal_utama()
    for f in (KANAL / str(kanal) / "info.json", DIR / "channel.json"):
        try:
            d = json.loads(f.read_text())
            if d.get("id") == kanal:
                return d.get("judul") or d.get("title") or "?"
        except Exception:
            pass
    return "?"


def token_file(kanal: str | None = None) -> Path:
    k = kanal or kanal_utama()
    f = KANAL / str(k) / "token.json"
    if k and f.is_file():
        return f
    if kanal and kanal != kanal_utama():
        raise RuntimeError(f"Channel {kanal} belum terhubung — hubungkan dari panel web (Konektor)")
    return DIR / "token.json"  # format lama (sebelum banyak channel)


def session(kanal: str | None = None) -> AuthorizedSession:
    tok = token_file(kanal)
    if not tok.is_file():
        raise RuntimeError("YouTube belum terhubung — hubungkan channel dari panel web (Konektor)")
    creds = Credentials.from_authorized_user_file(str(tok))
    if not creds.valid:
        creds.refresh(Request())
        _tulis_rahasia(tok, creds.to_json())
    return AuthorizedSession(creds)


def config() -> dict:
    f = DIR / "config.json"
    # Tanpa config.json = channel tidak terkunci (terbukti 2026-10-15) → video dijadwalkan tayang (publishAt).
    # Bawaan lama {"audit_lolos": False} membuat SEMUA unggahan jatuh private tanpa jadwal.
    return json.loads(f.read_text()) if f.is_file() else {"audit_lolos": True}


# ------------------------------------------------------------------ kuota YouTube Data API (satu project, dipakai semua channel)
KUOTA_HARIAN = int(konf.nilai("youtube.kuota_harian", 10000))
UNIT_UNGGAH = 1600
CADANGAN = 150  # ruang untuk sinkron status di sisa hari


class KuotaHabis(RuntimeError):
    """Sisa kuota YouTube hari ini tidak cukup untuk satu unggahan — ditunda sampai kuota direset."""


def reset_kuota_terakhir() -> dt.datetime:
    """Kuota YouTube direset tengah malam waktu Pasifik (14.00/15.00 WIB). Kembalikan saat reset terakhir (aware)."""
    from zoneinfo import ZoneInfo
    pt = dt.datetime.now(ZoneInfo("America/Los_Angeles"))
    return pt.replace(hour=0, minute=0, second=0, microsecond=0)


def reset_kuota_berikut() -> dt.datetime:
    return reset_kuota_terakhir() + dt.timedelta(days=1)


def unit_terpakai() -> int:
    import pemakaian
    sejak = reset_kuota_terakhir().astimezone().replace(tzinfo=None)  # waktu lokal naif, sama dengan catatan pemakaian
    try:
        return sum(int(r.get("unit") or 0) for r in pemakaian.baca(sejak) if r.get("jenis") == "youtube")
    except Exception:
        return 0


def sisa_kuota() -> int:
    return KUOTA_HARIAN - unit_terpakai()


def upload(video: Path, meta: dict, log=print, kanal: str | None = None) -> dict:
    """Unggah video ke channel `kanal` (default: channel utama); kembalikan {id, url, status}."""
    if sisa_kuota() < UNIT_UNGGAH + CADANGAN:
        jam = reset_kuota_berikut().astimezone(konf.ZONA)
        raise KuotaHabis(f"kuota YouTube hari ini tinggal {sisa_kuota()} unit (perlu {UNIT_UNGGAH}) — "
                         f"diunggah otomatis setelah kuota direset ±{jam:%H.%M} {konf.ZONA_LABEL}")
    s = session(kanal)
    # Channel Bos terbukti TIDAK terkunci (2026-10-15: video API bisa diubah ke Publik di Studio) → jadwalkan tayang.
    # Bila YouTube suatu saat mengunci, status dibaca ulang setelah unggah dan dilaporkan (lihat verifikasi di bawah).
    audited = config().get("audit_lolos", True)
    tags, total = [], 0
    for t in meta.get("tags", []):  # batas total tag 500 karakter
        if total + len(t) + 2 > 480:
            break
        tags.append(t)
        total += len(t) + 2
    status = {"privacyStatus": "private", "selfDeclaredMadeForKids": bool(meta.get("made_for_kids", False)),
              "containsSyntheticMedia": False}   # keputusan Bos 2026-10-31: selalu "Tidak" (konten animasi, bukan realistis)
    publish_at = meta.get("publish_at")
    if audited and publish_at:
        t = dt.datetime.fromisoformat(publish_at)
        if t > dt.datetime.now(t.tzinfo) + dt.timedelta(minutes=30):
            status["publishAt"] = t.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        else:  # jam tayang sudah lewat/terlalu dekat (Bos menyetujui terlambat) → langsung publik
            status["privacyStatus"] = "public"
    body = {"snippet": {"title": meta["judul"][:100], "description": meta.get("deskripsi", "")[:4900], "tags": tags,
                        "categoryId": kategori(meta), "defaultLanguage": meta.get("bahasa", "id"),
                        "defaultAudioLanguage": meta.get("bahasa", "id")},
            "status": status}
    size = video.stat().st_size
    init = s.post("https://www.googleapis.com/upload/youtube/v3/videos",
                  params={"uploadType": "resumable", "part": "snippet,status"}, json=body,
                  headers={"X-Upload-Content-Type": "video/mp4", "X-Upload-Content-Length": str(size)})
    if init.status_code == 403 and "quotaExceeded" in init.text:  # hitungan kita meleset → percayai YouTube
        jam = reset_kuota_berikut().astimezone(konf.ZONA)
        raise KuotaHabis(f"YouTube menyatakan kuota harian habis — diunggah otomatis setelah reset ±{jam:%H.%M} {konf.ZONA_LABEL}")
    if init.status_code >= 300:
        raise RuntimeError(f"YouTube menolak permintaan unggah: HTTP {init.status_code} {init.text[:300]}")
    url = init.headers["Location"]
    try:  # kuota YouTube Data API: unggah video memakai porsi besar kuota harian project (perkiraan)
        import pemakaian
        pemakaian.catat("youtube", aksi="upload", kanal=kanal, unit=UNIT_UNGGAH)
    except Exception:
        pass
    sent = 0
    with video.open("rb") as f:
        while sent < size:
            chunk = f.read(CHUNK)
            end = sent + len(chunk) - 1
            r = s.put(url, data=chunk, headers={"Content-Range": f"bytes {sent}-{end}/{size}"})
            if r.status_code in (200, 201):
                vid = r.json()
                # verifikasi: baca ulang status dari YouTube (apakah jadwal tayang benar-benar terpasang)
                chk = s.get("https://www.googleapis.com/youtube/v3/videos", params={"part": "status", "id": vid["id"]}).json()
                st = (chk.get("items") or [{}])[0].get("status", vid.get("status", {}))
                terjadwal = st.get("publishAt")
                terkunci = (bool(status.get("publishAt")) and not terjadwal) or (status["privacyStatus"] == "public" and st.get("privacyStatus") != "public")
                log(f"   terunggah: https://youtu.be/{vid['id']} ({st.get('privacyStatus')}, jadwal {terjadwal or '-'})")
                return {"id": vid["id"], "url": f"https://youtu.be/{vid['id']}", "status": st.get("privacyStatus"),
                        "publish_at": terjadwal, "terkunci": terkunci, "audit_lolos": audited}
            if r.status_code != 308:
                raise RuntimeError(f"Unggah gagal: HTTP {r.status_code} {r.text[:300]}")
            rng = r.headers.get("Range")
            sent = int(rng.split("-")[1]) + 1 if rng else end + 1
    raise RuntimeError("Unggah berhenti tanpa jawaban akhir dari YouTube")


# Keputusan Bos 2026-11-01: hanya Hiburan (24) atau Film & Animasi (1) — tidak memakai Pendidikan (27).
KATEGORI_BOLEH = {"1", "24"}


def kategori(meta: dict) -> str:
    k = str(meta.get("kategori") or "24")
    return k if k in KATEGORI_BOLEH else "24"


class Ditunda(KuotaHabis):
    """Unggahan sengaja ditunda (mis. Short babak 2 teater diunggah sehari kemudian) — ditangani seperti kuota habis."""


def pasang_thumbnail(vid: str, img: Path, kanal: str | None, log=print) -> str:
    """Thumbnail khusus (video panjang). Butuh channel terverifikasi telepon; gagal → dicatat, unggahan tetap sah."""
    try:
        r = session(kanal).post("https://www.googleapis.com/upload/youtube/v3/thumbnails/set", params={"videoId": vid},
                                data=img.read_bytes(), headers={"Content-Type": "image/jpeg"})
        if r.status_code < 300:
            log("   thumbnail terpasang")
            return "ok"
        log(f"   thumbnail ditolak YouTube: HTTP {r.status_code} {r.text[:200]}")
        return f"gagal {r.status_code}"
    except Exception as e:
        log(f"   thumbnail gagal: {e}")
        return f"gagal: {str(e)[:120]}"


def lanjutkan(anak: str, url_induk: str, induk: str, log=print) -> None:
    """Video lanjutan (Short teater): sisipkan tautan video panjang, catat ✅ ikut induk, lalu unggah sekarang atau ditunda."""
    d = OUTPUT / anak
    f = d / "publikasi.json"
    if not f.is_file() or (d / "youtube.json").is_file():
        return
    m = json.loads(f.read_text(encoding="utf-8"))
    m["deskripsi"] = m.get("deskripsi", "").replace("{TAUTAN_PANJANG}", url_induk)
    f.write_text(json.dumps(m, ensure_ascii=False, indent=1), encoding="utf-8")
    (d / "keputusan.json").write_text(json.dumps({"keputusan": "setuju", "lewat": f"ikut ✅ {induk}",
                                                   "waktu": dt.datetime.now().strftime("%Y-%m-%d %H:%M")}, ensure_ascii=False))
    try:
        publish_slug(anak, log)
    except KuotaHabis as e:
        (d / "unggah-tertunda.json").write_text(json.dumps({"sejak": dt.datetime.now().isoformat(timespec="seconds"), "alasan": str(e),
                                                            "setelah": m.get("unggah_setelah")}, ensure_ascii=False), encoding="utf-8")
        log(f"   {anak}: ditunda — {e}")


def publish_slug(slug: str, log=print) -> dict:
    out = OUTPUT / slug
    meta = json.loads((out / "publikasi.json").read_text(encoding="utf-8"))
    kanal = meta.get("kanal") or kanal_utama()
    import lokal
    if lokal.adalah_lokal(kanal):  # channel lokal: simpan ke folder, tidak diunggah ke YouTube
        res = lokal.ekspor(slug, meta, kanal, log)
        res["kanal"] = kanal
        (out / "youtube.json").write_text(json.dumps(res, ensure_ascii=False, indent=1))
        for anak in meta.get("lanjutan", []):
            lanjutkan(anak, res["url"], slug, log)
        hist = konf.TIM / "yoga/catatan/riwayat-tayang.md"
        with hist.open("a", encoding="utf-8") as f:
            f.write(f"| {dt.date.today().isoformat()} | {lokal.judul(kanal)} | {meta['judul']} ({slug}) | - | - | "
                    f"tersimpan di folder (tanpa YouTube): {res['berkas']} |\n")
        return res
    if meta.get("unggah_setelah") and dt.date.today().isoformat() < meta["unggah_setelah"]:
        raise Ditunda(f"dijadwalkan diunggah mulai {meta['unggah_setelah']} (hemat kuota unggah)")
    res = upload(out / "video.mp4", meta, log, kanal)
    res["kanal"] = kanal
    (out / "youtube.json").write_text(json.dumps(res, ensure_ascii=False, indent=1))
    if (out / "thumbnail.jpg").is_file():
        res["thumbnail"] = pasang_thumbnail(res["id"], out / "thumbnail.jpg", kanal, log)
        (out / "youtube.json").write_text(json.dumps(res, ensure_ascii=False, indent=1))
    for anak in meta.get("lanjutan", []):  # teater serial: Short ikut ✅ video panjang, deskripsinya memuat tautannya
        lanjutkan(anak, res["url"], slug, log)
    hist = konf.TIM / "yoga/catatan/riwayat-tayang.md"
    ch = judul_kanal(kanal)
    with hist.open("a", encoding="utf-8") as f:
        f.write(f"| {dt.date.today().isoformat()} | {ch} | {meta['judul']} ({slug}) | {res['id']} | "
                f"{res.get('publish_at') or '-'} | {'terjadwal' if res.get('publish_at') else 'private (menunggu audit / publish manual)'} |\n")
    return res


if __name__ == "__main__":
    print(json.dumps(publish_slug(sys.argv[1]), ensure_ascii=False, indent=1))
