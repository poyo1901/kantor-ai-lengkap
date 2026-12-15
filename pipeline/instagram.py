"""instagram.py — publikasi otomatis video yang sudah disetujui Bos ke Instagram Reels (PRD-INSTAGRAM.md).

Jalur: "Instagram API with Instagram Login" (akun Professional, tanpa Facebook Page). Meta mengambil video dari URL
publik → kantor menyediakan tautan sekali pakai https://<panel>/kantor-media/<token>.mp4 (berlaku 60 menit, dicabut
setelah posting). Karena itu hanya bisa di mode server (panel beralamat publik); mode lokal menyusul (jalur resumable).

Alur (tanpa mengubah jalur persetujuan): ✅ Bos → <slug>/keputusan.json. Penjadwal (slot tiap 5 menit) menjalankan
`instagram.py --jalankan`: video disetujui dari channel yang Instagram-nya aktif → antrean <slug>/instagram.json
(jadwal = jam tayang channel, atau segera) → saat jatuh tempo: container REELS → tunggu FINISHED → media_publish.
Gagal → dicoba sekali lagi (audio di-encode ulang 128 kbps), lalu dilaporkan ke Discord & panel.

Data:  ~/.kantor-instagram/{app_id, app_secret}                 kredensial aplikasi Meta (Konektor)
       ~/.kantor-instagram/akun/<ig_id>/{token.json, info.json} token 60 hari (disegarkan otomatis) + profil akun
       ~/kantor-output/<slug>/instagram.json                     status posting per video
       ~/kantor-output/.media-publik.json                        tautan media sekali pakai yang masih berlaku

  instagram.py --jalankan | --kirim <slug> | --lewati <slug> | --sinkron | --status
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import secrets
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import konfigurasi as konf  # noqa: E402

DIR = konf.rahasia("instagram")
AKUN = DIR / "akun"
OUT = konf.OUTPUT
MEDIA = OUT / ".media-publik.json"
LOCK = OUT / ".instagram.lock"
CALLBACK = f"{konf.URL_PANEL}/kantor-api/instagram/callback"
# Alamat API bisa diarahkan ke server tiruan saat pengujian (KANTOR_IG_GRAPH / KANTOR_IG_API / KANTOR_IG_OAUTH)
GRAPH = os.environ.get("KANTOR_IG_GRAPH", "https://graph.instagram.com").rstrip("/")
API = os.environ.get("KANTOR_IG_API", "https://api.instagram.com").rstrip("/")
OAUTH = os.environ.get("KANTOR_IG_OAUTH", "https://www.instagram.com/oauth/authorize")
VERSI = str(konf.nilai("instagram.versi_api", "v25.0"))
IZIN = ("instagram_business_basic", "instagram_business_content_publish")
MEDIA_MENIT = 60          # umur tautan video publik
TUNGGU_PROSES = 10 * 60   # maks menunggu Meta memproses video (dtk)
SEGAR_HARI = 7            # token disegarkan bila terakhir disegarkan ≥ 7 hari lalu (token berlaku 60 hari)
MAKS_PERCOBAAN = 2
JENDELA_HARI = 3          # hanya video yang disetujui ≤ 3 hari terakhir yang diantrekan
TOKEN_RE = re.compile(r"^[A-Za-z0-9_-]{43}$")
ID_RE = re.compile(r"^\d{5,25}$")


class GalatIG(RuntimeError):
    pass


def log(teks: str) -> None:
    print(f"[{konf.sekarang():%H:%M:%S}] {teks}", flush=True)


def rjson(p: Path, default=None):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return default


def wjson(p: Path, data, rahasia: bool = False) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(p.name + ".baru")
    if rahasia:
        for d in (DIR, AKUN, p.parent):
            if d.is_dir():
                os.chmod(d, 0o700)
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(json.dumps(data, ensure_ascii=False, indent=1))
    else:
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, p)


def _iso(t: dt.datetime) -> str:
    return t.isoformat(timespec="seconds")


def _waktu(s: str | None) -> dt.datetime | None:
    """ISO (boleh berzona) → waktu kantor naif."""
    if not s:
        return None
    try:
        t = dt.datetime.fromisoformat(str(s).replace("Z", "+00:00"))
    except ValueError:
        try:
            t = dt.datetime.strptime(str(s)[:16], "%Y-%m-%d %H:%M")
        except ValueError:
            return None
    return t.astimezone(konf.ZONA).replace(tzinfo=None) if t.tzinfo else t


def didukung() -> tuple[bool, str]:
    """Instagram Login mewajibkan URL video publik → panel harus beralamat publik (mode server)."""
    host = urllib.parse.urlparse(konf.URL_PANEL).hostname or ""
    if host in ("localhost", "127.0.0.1", "::1") or host.endswith(".localhost") or not konf.URL_PANEL.startswith("https://"):
        return False, "Instagram butuh alamat panel publik (https). Untuk sekarang hanya tersedia di mode server/VPS."
    return True, ""


# ------------------------------------------------------------------ HTTP ke Meta
def _http(method: str, url: str, params: dict | None = None, data: dict | None = None,
          headers: dict | None = None, timeout: int = 60) -> tuple[int, dict]:
    if params:
        url += ("&" if "?" in url else "?") + urllib.parse.urlencode(params)
    body = urllib.parse.urlencode(data).encode() if data is not None else None
    req = urllib.request.Request(url, data=body, method=method, headers=headers or {})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            teks = r.read().decode("utf-8", "replace")
            kode = r.status
    except urllib.error.HTTPError as e:
        teks, kode = e.read().decode("utf-8", "replace"), e.code
    except Exception as e:
        return 0, {"error": {"message": f"koneksi gagal: {e}"}}
    try:
        return kode, json.loads(teks) if teks else {}
    except ValueError:
        return kode, {"error": {"message": teks[:300]}}


def _pesan(res: dict) -> str:
    e = res.get("error") or {}
    if isinstance(e, dict):
        return " · ".join(str(x) for x in (e.get("message"), e.get("error_user_msg"), e.get("code")) if x) or json.dumps(res)[:300]
    return str(res.get("error_message") or e)[:300]


def _graph(method: str, jalur: str, token: str, params: dict | None = None, data: dict | None = None) -> dict:
    url = f"{GRAPH}/{VERSI}/{jalur.lstrip('/')}"
    if method == "GET":
        kode, res = _http("GET", url, params={**(params or {}), "access_token": token})
    else:
        kode, res = _http(method, url, params=params, data={**(data or {}), "access_token": token})
    if kode != 200 or "error" in res:
        raise GalatIG(f"{jalur.split('?')[0]}: HTTP {kode} {_pesan(res)}")
    return res


# ------------------------------------------------------------------ aplikasi Meta & akun
def app() -> dict | None:
    try:
        a = {"app_id": (DIR / "app_id").read_text(encoding="utf-8").strip(),
             "app_secret": (DIR / "app_secret").read_text(encoding="utf-8").strip()}
    except OSError:
        return None
    return a if a["app_id"] and a["app_secret"] else None


def oauth_url(state: str) -> str:
    a = app()
    if not a:
        raise ValueError("Simpan dulu 'Aplikasi Meta (Instagram)' di Konektor → Kunci API")
    ok, alasan = didukung()
    if not ok:
        raise ValueError(alasan)
    return OAUTH + "?" + urllib.parse.urlencode({
        "client_id": a["app_id"], "redirect_uri": CALLBACK, "response_type": "code", "scope": ",".join(IZIN),
        "state": state, "enable_fb_login": "false", "force_reauth": "true"})


def tukar_kode(code: str) -> dict:
    """Kode OAuth → token pendek → token panjang (60 hari) → simpan akun. Kembalikan info akun."""
    a = app()
    if not a:
        raise GalatIG("aplikasi Meta belum disimpan")
    code = code.split("#")[0].strip()
    kode, res = _http("POST", f"{API}/oauth/access_token", data={
        "client_id": a["app_id"], "client_secret": a["app_secret"], "grant_type": "authorization_code",
        "redirect_uri": CALLBACK, "code": code})
    isi = (res.get("data") or [res])[0] if isinstance(res.get("data"), list) else res
    if kode != 200 or not isi.get("access_token"):
        raise GalatIG(f"Instagram menolak penukaran kode: {_pesan(res)}")
    izin = isi.get("permissions") or ""
    izin = set(izin.split(",") if isinstance(izin, str) else izin)
    kurang = [i for i in IZIN if izin and i not in izin]
    if kurang:
        raise GalatIG(f"izin belum lengkap ({', '.join(kurang)}) — ulangi dan izinkan semua")
    kode, panjang = _http("GET", f"{GRAPH}/access_token", params={
        "grant_type": "ig_exchange_token", "client_secret": a["app_secret"], "access_token": isi["access_token"]})
    if kode != 200 or not panjang.get("access_token"):
        raise GalatIG(f"gagal mendapat token jangka panjang: {_pesan(panjang)}")
    token = panjang["access_token"]
    me = _graph("GET", "me", token, {"fields": "user_id,username,name,profile_picture_url,followers_count,account_type,media_count"})
    ig = str(me.get("user_id") or me.get("id") or "")
    if not ID_RE.match(ig):
        raise GalatIG("ID akun Instagram tidak dikenali")
    if me.get("account_type") and str(me["account_type"]).upper() not in ("BUSINESS", "MEDIA_CREATOR", "CREATOR"):
        raise GalatIG(f"@{me.get('username')} belum akun Professional (Creator/Business) — ubah di aplikasi Instagram")
    now = konf.sekarang()
    lama = rjson(AKUN / ig / "info.json", {}) or {}
    wjson(AKUN / ig / "token.json", {"access_token": token, "izin": sorted(izin), "dibuat": _iso(now), "disegarkan": _iso(now),
                                     "kedaluwarsa": _iso(now + dt.timedelta(seconds=int(panjang.get("expires_in") or 5184000)))},
          rahasia=True)
    info = {"id": ig, "username": me.get("username"), "nama": me.get("name"), "foto": me.get("profile_picture_url"),
            "pengikut": me.get("followers_count"), "jenis": me.get("account_type"), "jumlah_media": me.get("media_count"),
            "ditambahkan": lama.get("ditambahkan") or _iso(now), "diperbarui": _iso(now)}
    wjson(AKUN / ig / "info.json", info)
    return info


def daftar_akun() -> list[dict]:
    out = []
    for d in sorted(AKUN.glob("*")) if AKUN.is_dir() else []:
        if not (ID_RE.match(d.name) and (d / "token.json").is_file()):
            continue
        info = rjson(d / "info.json", {}) or {"id": d.name}
        tok = rjson(d / "token.json", {}) or {}
        kd = _waktu(tok.get("kedaluwarsa"))
        sisa = (kd - konf.sekarang()).days if kd else None
        out.append({**info, "id": d.name, "kedaluwarsa": tok.get("kedaluwarsa"), "disegarkan": tok.get("disegarkan"),
                    "sisa_hari": sisa, "perlu_ulang": bool(tok.get("galat")) or (sisa is not None and sisa < 0),
                    "galat": tok.get("galat")})
    return out


def _token(ig: str) -> str:
    tok = rjson(AKUN / ig / "token.json", {}) or {}
    if not tok.get("access_token"):
        raise GalatIG("akun Instagram belum terhubung — hubungkan di Konektor")
    kd = _waktu(tok.get("kedaluwarsa"))
    if kd and kd < konf.sekarang():
        raise GalatIG("token Instagram kedaluwarsa — hubungkan ulang akun di Konektor")
    return tok["access_token"]


def segarkan(ig: str, paksa: bool = False) -> bool:
    """Perpanjang token 60 hari (syarat Meta: token berumur ≥ 24 jam & belum kedaluwarsa)."""
    f = AKUN / ig / "token.json"
    tok = rjson(f, {}) or {}
    if not tok.get("access_token"):
        return False
    now = konf.sekarang()
    terakhir = _waktu(tok.get("disegarkan")) or _waktu(tok.get("dibuat")) or now
    if now - terakhir < (dt.timedelta(hours=24) if paksa else dt.timedelta(days=SEGAR_HARI)):
        return False
    kode, res = _http("GET", f"{GRAPH}/refresh_access_token", params={"grant_type": "ig_refresh_token", "access_token": tok["access_token"]})
    if kode != 200 or not res.get("access_token"):
        tok["galat"] = f"gagal disegarkan: {_pesan(res)}"[:300]
        wjson(f, tok, rahasia=True)
        return False
    tok.update(access_token=res["access_token"], disegarkan=_iso(now), galat=None,
               kedaluwarsa=_iso(now + dt.timedelta(seconds=int(res.get("expires_in") or 5184000))))
    wjson(f, tok, rahasia=True)
    return True


def putuskan(ig: str) -> str:
    if not ID_RE.match(ig) or not (AKUN / ig).is_dir():
        raise ValueError("akun Instagram tidak dikenal")
    nama = (rjson(AKUN / ig / "info.json", {}) or {}).get("username") or ig
    for f in (AKUN / ig).glob("*"):
        f.unlink(missing_ok=True)
    (AKUN / ig).rmdir()
    return nama


# ------------------------------------------------------------------ caption
_YT_RE = re.compile(r"subscribe|youtube|langganan|shorts? baru|lonceng", re.I)
_BUANG_TAG = {"shorts", "short", "youtubeshorts", "ytshorts", "shortsvideo"}


def _hashtag(t: str) -> str:
    return re.sub(r"[^\w]", "", str(t).lower().replace(" ", ""))[:40]


def caption(pub: dict, prof: dict | None = None) -> str:
    """Caption Instagram dari paket publikasi (tanpa panggilan AI): judul, deskripsi, ajakan, ≤ 30 hashtag, ≤ 2.200 karakter."""
    sendiri = (pub.get("instagram") or {}).get("caption")
    if sendiri:
        return str(sendiri)[:2200]
    judul = str(pub.get("judul") or "").strip()
    desk = "\n".join(b for b in str(pub.get("deskripsi") or "").splitlines() if not _YT_RE.search(b)).strip()
    desk = re.sub(r"(?m)^\s*#\S+(\s+#\S+)*\s*$", "", desk).strip()  # baris hashtag bawaan YouTube
    nama = (prof or {}).get("nama")
    ajak = f"Ikuti {nama} untuk video seperti ini setiap hari ✨" if nama else ""
    tags, lihat = [], set()
    for t in list(pub.get("tags") or []) + (["reels"] if pub.get("tags") else []):
        h = _hashtag(t)
        if h and h not in lihat and h not in _BUANG_TAG and not h.isdigit():
            lihat.add(h)
            tags.append("#" + h)
    tags = tags[:30]
    ekor = "\n\n".join(x for x in (ajak, " ".join(tags)) if x)
    ruang = 2200 - len(judul) - len(ekor) - 6
    if len(desk) > ruang:
        desk = desk[:max(0, ruang - 1)].rsplit(" ", 1)[0] + "…"
    return "\n\n".join(x for x in (judul, desk, ekor) if x)[:2200]


# ------------------------------------------------------------------ tautan media publik sekali pakai
def _media_baca() -> dict:
    now = time.time()
    return {k: v for k, v in (rjson(MEDIA, {}) or {}).items() if v.get("habis", 0) > now}


def buat_media(slug: str, berkas: Path, menit: int = MEDIA_MENIT) -> tuple[str, str]:
    berkas = berkas.resolve()
    if OUT.resolve() not in berkas.parents or not berkas.is_file():
        raise GalatIG("berkas video tidak valid")
    t = secrets.token_urlsafe(32)  # 43 karakter
    d = _media_baca()
    d[t] = {"slug": slug, "berkas": str(berkas), "habis": time.time() + menit * 60}
    wjson(MEDIA, d)
    return t, f"{konf.URL_PANEL}/kantor-media/{t}.mp4"


def berkas_media(token: str) -> Path | None:
    """Dipakai kantor_api (rute publik /kantor-media/<token>.mp4): hanya token sah yang belum habis."""
    if not TOKEN_RE.match(token or ""):
        return None
    v = _media_baca().get(token)
    if not v:
        return None
    p = Path(v["berkas"]).resolve()
    return p if OUT.resolve() in p.parents and p.is_file() else None


def cabut_media(token: str | None) -> None:
    d = _media_baca()
    if token:
        d.pop(token, None)
    wjson(MEDIA, d)


# ------------------------------------------------------------------ antrean & posting
def _kanal():
    import kanal
    return kanal


def _jurnal(teks: str) -> None:
    try:
        sys.path.insert(0, str(konf.KODE_CHAT))
        import kantor_chat
        kantor_chat.jurnal("Yoga", teks)
    except Exception:
        pass


def _discord(fungsi: str, *args, **kw) -> None:
    try:
        import discord_out as dc
        getattr(dc, fungsi)(*args, **kw)
    except Exception as e:
        log(f"   [discord] {e}")


def _kanal_video(d: Path, pub: dict) -> str | None:
    run = rjson(d / "run.json", {}) or {}
    return pub.get("kanal") or run.get("kanal") or _kanal()._utama()


def antre_baru() -> list[str]:
    """Video yang sudah ✅ dari channel ber-Instagram aktif → antrean (sekali per video)."""
    k = _kanal()
    profil = {p["id"]: p for p in k.daftar()}
    batas = konf.sekarang() - dt.timedelta(days=JENDELA_HARI)
    baru = []
    for kf in sorted(OUT.glob("20*-*/keputusan.json")):
        d = kf.parent
        if (d / "instagram.json").is_file() or not (d / "publikasi.json").is_file():
            continue
        kep = rjson(kf, {}) or {}
        waktu = _waktu(kep.get("waktu"))
        if kep.get("keputusan") != "setuju" or not waktu or waktu < batas:
            continue
        pub = rjson(d / "publikasi.json", {}) or {}
        prof = profil.get(_kanal_video(d, pub) or "")
        ig = (prof or {}).get("instagram") or {}
        if not (ig.get("aktif") and ig.get("akun")):
            continue
        mulai = _waktu(ig.get("aktif_sejak"))
        if mulai and waktu < mulai.replace(second=0, microsecond=0):  # disetujui sebelum IG diaktifkan (keputusan per menit)
            continue
        jadwal = konf.sekarang()
        if ig.get("waktu", "jam_tayang") == "jam_tayang":
            jadwal = max(jadwal, _waktu(pub.get("publish_at")) or jadwal)
        wjson(d / "instagram.json", {"status": "antre", "akun": ig["akun"], "kanal": prof["id"], "jadwal": _iso(jadwal),
                                    "caption": caption(pub, prof), "percobaan": 0, "dibuat": _iso(konf.sekarang())})
        baru.append(d.name)
        log(f"antre Instagram: {d.name} → @{_username(ig['akun'])} pada {jadwal:%d/%m %H.%M}")
    return baru


def _username(ig: str) -> str:
    return (rjson(AKUN / ig / "info.json", {}) or {}).get("username") or ig


def _video_ig(d: Path, ulang_audio: bool) -> Path:
    v = d / "video.mp4"
    if not v.is_file():
        raise GalatIG("video.mp4 sudah tidak ada di server")
    if not ulang_audio:
        return v
    out = d / "video-ig.mp4"  # cadangan: audio AAC 128 kbps / 48 kHz + moov di depan (spesifikasi Reels)
    if not out.is_file() or out.stat().st_mtime < v.stat().st_mtime:
        r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(v), "-c:v", "copy", "-c:a", "aac", "-b:a", "128k",
                            "-ar", "48000", "-movflags", "+faststart", str(out)], capture_output=True, text=True, timeout=600)
        if r.returncode:
            raise GalatIG(f"encode ulang gagal: {r.stderr[-200:]}")
    return out


def kirim(slug: str) -> dict:
    """Posting satu video sekarang (dipanggil penjadwal saat jatuh tempo, atau tombol Kirim ulang)."""
    d = OUT / slug
    f = d / "instagram.json"
    s = rjson(f, {}) or {}
    if not s:
        raise ValueError("video ini tidak ada di antrean Instagram")
    ok, alasan = didukung()
    if not ok:
        raise GalatIG(alasan)
    ig = s["akun"]
    token = _token(ig)
    s.update(status="memproses", mulai=_iso(konf.sekarang()), percobaan=int(s.get("percobaan") or 0) + 1, galat=None)
    wjson(f, s)
    media_tok = None
    try:
        lim = _graph("GET", f"{ig}/content_publishing_limit", token, {"fields": "quota_usage,config"})
        row = (lim.get("data") or [{}])[0]
        total = (row.get("config") or {}).get("quota_total")
        if total and int(row.get("quota_usage") or 0) >= int(total):
            s.update(status="antre", jadwal=_iso(konf.sekarang() + dt.timedelta(hours=1)), percobaan=s["percobaan"] - 1,
                     galat=f"batas posting harian Instagram tercapai ({row.get('quota_usage')}/{total}) — dicoba 1 jam lagi")
            wjson(f, s)
            return s
        wadah = s.get("container_id")
        if wadah:  # lanjutan setelah terputus: pakai wadah lama bila masih berlaku
            st = _graph("GET", wadah, token, {"fields": "status_code"}).get("status_code")
            if st in ("ERROR", "EXPIRED"):
                wadah = None
            elif st == "PUBLISHED":  # sudah terbit sebelum proses ini terputus
                return _selesai(d, s, token)
        if not wadah:
            video = _video_ig(d, ulang_audio=s["percobaan"] > 1)
            media_tok, url = buat_media(slug, video)
            res = _graph("POST", f"{ig}/media", token, data={
                "media_type": "REELS", "video_url": url, "caption": s.get("caption") or "", "share_to_feed": "true",
                "thumb_offset": "1000"})
            wadah = str(res.get("id") or "")
            if not wadah:
                raise GalatIG("Instagram tidak memberi ID wadah")
            s["container_id"] = wadah
            wjson(f, s)
        batas = time.time() + TUNGGU_PROSES
        while True:
            st = _graph("GET", wadah, token, {"fields": "status_code,status"})
            kode = st.get("status_code")
            if kode == "FINISHED":
                break
            if kode in ("ERROR", "EXPIRED"):
                s["container_id"] = None
                raise GalatIG(f"Instagram menolak video ({kode}): {st.get('status') or '-'}")
            if time.time() > batas:
                raise GalatIG("Instagram belum selesai memproses video setelah 10 menit")
            time.sleep(20)
        pub = _graph("POST", f"{ig}/media_publish", token, data={"creation_id": wadah})
        s["media_id"] = str(pub.get("id") or "")
        return _selesai(d, s, token)
    except Exception as e:
        lagi = s["percobaan"] < MAKS_PERCOBAAN
        s.update(status="antre" if lagi else "gagal", galat=str(e)[:400],
                 jadwal=_iso(konf.sekarang() + dt.timedelta(minutes=10)) if lagi else s.get("jadwal"))
        wjson(f, s)
        log(f"GAGAL Instagram {slug} (percobaan {s['percobaan']}): {e}")
        if not lagi:
            pesan = f"Instagram {slug} gagal diposting: {str(e)[:250]}"
            _discord("error", pesan)
            _discord("say", "yoga", f"Bos, video **{slug}** gagal diposting ke Instagram (@{_username(ig)}): {str(e)[:200]}. "
                                    "Videonya aman — bisa dikirim ulang dari panel (Persetujuan/Produksi).")
            _jurnal(pesan)
        return s
    finally:
        if media_tok:
            cabut_media(media_tok)


def _selesai(d: Path, s: dict, token: str) -> dict:
    if s.get("media_id"):
        try:
            m = _graph("GET", s["media_id"], token, {"fields": "permalink,timestamp"})
            s.update(permalink=m.get("permalink"), terbit=m.get("timestamp"))
        except Exception:
            pass
    s.update(status="terposting", selesai=_iso(konf.sekarang()), galat=None, container_id=s.get("container_id"))
    wjson(d / "instagram.json", s)
    (d / "video-ig.mp4").unlink(missing_ok=True)
    pub = rjson(d / "publikasi.json", {}) or {}
    tautan = s.get("permalink") or "(tautan menyusul)"
    log(f"TERPOSTING Instagram {d.name}: {tautan}")
    _jurnal(f"Memposting {d.name} ke Instagram @{_username(s['akun'])}: {tautan}")
    _discord("result", "yoga", f"📸 Instagram: {pub.get('judul') or d.name}", "ok",
             f"Tayang di Instagram **@{_username(s['akun'])}**\n{tautan}")
    return s


def jatuh_tempo() -> list[str]:
    now = konf.sekarang()
    out = []
    for f in sorted(OUT.glob("20*-*/instagram.json")):
        s = rjson(f, {}) or {}
        mulai = _waktu(s.get("mulai"))
        macet = s.get("status") == "memproses" and mulai and now - mulai > dt.timedelta(minutes=30)  # proses lama mati
        if (s.get("status") == "antre" and (_waktu(s.get("jadwal")) or now) <= now) or macet:
            out.append(f.parent.name)
    return out


def jalankan() -> int:
    """Satu putaran penjadwal (tiap 5 menit dari slot.py): antrekan yang baru disetujui, posting yang jatuh tempo."""
    ok, _ = didukung()
    if not ok or not app():
        return 0
    import sistem
    if sistem.kunci_dipegang(LOCK):
        return 0
    LOCK.parent.mkdir(parents=True, exist_ok=True)
    LOCK.write_text(str(os.getpid()))
    try:
        antre_baru()
        for slug in jatuh_tempo():
            log(f"posting Instagram: {slug}")
            kirim(slug)
        cabut_media(None)  # bersihkan tautan yang sudah habis
    finally:
        LOCK.unlink(missing_ok=True)
    return 0


def ada_pekerjaan() -> bool:
    """Cek murah untuk slot.py: perlu menyalakan --jalankan? (ada channel ber-Instagram aktif)."""
    if not app() or not AKUN.is_dir():
        return False
    try:
        return any((p.get("instagram") or {}).get("aktif") for p in _kanal().daftar())
    except Exception:
        return False


def kirim_ulang(slug: str) -> dict:
    """Tombol "Kirim ulang" / `kantor instagram kirim`: hanya untuk video yang sudah ✅."""
    d = OUT / slug
    kep = rjson(d / "keputusan.json", {}) or {}
    if kep.get("keputusan") != "setuju":
        raise ValueError("video ini belum disetujui Bos — tidak boleh diposting")
    s = rjson(d / "instagram.json", {}) or {}
    if s.get("status") == "terposting":
        raise ValueError("video ini sudah tayang di Instagram")
    if not s:
        pub = rjson(d / "publikasi.json", {}) or {}
        prof = next((p for p in _kanal().daftar() if p["id"] == _kanal_video(d, pub)), None)
        ig = (prof or {}).get("instagram") or {}
        if not ig.get("akun"):
            raise ValueError("channel video ini belum punya akun Instagram (Profil Channel → Instagram)")
        s = {"akun": ig["akun"], "kanal": prof["id"], "caption": caption(pub, prof), "dibuat": _iso(konf.sekarang())}
    s.update(status="antre", jadwal=_iso(konf.sekarang()), percobaan=0, galat=None)
    wjson(d / "instagram.json", s)
    return s


def lewati(slug: str) -> dict:
    f = OUT / slug / "instagram.json"
    s = rjson(f, {}) or {}
    if not s:
        raise ValueError("video ini tidak ada di antrean Instagram")
    if s.get("status") in ("terposting", "memproses"):
        raise ValueError(f"tidak bisa dilewati (status {s['status']})")
    s.update(status="dilewati", galat=None)
    wjson(f, s)
    return s


def sinkron() -> None:
    """Dipanggil sync_youtube.py: segarkan token yang sudah ≥ 7 hari + statistik ringan posting 14 hari terakhir."""
    for a in daftar_akun():
        try:
            if segarkan(a["id"]):
                log(f"token Instagram @{a.get('username')} diperpanjang")
        except Exception as e:
            log(f"segarkan token @{a.get('username')} gagal: {e}")
    batas = konf.sekarang() - dt.timedelta(days=14)
    for f in sorted(OUT.glob("20*-*/instagram.json")):
        s = rjson(f, {}) or {}
        if s.get("status") != "terposting" or not s.get("media_id") or (_waktu(s.get("selesai")) or batas) < batas:
            continue
        try:
            m = _graph("GET", s["media_id"], _token(s["akun"]), {"fields": "like_count,comments_count,permalink"})
            s["statistik"] = {"suka": m.get("like_count"), "komentar": m.get("comments_count"), "diperbarui": _iso(konf.sekarang())}
            s["permalink"] = m.get("permalink") or s.get("permalink")
            wjson(f, s)
        except Exception as e:
            log(f"statistik Instagram {f.parent.name}: {e}")


def status() -> dict:
    ok, alasan = didukung()
    a = app()
    return {"didukung": ok, "alasan": alasan, "aplikasi": bool(a), "app_id": (a or {}).get("app_id"),
            "callback": CALLBACK, "akun": daftar_akun()}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--jalankan", action="store_true")
    g.add_argument("--kirim")
    g.add_argument("--lewati")
    g.add_argument("--sinkron", action="store_true")
    g.add_argument("--status", action="store_true")
    x = ap.parse_args()
    if x.jalankan:
        sys.exit(jalankan())
    if x.kirim:
        kirim_ulang(x.kirim)
        print(json.dumps(kirim(x.kirim), ensure_ascii=False, indent=1))
    elif x.lewati:
        print(json.dumps(lewati(x.lewati), ensure_ascii=False, indent=1))
    elif x.sinkron:
        sinkron()
    else:
        print(json.dumps({**status(), "antrean": [f.parent.name + ": " + (rjson(f, {}) or {}).get("status", "?")
                                                    for f in sorted(OUT.glob("20*-*/instagram.json"))][-15:]},
                         ensure_ascii=False, indent=1))
