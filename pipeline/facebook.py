"""facebook.py — publikasi otomatis video yang sudah disetujui Bos ke Halaman Facebook (keputusan Bos 2026-11-26).

Jalur: Facebook Login → token Halaman (Page access token, tidak kedaluwarsa bila diturunkan dari token pengguna jangka
panjang). Short vertikal ≤ 90 dtk → Reels Halaman (video_reels: start → unggah dari URL → finish/PUBLISHED); video lain
(mis. video panjang 16:9) → video Halaman biasa (/videos dengan file_url). Meta mengambil video dari tautan sekali pakai
https://<panel>/kantor-media/<token>.mp4 (sama dengan Instagram) → hanya mode server (panel beralamat publik).

Alur (tanpa mengubah jalur persetujuan): ✅ Bos → <slug>/keputusan.json. Penjadwal (slot tiap 5 menit) menjalankan
`facebook.py --jalankan`: video disetujui dari channel yang Facebook-nya aktif → antrean <slug>/facebook.json
(jadwal = jam tayang channel, atau segera) → saat jatuh tempo diposting. Gagal → dicoba sekali lagi, lalu dilaporkan.

Data:  ~/.kantor-facebook/{app_id, app_secret}                    kredensial aplikasi Meta (Konektor → Kunci API)
       ~/.kantor-facebook/akun/<page_id>/{token.json, info.json}  token Halaman + profil Halaman
       ~/kantor-output/<slug>/facebook.json                         status posting per video

  facebook.py --jalankan | --kirim <slug> | --lewati <slug> | --sinkron | --status
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import subprocess
import sys
import time
import urllib.parse
from pathlib import Path

import konfigurasi as konf  # noqa: E402
import instagram as ig_  # tautan media publik, caption, HTTP — dipakai bersama (sudah teruji)

DIR = konf.rahasia("facebook")
AKUN = DIR / "akun"
OUT = konf.OUTPUT
LOCK = OUT / ".facebook.lock"
CALLBACK = f"{konf.URL_PANEL}/kantor-api/facebook/callback"
GRAPH = os.environ.get("KANTOR_FB_GRAPH", "https://graph.facebook.com").rstrip("/")
GRAPH_VIDEO = os.environ.get("KANTOR_FB_GRAPH_VIDEO", "https://graph-video.facebook.com").rstrip("/")
RUPLOAD = os.environ.get("KANTOR_FB_RUPLOAD", "https://rupload.facebook.com").rstrip("/")
OAUTH = os.environ.get("KANTOR_FB_OAUTH", "https://www.facebook.com")
VERSI = str(konf.nilai("facebook.versi_api", "v25.0"))
IZIN = ("pages_show_list", "pages_read_engagement", "pages_manage_posts")
TUNGGU_PROSES = 15 * 60   # maks menunggu Meta memproses video (dtk)
MAKS_PERCOBAAN = 2
JENDELA_HARI = 3
REELS_MAKS_DTK = 90
ID_RE = ig_.ID_RE

rjson, wjson, _iso, _waktu, _http, _pesan = ig_.rjson, ig_.wjson, ig_._iso, ig_._waktu, ig_._http, ig_._pesan


class GalatFB(RuntimeError):
    pass


def log(teks: str) -> None:
    print(f"[{konf.sekarang():%H:%M:%S}] {teks}", flush=True)


def _wjson_rahasia(p: Path, data) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    for d in (DIR, AKUN, p.parent):
        if d.is_dir():
            os.chmod(d, 0o700)
    tmp = p.with_name(p.name + ".baru")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(json.dumps(data, ensure_ascii=False, indent=1))
    os.replace(tmp, p)


def didukung() -> tuple[bool, str]:
    ok, alasan = ig_.didukung()
    return ok, alasan.replace("Instagram", "Facebook")


def _graph(method: str, jalur: str, token: str, params: dict | None = None, data: dict | None = None, host: str = GRAPH) -> dict:
    url = f"{host}/{VERSI}/{jalur.lstrip('/')}"
    if method == "GET":
        kode, res = _http("GET", url, params={**(params or {}), "access_token": token})
    else:
        kode, res = _http(method, url, params=params, data={**(data or {}), "access_token": token}, timeout=120)
    if kode != 200 or "error" in res:
        raise GalatFB(f"{jalur.split('?')[0]}: HTTP {kode} {_pesan(res)}")
    return res


# ------------------------------------------------------------------ aplikasi Meta & Halaman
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
        raise ValueError("Simpan dulu 'Aplikasi Meta (Facebook)' di Konektor → Kunci API")
    ok, alasan = didukung()
    if not ok:
        raise ValueError(alasan)
    return f"{OAUTH}/{VERSI}/dialog/oauth?" + urllib.parse.urlencode({
        "client_id": a["app_id"], "redirect_uri": CALLBACK, "response_type": "code", "scope": ",".join(IZIN),
        "state": state, "auth_type": "rerequest"})


def tukar_kode(code: str) -> list[dict]:
    """Kode OAuth → token pengguna → token jangka panjang → token tiap Halaman yang dikelola. Kembalikan daftar Halaman."""
    a = app()
    if not a:
        raise GalatFB("aplikasi Meta belum disimpan")
    kode, res = _http("GET", f"{GRAPH}/{VERSI}/oauth/access_token", params={
        "client_id": a["app_id"], "client_secret": a["app_secret"], "redirect_uri": CALLBACK, "code": code.split("#")[0].strip()})
    if kode != 200 or not res.get("access_token"):
        raise GalatFB(f"Facebook menolak penukaran kode: {_pesan(res)}")
    kode, panjang = _http("GET", f"{GRAPH}/{VERSI}/oauth/access_token", params={
        "grant_type": "fb_exchange_token", "client_id": a["app_id"], "client_secret": a["app_secret"],
        "fb_exchange_token": res["access_token"]})
    if kode != 200 or not panjang.get("access_token"):
        raise GalatFB(f"gagal mendapat token jangka panjang: {_pesan(panjang)}")
    utok = panjang["access_token"]
    izin = {x["permission"] for x in (_graph("GET", "me/permissions", utok).get("data") or []) if x.get("status") == "granted"}
    kurang = [i for i in IZIN if i not in izin]
    if kurang:
        raise GalatFB(f"izin belum lengkap ({', '.join(kurang)}) — ulangi dan izinkan semua, termasuk memilih Halaman channel")
    halaman = _graph("GET", "me/accounts", utok, {"fields": "id,name,access_token,tasks,picture{url},followers_count,link", "limit": 100})
    now = konf.sekarang()
    hasil = []
    for pg in halaman.get("data") or []:
        pid = str(pg.get("id") or "")
        if not ID_RE.match(pid) or not pg.get("access_token"):
            continue
        tugas = set(pg.get("tasks") or [])
        if tugas and not tugas & {"CREATE_CONTENT", "MANAGE"}:
            continue  # tidak boleh memposting di Halaman ini
        lama = rjson(AKUN / pid / "info.json", {}) or {}
        _wjson_rahasia(AKUN / pid / "token.json", {"access_token": pg["access_token"], "izin": sorted(izin),
                                                   "dibuat": _iso(now), "diperiksa": _iso(now)})
        info = {"id": pid, "nama": pg.get("name"), "foto": ((pg.get("picture") or {}).get("data") or {}).get("url"),
                "pengikut": pg.get("followers_count"), "tautan": pg.get("link"),
                "ditambahkan": lama.get("ditambahkan") or _iso(now), "diperbarui": _iso(now)}
        wjson(AKUN / pid / "info.json", info)
        hasil.append(info)
    if not hasil:
        raise GalatFB("tidak ada Halaman yang bisa diposting — saat login, pilih Halaman channel & beri izin membuat konten")
    return hasil


def daftar_akun() -> list[dict]:
    out = []
    for d in sorted(AKUN.glob("*")) if AKUN.is_dir() else []:
        if not (ID_RE.match(d.name) and (d / "token.json").is_file()):
            continue
        info = rjson(d / "info.json", {}) or {"id": d.name}
        tok = rjson(d / "token.json", {}) or {}
        out.append({**info, "id": d.name, "diperiksa": tok.get("diperiksa"), "perlu_ulang": bool(tok.get("galat")), "galat": tok.get("galat")})
    return out


def _token(pid: str) -> str:
    tok = rjson(AKUN / pid / "token.json", {}) or {}
    if not tok.get("access_token"):
        raise GalatFB("Halaman Facebook belum terhubung — hubungkan di Konektor")
    return tok["access_token"]


def periksa(pid: str) -> bool:
    """Token Halaman masih berlaku? (dipanggil sinkron harian; token rusak → tandai perlu dihubungkan ulang)."""
    f = AKUN / pid / "token.json"
    tok = rjson(f, {}) or {}
    if not tok.get("access_token"):
        return False
    try:
        _graph("GET", pid, tok["access_token"], {"fields": "id,name"})
        tok.update(galat=None, diperiksa=_iso(konf.sekarang()))
        ok = True
    except Exception as e:
        tok["galat"] = f"token tidak berlaku: {str(e)[:200]}"
        ok = False
    _wjson_rahasia(f, tok)
    return ok


def putuskan(pid: str) -> str:
    if not ID_RE.match(pid) or not (AKUN / pid).is_dir():
        raise ValueError("Halaman Facebook tidak dikenal")
    nama = (rjson(AKUN / pid / "info.json", {}) or {}).get("nama") or pid
    for f in (AKUN / pid).glob("*"):
        f.unlink(missing_ok=True)
    (AKUN / pid).rmdir()
    return nama


def _nama(pid: str) -> str:
    return (rjson(AKUN / pid / "info.json", {}) or {}).get("nama") or pid


# ------------------------------------------------------------------ antrean & posting
def _kanal():
    import kanal
    return kanal


def antre_baru() -> list[str]:
    """Video yang sudah ✅ dari channel ber-Facebook aktif → antrean (sekali per video)."""
    k = _kanal()
    profil = {p["id"]: p for p in k.daftar()}
    batas = konf.sekarang() - dt.timedelta(days=JENDELA_HARI)
    baru = []
    for kf in sorted(OUT.glob("20*-*/keputusan.json")):
        d = kf.parent
        if (d / "facebook.json").is_file() or not (d / "publikasi.json").is_file():
            continue
        kep = rjson(kf, {}) or {}
        waktu = _waktu(kep.get("waktu"))
        if kep.get("keputusan") != "setuju" or not waktu or waktu < batas:
            continue
        pub = rjson(d / "publikasi.json", {}) or {}
        prof = profil.get(ig_._kanal_video(d, pub) or "")
        fb = (prof or {}).get("facebook") or {}
        if not (fb.get("aktif") and fb.get("akun")):
            continue
        mulai = _waktu(fb.get("aktif_sejak"))
        if mulai and waktu < mulai.replace(second=0, microsecond=0):
            continue
        jadwal = konf.sekarang()
        if fb.get("waktu", "jam_tayang") == "jam_tayang":
            jadwal = max(jadwal, _waktu(pub.get("publish_at")) or jadwal)
        wjson(d / "facebook.json", {"status": "antre", "akun": fb["akun"], "kanal": prof["id"], "jadwal": _iso(jadwal),
                                   "judul": str(pub.get("judul") or "")[:250], "caption": ig_.caption(pub, prof),
                                   "percobaan": 0, "dibuat": _iso(konf.sekarang())})
        baru.append(d.name)
        log(f"antre Facebook: {d.name} → {_nama(fb['akun'])} pada {jadwal:%d/%m %H.%M}")
    return baru


def _ukuran(v: Path) -> tuple[int, int, float]:
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height:format=duration",
                        "-of", "json", str(v)], capture_output=True, text=True, timeout=60)
    d = json.loads(r.stdout or "{}")
    s = (d.get("streams") or [{}])[0]
    return int(s.get("width") or 0), int(s.get("height") or 0), float((d.get("format") or {}).get("duration") or 0)


def _tunggu_siap(vid: str, token: str, reels: bool) -> None:
    batas = time.time() + TUNGGU_PROSES
    while True:
        st = (_graph("GET", vid, token, {"fields": "status"}).get("status") or {})
        vs = st.get("video_status")
        if vs == "error" or (st.get("processing_phase") or {}).get("status") == "error":
            raise GalatFB(f"Facebook menolak video: {json.dumps(st)[:250]}")
        selesai = (st.get("publishing_phase") or {}).get("status") == "complete" if reels else vs == "ready"
        if selesai or vs == "ready" and not reels:
            return
        if time.time() > batas:
            raise GalatFB("Facebook belum selesai memproses video setelah 15 menit")
        time.sleep(20)


def kirim(slug: str) -> dict:
    """Posting satu video sekarang (dipanggil penjadwal saat jatuh tempo, atau tombol Kirim ulang)."""
    d = OUT / slug
    f = d / "facebook.json"
    s = rjson(f, {}) or {}
    if not s:
        raise ValueError("video ini tidak ada di antrean Facebook")
    ok, alasan = didukung()
    if not ok:
        raise GalatFB(alasan)
    pid = s["akun"]
    token = _token(pid)
    s.update(status="memproses", mulai=_iso(konf.sekarang()), percobaan=int(s.get("percobaan") or 0) + 1, galat=None)
    wjson(f, s)
    media_tok = None
    try:
        if s.get("video_id"):  # lanjutan setelah terputus: video sudah terkirim → tunggu & selesaikan
            _tunggu_siap(s["video_id"], token, s.get("jenis") == "reels")
            return _selesai(d, s, token)
        video = ig_._video_ig(d, ulang_audio=s["percobaan"] > 1)
        w, h, dur = _ukuran(video)
        reels = h > w and 3 <= dur <= REELS_MAKS_DTK
        media_tok, url = ig_.buat_media(slug, video)
        if reels:
            mulai = _graph("POST", f"{pid}/video_reels", token, data={"upload_phase": "start"})
            vid = str(mulai.get("video_id") or "")
            if not vid:
                raise GalatFB("Facebook tidak memberi ID video Reels")
            kode, up = _http("POST", f"{RUPLOAD}/video-upload/{VERSI}/{vid}",
                             headers={"Authorization": f"OAuth {token}", "file_url": url}, data={}, timeout=300)
            if kode != 200 or not up.get("success"):
                raise GalatFB(f"unggah Reels gagal: HTTP {kode} {_pesan(up)}")
            _graph("POST", f"{pid}/video_reels", token, data={
                "upload_phase": "finish", "video_id": vid, "video_state": "PUBLISHED", "description": s.get("caption") or ""})
        else:
            res = _graph("POST", f"{pid}/videos", token, data={
                "file_url": url, "title": s.get("judul") or "", "description": s.get("caption") or "", "published": "true"},
                host=GRAPH_VIDEO)
            vid = str(res.get("id") or "")
            if not vid:
                raise GalatFB("Facebook tidak memberi ID video")
        s.update(video_id=vid, jenis="reels" if reels else "video")
        wjson(f, s)
        _tunggu_siap(vid, token, reels)
        return _selesai(d, s, token)
    except Exception as e:
        lagi = s["percobaan"] < MAKS_PERCOBAAN
        s.update(status="antre" if lagi else "gagal", galat=str(e)[:400],
                 jadwal=_iso(konf.sekarang() + dt.timedelta(minutes=10)) if lagi else s.get("jadwal"))
        wjson(f, s)
        log(f"GAGAL Facebook {slug} (percobaan {s['percobaan']}): {e}")
        if not lagi:
            pesan = f"Facebook {slug} gagal diposting: {str(e)[:250]}"
            ig_._discord("error", pesan)
            ig_._discord("say", "yoga", f"Bos, video **{slug}** gagal diposting ke Facebook ({_nama(pid)}): {str(e)[:200]}. "
                                        "Videonya aman — bisa dikirim ulang dari panel (Persetujuan/Produksi).")
            ig_._jurnal(pesan)
        return s
    finally:
        if media_tok:
            ig_.cabut_media(media_tok)


def _selesai(d: Path, s: dict, token: str) -> dict:
    try:
        m = _graph("GET", s["video_id"], token, {"fields": "permalink_url,created_time"})
        p = m.get("permalink_url") or ""
        s.update(permalink=("https://www.facebook.com" + p) if p.startswith("/") else (p or None), terbit=m.get("created_time"))
    except Exception:
        pass
    s.update(status="terposting", selesai=_iso(konf.sekarang()), galat=None)
    wjson(d / "facebook.json", s)
    pub = rjson(d / "publikasi.json", {}) or {}
    tautan = s.get("permalink") or "(tautan menyusul)"
    log(f"TERPOSTING Facebook {d.name}: {tautan}")
    ig_._jurnal(f"Memposting {d.name} ke Facebook {_nama(s['akun'])}: {tautan}")
    ig_._discord("result", "yoga", f"📘 Facebook: {pub.get('judul') or d.name}", "ok",
                 f"Tayang di Halaman Facebook **{_nama(s['akun'])}** ({'Reels' if s.get('jenis') == 'reels' else 'video'})\n{tautan}")
    return s


def jatuh_tempo() -> list[str]:
    now = konf.sekarang()
    out = []
    for f in sorted(OUT.glob("20*-*/facebook.json")):
        s = rjson(f, {}) or {}
        mulai = _waktu(s.get("mulai"))
        macet = s.get("status") == "memproses" and mulai and now - mulai > dt.timedelta(minutes=30)
        if (s.get("status") == "antre" and (_waktu(s.get("jadwal")) or now) <= now) or macet:
            out.append(f.parent.name)
    return out


def jalankan() -> int:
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
            log(f"posting Facebook: {slug}")
            kirim(slug)
        ig_.cabut_media(None)
    finally:
        LOCK.unlink(missing_ok=True)
    return 0


def ada_pekerjaan() -> bool:
    if not app() or not AKUN.is_dir():
        return False
    try:
        return any((p.get("facebook") or {}).get("aktif") for p in _kanal().daftar())
    except Exception:
        return False


def kirim_ulang(slug: str) -> dict:
    d = OUT / slug
    kep = rjson(d / "keputusan.json", {}) or {}
    if kep.get("keputusan") != "setuju":
        raise ValueError("video ini belum disetujui Bos — tidak boleh diposting")
    s = rjson(d / "facebook.json", {}) or {}
    if s.get("status") == "terposting":
        raise ValueError("video ini sudah tayang di Facebook")
    if not s:
        pub = rjson(d / "publikasi.json", {}) or {}
        prof = next((p for p in _kanal().daftar() if p["id"] == ig_._kanal_video(d, pub)), None)
        fb = (prof or {}).get("facebook") or {}
        if not fb.get("akun"):
            raise ValueError("channel video ini belum punya Halaman Facebook (Profil Channel → Facebook)")
        s = {"akun": fb["akun"], "kanal": prof["id"], "judul": str(pub.get("judul") or "")[:250],
             "caption": ig_.caption(pub, prof), "dibuat": _iso(konf.sekarang())}
    s.update(status="antre", jadwal=_iso(konf.sekarang()), percobaan=0, galat=None, video_id=None)
    wjson(d / "facebook.json", s)
    return s


def lewati(slug: str) -> dict:
    f = OUT / slug / "facebook.json"
    s = rjson(f, {}) or {}
    if not s:
        raise ValueError("video ini tidak ada di antrean Facebook")
    if s.get("status") in ("terposting", "memproses"):
        raise ValueError(f"tidak bisa dilewati (status {s['status']})")
    s.update(status="dilewati", galat=None)
    wjson(f, s)
    return s


def sinkron() -> None:
    """Dipanggil sync_youtube.py: periksa token Halaman + statistik ringan posting 14 hari terakhir."""
    for a in daftar_akun():
        if not periksa(a["id"]):
            log(f"token Halaman Facebook {a.get('nama')} tidak berlaku — perlu dihubungkan ulang")
    batas = konf.sekarang() - dt.timedelta(days=14)
    for f in sorted(OUT.glob("20*-*/facebook.json")):
        s = rjson(f, {}) or {}
        if s.get("status") != "terposting" or not s.get("video_id") or (_waktu(s.get("selesai")) or batas) < batas:
            continue
        try:
            m = _graph("GET", s["video_id"], _token(s["akun"]), {"fields": "likes.summary(true).limit(0),comments.summary(true).limit(0),permalink_url"})
            s["statistik"] = {"suka": ((m.get("likes") or {}).get("summary") or {}).get("total_count"),
                              "komentar": ((m.get("comments") or {}).get("summary") or {}).get("total_count"),
                              "diperbarui": _iso(konf.sekarang())}
            wjson(f, s)
        except Exception as e:
            log(f"statistik Facebook {f.parent.name}: {e}")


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
                                                    for f in sorted(OUT.glob("20*-*/facebook.json"))][-15:]},
                         ensure_ascii=False, indent=1))
