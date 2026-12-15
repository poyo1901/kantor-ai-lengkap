"""kantor_api.py — API data untuk panel web Kantor AI (sidebar: Persetujuan, Jadwal, Produksi, Kinerja/channel, Konektor,
Peran, Pedoman, Jurnal, Operasional). Hanya membaca file kerja tim + menjalankan aksi yang SAMA dengan tombol Discord
dan perintah `kantor` Raka — tidak ada alur kerja baru.

Keamanan: hanya mendengarkan 127.0.0.1; diakses lewat proxy Vite (/kantor-api) di belakang gerbang login Caddy.
Aksi POST wajib header `X-Kantor: 1` (permintaan lintas situs tidak bisa memasang header ini tanpa preflight).
Hanya modul standar Python. Jalankan: python3 kantor_api.py  (port 3500)
"""
from __future__ import annotations

import datetime as dt
import json
import mimetypes
import os
import re
import subprocess
import urllib.request
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(next((p for p in (Path(__file__).resolve().parent.parent / n for n in ("kantor-pipeline", "pipeline")) if p.is_dir()), Path(__file__).resolve().parent)))
import konfigurasi as konf  # noqa: E402  (jalur, pemilik, zona waktu — kantor.toml)
import sistem  # noqa: E402  (proses, layanan, timer lintas-OS)
from urllib.parse import parse_qs, unquote, urlparse

HOME = konf.DATA
TEAM = konf.TIM
OUT = konf.OUTPUT
PIPE = konf.KODE
PY = konf.PYTHON
KANTOR = sistem.kantor_cli()  # daftar argumen
PORT = konf.PORT_API  # env KANTOR_API_PORT → kantor.toml [jaringan] port_api → 3500
SLUG_RE = re.compile(r"^[a-z0-9-]{1,80}$")

sys.path.insert(0, str(konf.KODE_CHAT))
import kantor_chat as kc  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import akun  # noqa: E402  (channel YouTube & kunci API dari panel)
import agen_panel  # noqa: E402  (hasil · log · chat per agen di halaman Alur Kerja)

kalender_mod = akun._kanal()  # pipeline/kanal.py (HARI, profil)
import importlib  # noqa: E402
jadwal_mod = importlib.import_module("jadwal")  # pipeline/jadwal.py (perubahan jadwal oleh Bos)
kendali_mod = importlib.import_module("kendali")  # pipeline/kendali.py (status langsung & aksi produksi)

LAYANAN = (["office-ui", "office-server", "kantor-gateway", "kantor-chat", "discord-bot", "caddy"] if sistem.SYSTEMD
           else ["panel", "office-server", "kantor-chat", "discord-bot"])  # PC: dijaga supervisor.py
TIMER = ["kantor-harian.timer", "kantor-slot.timer", "kantor-rencana.timer", "kantor-sync-youtube.timer"]
def rjson(p: Path, default=None):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return default


def rtext(p: Path, limit: int = 200_000) -> str:
    try:
        return p.read_text(encoding="utf-8", errors="replace")[:limit]
    except Exception:
        return ""


def md_table(text: str, header_prefix: str = "|") -> list[dict]:
    """Tabel markdown pertama → daftar dict (baris kosong/pemisah dilewati)."""
    rows, head = [], None
    for line in text.splitlines():
        if not line.startswith(header_prefix):
            if head and rows:
                break
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if all(set(c) <= set("-: ") for c in cells):
            continue
        if head is None:
            head = cells
        else:
            rows.append(dict(zip(head, cells)))
    return rows


# ------------------------------------------------------------------ produksi
TAHAP = ["riset", "naskah", "suara", "render", "qc", "paket", "keputusan", "youtube"]


def _kerja_v2(d: Path, meta: dict) -> Path | None:
    """Folder paket unggahan v2 (run.json berisi "teater": <folder kerja>) → folder kerjanya."""
    k = meta.get("teater")
    return OUT / k if isinstance(k, str) and SLUG_RE.match(k) and (OUT / k / "run.json").is_file() else None


def _paket_v2(d: Path) -> Path | None:
    """Folder kerja v2 → folder paket unggahannya (bila sudah dikemas)."""
    for akhiran in ("-panjang", "-b1", "-b2"):
        pk = OUT / f"{d.name}{akhiran}"
        if (pk / "run.json").is_file() and (rjson(pk / "run.json", {}) or {}).get("teater") == d.name:
            return pk
    return None


def _info_v2(d: Path, kerja: Path, meta: dict) -> dict:
    """Produksi v2 (keputusan Bos 2026-11-26: data semua halaman harus sinkron): SATU entri per video.
    d = folder paket (publikasi, keputusan, YouTube, IG/FB) atau None-paket = folder kerja yang masih diproduksi."""
    mk = rjson(kerja / "run.json", {}) or {}
    pub = rjson(d / "publikasi.json", {}) or {}
    kep = rjson(d / "keputusan.json")
    yt = rjson(d / "youtube.json")
    alur = {x.get("tahap") for x in (rjson(kerja / "alur.json", {}) or {}).get("tahap", [])}
    bag = "panjang" if str(mk.get("fmt", "")).endswith("panjang") else "short"
    film = kerja / f"{bag}.mp4"
    selesai = {
        "riset": True,
        "naskah": (kerja / "naskah-lolos.json").is_file() or "suara" in alur,
        "suara": (kerja / bag / "dialog.json").is_file(),
        "render": film.is_file() or (d / "video.mp4").is_file() or bool((yt or {}).get("lokal_dihapus")),
        "qc": bool(pub) or (kerja / "catatan-qc.json").is_file() and "paket" in alur,
        "paket": bool(pub),
        "keputusan": bool(kep),
        "youtube": bool(yt),
    }
    tahap = next((t for t in TAHAP if not selesai[t]), "selesai")
    video = (f"/kantor-api/media/{d.name}/video.mp4" if (d / "video.mp4").is_file()
             else f"/kantor-api/media/{kerja.name}/{bag}.mp4" if film.is_file() else None)
    thumb = (f"/kantor-api/thumb/{d.name}" if (d / "thumbnail.jpg").is_file()
             else f"https://i.ytimg.com/vi/{yt['id']}/hqdefault.jpg" if yt and yt.get("id") else None)
    return {
        "slug": d.name, "kerja": kerja.name, "label": mk.get("label") or meta.get("label"), "format": mk.get("fmt") or meta.get("fmt", "fakta"),
        "topik": mk.get("topik") or meta.get("topik"), "kanal": mk.get("kanal") or meta.get("kanal"), "induk": mk.get("induk"),
        "judul": pub.get("judul") or mk.get("judul_kerja") or mk.get("topik") or d.name,
        "tahap": tahap, "selesai": selesai, "qa": "LOLOS" if selesai["qc"] else None,
        "keputusan": (kep or {}).get("keputusan"), "alasan_tolak": (kep or {}).get("alasan"),
        "durasi": (rjson(kerja / bag / "dialog.json", {}) or {}).get("durasi"), "mesin_suara": "gemini",
        "jadwal": pub.get("publish_at"), "deskripsi": pub.get("deskripsi"), "tags": pub.get("tags", []),
        "youtube": yt, "instagram": _ig_ringkas(rjson(d / "instagram.json")), "facebook": _fb_ringkas(rjson(d / "facebook.json")),
        "diubah": int(max(d.stat().st_mtime, kerja.stat().st_mtime) * 1000),
        "video": video, "youtube_embed": f"https://www.youtube.com/embed/{yt['id']}" if yt and yt.get("id") and not video else None,
        "thumb": thumb,
    }


def produksi_info(d: Path) -> dict:
    slug = d.name
    meta = rjson(d / "run.json", {}) or {}
    kerja = _kerja_v2(d, meta)
    if kerja:
        return _info_v2(d, kerja, meta)
    if "-v2" in str(meta.get("fmt", "")):  # v2 yang belum dikemas (masih diproduksi)
        return _info_v2(d, d, meta)
    sb = rjson(TEAM / "sekar/catatan/naskah" / f"{slug}.storyboard.json", {}) or {}
    pub = rjson(d / "publikasi.json", {}) or {}
    kep = rjson(d / "keputusan.json")
    yt = rjson(d / "youtube.json")
    audio = rjson(d / "audio-report.json", {}) or {}
    qa = sorted((f for f in (TEAM / "laras/catatan/qa").glob(f"{slug}*.md") if re.fullmatch(rf"{re.escape(slug)}(-r\d+)?\.md", f.name)),
                key=lambda f: f.stat().st_mtime)  # bukan laporan versi bahasa lain (<slug>-en.md)
    qa_txt = rtext(qa[-1], 4000) if qa else ""
    qa_status = "LOLOS" if re.search(r"Status:\s*\**\s*LOLOS", qa_txt) else ("REVISI" if "REVISI" in qa_txt else None)
    selesai = {
        "riset": (TEAM / "dimas/catatan/riset" / f"{meta.get('induk') or slug}.md").is_file()  # turunan: riset induk
                 or str(meta.get("fmt", "")).startswith("studio"),  # mesin studio (legenda) tidak punya tahap riset Dimas
        "naskah": bool(sb.get("scenes")),
        "suara": (d / "narasi.wav").is_file(),
        "render": (d / "video.mp4").is_file() or bool((yt or {}).get("lokal_dihapus")),
        "qc": qa_status == "LOLOS",
        "paket": bool(pub),
        "keputusan": bool(kep),
        "youtube": bool(yt),
    }
    tahap = next((t for t in TAHAP if not selesai[t]), "selesai")
    thumb = next(iter(sorted((TEAM / "nadia/catatan/render" / slug).glob("adegan-1.jpg"))), None) or \
        next(iter(sorted((TEAM / "nadia/catatan/render" / slug).glob("frame-1*.jpg"))), None)
    return {
        "slug": slug, "label": meta.get("label"), "format": meta.get("fmt", "fakta"), "topik": meta.get("topik"),
        "kanal": meta.get("kanal"), "induk": meta.get("induk"),
        "judul": pub.get("judul") or sb.get("judul") or meta.get("topik") or slug,
        "tahap": tahap, "selesai": selesai, "qa": qa_status,
        "keputusan": (kep or {}).get("keputusan"), "alasan_tolak": (kep or {}).get("alasan"),
        "durasi": audio.get("durasi_dtk"), "mesin_suara": audio.get("mesin"),
        "jadwal": pub.get("publish_at"), "deskripsi": pub.get("deskripsi"), "tags": pub.get("tags", []),
        "youtube": yt, "instagram": _ig_ringkas(rjson(d / "instagram.json")), "facebook": _fb_ringkas(rjson(d / "facebook.json")), "diubah": int(d.stat().st_mtime * 1000),
        "video": f"/kantor-api/media/{slug}/video.mp4" if (d / "video.mp4").is_file() else None,
        "youtube_embed": f"https://www.youtube.com/embed/{yt['id']}" if yt and yt.get("id") and not (d / "video.mp4").is_file() else None,
        "thumb": f"/kantor-api/thumb/{slug}" if thumb else None,
    }


def _ig_ringkas(s: dict | None) -> dict | None:
    """Status posting Instagram untuk panel (tanpa token/kunci; caption dipotong)."""
    if not s:
        return None
    return {k: s.get(k) for k in ("status", "jadwal", "akun", "permalink", "galat", "percobaan", "selesai", "statistik")} |         {"username": (rjson(akun._ig().AKUN / str(s.get("akun")) / "info.json", {}) or {}).get("username"),
         "caption": (s.get("caption") or "")[:2200]}


def _fb_ringkas(s: dict | None) -> dict | None:
    """Status posting Facebook untuk panel (tanpa token)."""
    if not s:
        return None
    return {k: s.get(k) for k in ("status", "jadwal", "akun", "permalink", "galat", "percobaan", "selesai", "statistik", "jenis")} |         {"username": (rjson(akun._fb().AKUN / str(s.get("akun")) / "info.json", {}) or {}).get("nama"), "caption": (s.get("caption") or "")[:2200]}


def daftar_produksi() -> list[dict]:
    dirs = [d for d in OUT.glob("20*-*") if (d / "run.json").is_file()]
    dirs = [d for d in dirs if not _paket_v2(d)]  # folder kerja v2 yang sudah dikemas → diwakili folder paketnya
    out = [produksi_info(d) for d in dirs]
    return sorted(out, key=lambda p: p["diubah"], reverse=True)


def detail_produksi(slug: str) -> dict:
    d = OUT / slug
    info = produksi_info(d)
    if info.get("kerja"):  # v2: naskah, uji baca & riset ada atas nama folder kerja
        k = info["kerja"]
        n2 = rjson(TEAM / "sekar/catatan/naskah" / f"{k}.v2.json", {}) or {}
        bag = "panjang" if str(info.get("format", "")).endswith("panjang") else "short"
        baris = (n2.get(bag) or {}).get("baris") or []
        uji = sorted((TEAM / "laras/catatan/qa").glob(f"{k}-naskah*.md"), key=lambda f: f.stat().st_mtime)
        info.update({
            "naskah": "\n".join(f"{x.get('siapa', '?')}: {x.get('teks', '')}" for x in baris),
            "riset": rtext(TEAM / "dimas/catatan/riset" / f"{k}.md", 12000),
            "qa_laporan": rtext(uji[-1], 12000) if uji else "",
            "audio": None,
        })
        return info
    naskah_md = rtext(TEAM / "sekar/catatan/naskah" / f"{slug}.md", 20000)
    m = re.search(r"## Naskah[^\n]*\n(.*?)(?=\n## |\Z)", naskah_md, re.S)
    qa = sorted((f for f in (TEAM / "laras/catatan/qa").glob(f"{slug}*.md") if re.fullmatch(rf"{re.escape(slug)}(-r\d+)?\.md", f.name)),
                key=lambda f: f.stat().st_mtime)  # bukan laporan versi bahasa lain (<slug>-en.md)
    info.update({
        "naskah": (m.group(1).strip() if m else naskah_md[:3000]),
        "riset": rtext(TEAM / "dimas/catatan/riset" / f"{slug}.md", 12000),
        "qa_laporan": rtext(qa[-1], 12000) if qa else "",
        "audio": rjson(d / "audio-report.json"),
    })
    return info


# ------------------------------------------------------------------ persetujuan (sama dengan tombol ✅/❌ Discord)
def putuskan(slug: str, aksi: str, alasan: str) -> dict:
    d = OUT / slug
    if not (d / "publikasi.json").is_file():
        raise ValueError("paket publikasi belum ada")
    if (d / "keputusan.json").is_file():
        raise ValueError("video ini sudah diputuskan")
    if aksi not in ("setuju", "tolak"):
        raise ValueError("aksi tidak dikenal")
    if aksi == "tolak" and not alasan.strip():
        raise ValueError("alasan penolakan wajib diisi")
    r = subprocess.run([PY, str(PIPE / "putuskan.py"), slug, aksi, alasan[:800]], cwd=PIPE,
                       capture_output=True, text=True, timeout=60)
    if r.returncode != 0:
        raise RuntimeError((r.stderr or r.stdout).strip().splitlines()[-1][:300] if (r.stderr or r.stdout).strip() else "gagal")
    return {"ok": True, "pesan": r.stdout.strip()[-300:]}


# ------------------------------------------------------------------ jadwal
def _jam_timer(unit: str = "kantor-harian.timer") -> str:
    """Jam mulai produksi harian dari timer systemd (OnCalendar=*-*-* 05:00:00)."""
    return sistem.jam_timer(unit, "05:00")


def _log_harian(tgl: str) -> dict:
    """Jam mulai & lama produksi nyata dari ~/kantor-output/harian-<tgl>.log."""
    txt = rtext(OUT / f"harian-{tgl}.log", 400_000)
    if not txt:
        return {}
    mulai = re.search(r"^\[(\d{2}:\d{2}):\d{2}\].*dimulai", txt, re.M)
    sel = re.findall(r"^\[(\d{2}:\d{2}):\d{2}\] SELESAI dalam ([\d.]+) menit", txt, re.M)
    return {"mulai": mulai.group(1) if mulai else None, "selesai": sel[-1][0] if sel else None,
            "menit": float(sel[-1][1]) if sel else None}


def _tambah_menit(jam: str, menit: float) -> str:
    h, m = map(int, jam.split(":"))
    t = h * 60 + m + round(menit)
    return f"{t // 60 % 24:02d}:{t % 60:02d}"


_TIDAK_LAYAK = re.compile(r"adaptasi|menunggu rencana|\(sama,|^idem$|^[-—]$", re.I)


def _rencana_layak(r: dict | None, tgl: str) -> dict:
    """Rencana tim untuk channel teater: dipakai hanya bila topiknya layak & belum pernah dibuat (aturan yang sama dengan
    slot.rencana_hari) — selain itu topik baru dipilih otomatis saat produksi."""
    otomatis = {"judul": None, "topik": None, "judul_rencana": None, "risiko": None, "musik": None, "tayang": None, "otomatis": True}
    topik = (r or {}).get("topik") or (r or {}).get("judul") or ""
    if not topik or _TIDAK_LAYAK.search(topik) or _TIDAK_LAYAK.search((r or {}).get("judul") or ""):
        return otomatis
    try:
        if importlib.import_module("riwayat_topik").cek(topik, kecuali_tanggal=tgl):
            return otomatis
    except Exception:
        pass
    return r or otomatis


def _format_hari(p: dict | None, k: dict, d: dt.date) -> str | None:
    """Short / panjang: dari produksinya bila sudah ada, selain itu aturan Bos (Sabtu channel luar, Minggu channel Indonesia)."""
    if p:
        return "panjang" if str(p.get("format", "")).endswith("panjang") or str(p.get("slug", "")).endswith("-panjang") else "short"
    if not k.get("teater"):
        return None
    try:
        t = importlib.import_module("teater")
        return "panjang" if (t.giliran_panjang({}, d) if k["jenis"] == "turunan" else t.induk_panjang({}, d)) else "short"
    except Exception:
        return None


def kalender(bulan: str | None = None) -> dict:
    """Kalender satu bulan: rencana mingguan Raka + produksi nyata, per channel, dengan urutan & jam produksi."""
    hari_ini = dt.date.today()
    if not bulan or not re.fullmatch(r"\d{4}-\d{2}", bulan):
        bulan = hari_ini.strftime("%Y-%m")
    utama = akun._publish().kanal_utama()
    profil = {p["id"]: p for p in akun._kanal().daftar()}  # Profil Channel: status, hari, jam tayang, urutan
    perubahan = jadwal_mod.semua()
    kanal = []
    for kid, p in profil.items():
        live = (akun._cache.get(f"kanal:{kid}") or (0, {}))[1]
        kanal.append({"id": kid, "judul": p["nama"], "foto": live.get("foto"), "jam_tayang": p["jadwal"]["jam_tayang"],
                      "urutan": p["jadwal"]["urutan"], "utama": kid == utama, "status": p["status"], "hari": p["jadwal"]["hari"],
                      "jenis": p["jenis"], "induk": p["induk"], "bahasa": p["bahasa"], "jam_produksi": p["jadwal"]["jam_produksi"],
                      "teater": bool((p.get("teater") or {}).get("aktif")) or (p["jenis"] == "turunan")})
    nama = {k["id"]: k["judul"] for k in kanal}

    # rencana mingguan (semua file jadwal-*.md; baris tanpa channel = channel utama)
    rencana: dict[tuple[str, str], dict] = {}
    files = sorted((TEAM / "raka/catatan/rencana").glob("jadwal-*.md"))
    sumber = [(f, utama) for f in files] + [(f, kid) for kid in profil if kid != utama
                                            for f in sorted((TEAM / "raka/catatan/rencana" / kid).glob("jadwal-*.md"))]
    for f, pemilik in sumber:  # file di root = channel utama; rencana/<id>/ = channel itu
        mulai = jadwal_mod.tanggal_berkas(f)
        if not mulai:
            continue
        for b in md_table(rtext(f)):
            t = jadwal_mod.tanggal_rencana(b.get("Tanggal", ""), mulai)  # "30/10" atau "2026-10-30"
            if not t:
                continue
            tgl = t.isoformat()
            rencana[(tgl, pemilik)] = {
                "judul": b.get("Judul kerja") or b.get("Judul"), "topik": b.get("Topik") or next((v for kk, v in b.items() if kk.startswith("Topik")), None),
                "risiko": b.get("Risiko"), "musik": b.get("Musik"), "tayang": (b.get("Tayang") or "").replace(".", ":") or None,
                "sumber": f.name}

    # produksi nyata (hanya produksi harian, bukan uji coba)
    nyata: dict[tuple[str, str], dict] = {}
    for p in daftar_produksi():
        if not (p.get("label") or "").startswith(("Produksi", "Turunan")):
            continue
        tgl = p["slug"][:10]
        kid = p.get("kanal") or (p.get("youtube") or {}).get("kanal") or utama
        nyata.setdefault((tgl, kid), p)

    durasi = []  # lama produksi 10 hari terakhir → perkiraan jam selesai
    for f in sorted(OUT.glob("harian-*.log"))[-10:]:
        menit = _log_harian(f.stem.replace("harian-", "")).get("menit")
        if menit:
            durasi.append(menit)
    rata = round(sum(durasi) / len(durasi), 1) if durasi else 25.0
    jam_mulai = _jam_timer()

    th, bl = map(int, bulan.split("-"))
    awal = dt.date(th, bl, 1)
    akhir = (awal + dt.timedelta(days=32)).replace(day=1)
    hari = {}
    d = awal
    while d < akhir:
        tgl = d.isoformat()
        isi = []
        log = _log_harian(tgl) if d <= hari_ini else {}
        selesai_kanal: dict[str, str] = {}
        for k in kanal:
            r, p = rencana.get((tgl, k["id"])), nyata.get((tgl, k["id"]))
            turunan = k["jenis"] == "turunan" and k["induk"]
            # perubahan Bos (kalender panel) menang atas rencana tim; versi bahasa lain mengikuti induknya
            ubah = perubahan.get(k["induk"] if turunan else k["id"], {}).get(tgl)
            if ubah and ubah.get("aksi") == "ganti":
                r = dict(r or {}, judul=ubah.get("judul") or ubah.get("topik"), topik=ubah.get("topik") or ubah.get("judul"),
                         risiko=None, musik=(r or {}).get("musik"))
            if turunan and not r and rencana.get((tgl, k["induk"])) and not k.get("teater"):  # turunan lama ikut topik induk
                ri = rencana[(tgl, k["induk"])]
                r = dict(ri, judul=f"[{k['bahasa'].upper()}] {ri.get('judul') or ''}".strip(), tayang=None)
            dijadwalkan = k["status"] == "aktif" and kalender_mod.HARI[d.weekday()] in k["hari"]
            if not p and not (r and (dijadwalkan or (d < hari_ini and not turunan and k["status"] == "aktif"))) and not (dijadwalkan and d >= hari_ini):
                continue
            if not p and d >= hari_ini and k.get("teater") and not (ubah and ubah.get("aksi") == "ganti"):
                r = _rencana_layak(r, tgl)  # sama dengan produksi: topik lama/kosong/"adaptasi" → dipilih otomatis
            yt = (p or {}).get("youtube") or {}
            if yt.get("status") == "public":
                status = "tayang"
            elif yt.get("publish_at"):
                status = "terjadwal"
            elif p and p.get("keputusan") == "tolak":
                status = "revisi"
            elif p and p["selesai"].get("paket") and not p.get("keputusan"):
                status = "menunggu"
            elif p and d < hari_ini:
                status = "tertunda"  # produksi hari itu tidak sampai paket publikasi
            elif p:
                status = "produksi"
            elif ubah and ubah.get("aksi") == "lewati":
                status = "dilewati"
            elif d < hari_ini:
                status = "terlewat"
            else:
                status = "rencana"
            nyata_jam = bool(log and k["utama"] and log.get("mulai"))
            jam = jam_mulai if k["utama"] and not k.get("teater") else (k.get("jam_produksi") or jam_mulai)   # tiap channel di jam produksinya sendiri
            mulai = log["mulai"] if nyata_jam else jam
            menit = log.get("menit") if nyata_jam and log.get("menit") else rata
            isi.append({
                "kanal": k["id"], "kanal_judul": nama[k["id"]], "urutan": len(isi) + 1,
                "judul": (p or {}).get("judul") or (r or {}).get("judul"), "judul_rencana": (r or {}).get("judul"),
                "topik": (p or {}).get("topik") or (r or {}).get("topik"), "risiko": (r or {}).get("risiko"),
                "musik": (r or {}).get("musik"), "status": status,
                "mulai": mulai, "selesai": (log.get("selesai") if nyata_jam and log.get("selesai") else _tambah_menit(mulai, menit)),
                "perkiraan": not nyata_jam, "tayang": k["jam_tayang"] if d >= hari_ini else ((r or {}).get("tayang") or k["jam_tayang"]),
                "format": _format_hari(p, k, d),
                "slug": (p or {}).get("slug"), "youtube": yt.get("url"), "views": yt.get("views"),
                "thumb": (p or {}).get("thumb"),
                "diubah": ubah, "bisa_ubah": (not p) and d >= hari_ini and not turunan,
            })
            selesai_kanal[k["id"]] = isi[-1]["selesai"]
        if isi:
            hari[tgl] = isi
        d += dt.timedelta(days=1)

    catatan = ""
    if files:
        txt = rtext(files[-1])
        catatan = txt.split("## Topik cadangan", 1)[1].split("\n## ", 1)[0].strip()[:3000] if "## Topik cadangan" in txt else ""
    return {"bulan": bulan, "hari_ini": hari_ini.isoformat(), "mulai_produksi": jam_mulai, "rata_menit": rata,
            "kanal": kanal, "hari": hari, "catatan": catatan,
            "rencana_sampai": max((t for t, _ in rencana), default=None)}


def ubah_jadwal(aksi: str, body: dict) -> dict:
    """Kalender panel: ganti topik / lewati / tukar / batal / susun rencana sekarang (perubahan Bos menang atas rencana tim)."""
    kid = str(body.get("kanal", ""))
    prof = {p["id"]: p for p in akun._kanal().daftar()}.get(kid)
    if not prof:
        raise ValueError("channel tidak dikenal")
    oleh, nama = "Bos (panel web)", prof["nama"]
    if aksi == "rencana":
        r = subprocess.run([*KANTOR, "rencana", akun._kanal().kode(prof)], capture_output=True, text=True, timeout=30)
        return {"ok": r.returncode == 0, "pesan": (r.stdout or r.stderr).strip()[-300:]}
    tgl = str(body.get("tanggal", ""))
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", tgl):
        raise ValueError("tanggal tidak valid")
    if aksi == "batal":
        return {"ok": jadwal_mod.batal(kid, tgl, oleh, nama), "pesan": "Kembali ke rencana tim"}
    if aksi == "tukar":
        ke = str(body.get("ke", ""))
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", ke) or ke == tgl:
            raise ValueError("tanggal tujuan tidak valid")
        def isi(t: str) -> dict:
            e = next((x for x in kalender(t[:7])["hari"].get(t, []) if x["kanal"] == kid), None) or {}
            return {"judul": e.get("judul") or "", "topik": e.get("topik") or ""}
        jadwal_mod.tukar(kid, tgl, ke, isi(tgl), isi(ke), oleh, nama)
        return {"ok": True, "pesan": f"{tgl} ⇄ {ke} ditukar"}
    if aksi in ("ganti", "lewati"):
        jadwal_mod.ubah(kid, tgl, aksi, oleh, str(body.get("judul", "")), str(body.get("topik", "")), str(body.get("catatan", "")), nama)
        return {"ok": True, "pesan": "Hari ini dilewati" if aksi == "lewati" else "Topik diganti"}
    raise ValueError("aksi tidak dikenal")


def _ekor(f: Path, n: int = 14) -> str:
    return "\n".join(rtext(f, 400_000).splitlines()[-n:]) if f.is_file() else ""


def kendali_hari_ini() -> list[dict]:
    """Status produksi hari ini per channel + aksi yang tersedia (panel Produksi → Hari ini)."""
    hari = dt.date.today()
    tgl = hari.isoformat()
    utama = akun._publish().kanal_utama()
    profil = akun._kanal().daftar()
    prod = [x for x in daftar_produksi() if x["slug"].startswith(tgl) and (x.get("label") or "").startswith(("Produksi", "Turunan"))]
    def milik(x):
        return x.get("kanal") or (x.get("youtube") or {}).get("kanal") or utama
    slug_utama = next((x["slug"] for x in prod if milik(x) == utama), None)
    hasil = []
    for pf in profil:
        mine = next((x for x in prod if milik(x) == pf["id"]), None)
        dijadwalkan = pf["status"] == "aktif" and kalender_mod.HARI[hari.weekday()] in pf["jadwal"]["hari"]
        ubah = jadwal_mod.ambil(pf["induk"] if pf["jenis"] == "turunan" else pf["id"], tgl) or {}
        if not mine and not dijadwalkan:
            continue
        kerja = kendali_mod.kerja_berjalan(mine["slug"]) if mine else None
        proses = kendali_mod.proses_kanal(pf, utama)
        berjalan = bool(kerja or proses)
        if kerja:
            status, ket = "berjalan", f"{kendali_mod.NAMA_TAHAP.get(kerja.get('tahap') or '', 'Persiapan')} — {kerja.get('siapa') or 'tim'}"
        elif proses:
            status, ket = "menunggu", "Menunggu (kuota Claude / giliran / lanjut otomatis)"
        elif mine and mine.get("youtube"):
            status, ket = "selesai", "Sudah diunggah ke YouTube"
        elif mine and mine.get("keputusan") == "setuju":
            status, ket = "selesai", "Disetujui — sedang/akan diunggah"
        elif mine and mine["selesai"].get("paket"):
            status, ket = "menunggu_bos", "Menunggu persetujuan Bos"
        elif mine:
            status, ket = "terhenti", f"Terhenti di tahap {mine['tahap']} — bisa dilanjutkan"
        elif ubah.get("aksi") == "lewati":
            status, ket = "dilewati", "Dilewati oleh Bos hari ini"
        else:
            mulai = pf["jadwal"]["jam_produksi"]
            if pf["id"] == utama and not (pf.get("teater") or {}).get("aktif"):
                mulai = _jam_timer()
            status, ket = "belum", f"Belum mulai · jadwal {mulai}"
        if pf["id"] == utama:
            log = OUT / f"harian-{tgl}.log"
        elif pf["jenis"] == "turunan" and pf["induk"] == utama:
            log = OUT / f"turunan-{slug_utama}.log" if slug_utama and (OUT / f"turunan-{slug_utama}.log").is_file() else OUT / f"harian-{tgl}.log"
        else:
            log = max([OUT / "slot-service.log", OUT / "slot-cli.log"], key=lambda f: f.stat().st_mtime if f.is_file() else 0)
        selesai_ = status in ("selesai", "menunggu_bos")
        hasil.append({
            "kanal": pf["id"], "nama": pf["nama"], "jenis": pf["jenis"], "utama": pf["id"] == utama, "status": status, "keterangan": ket,
            "slug": mine["slug"] if mine else None, "judul": mine["judul"] if mine else None, "selesai": mine["selesai"] if mine else None,
            "tahap": (kerja or {}).get("tahap") or (mine or {}).get("tahap"), "thumb": (mine or {}).get("thumb"),
            "log": _ekor(log), "bisa": {"mulai": not berjalan and not selesai_ and status != "dilewati",
                                        "hentikan": berjalan, "ulang": bool(mine) and not berjalan and not (mine.get("keputusan") or mine.get("youtube"))},
        })
    return hasil


def aksi_kendali(aksi: str, body: dict) -> dict:
    utama = akun._publish().kanal_utama()
    pf = next((x for x in akun._kanal().daftar() if x["id"] == str(body.get("kanal", ""))), None)
    if not pf:
        raise ValueError("channel tidak dikenal")
    tgl = dt.date.today().isoformat()
    slug_utama = next((x["slug"] for x in daftar_produksi() if x["slug"].startswith(tgl) and (x.get("label") or "").startswith("Produksi")
                       and (x.get("kanal") or utama) == utama), None)
    if aksi == "mulai":
        return {"ok": True, "pesan": kendali_mod.mulai(pf, utama, slug_utama)}
    if aksi == "hentikan":
        return {"ok": True, "pesan": kendali_mod.hentikan(pf, utama)}
    if aksi == "ulang":
        slug = str(body.get("slug", ""))
        if not SLUG_RE.match(slug):
            raise ValueError("produksi tidak valid")
        return {"ok": True, "pesan": kendali_mod.ulang(pf, utama, slug, str(body.get("tahap", "")))}
    raise ValueError("aksi tidak dikenal")


# ------------------------------------------------------------------ konektor
def _konektor_fb() -> dict:
    try:
        st = akun._fb().status()
    except Exception as e:
        return {"id": "facebook", "nama": "Halaman Facebook", "status": "galat", "detail": str(e)[:120]}
    if not st["didukung"]:
        return {"id": "facebook", "nama": "Halaman Facebook", "status": "tidak tersedia", "detail": st["alasan"]}
    if st["akun"]:
        return {"id": "facebook", "nama": "Halaman Facebook", "status": "terhubung",
                "detail": f"{len(st['akun'])} Halaman terhubung — atur per channel di Profil Channel"}
    return {"id": "facebook", "nama": "Halaman Facebook", "status": "siap" if st["aplikasi"] else "belum",
            "detail": "Hubungkan Halaman di bagian Facebook di atas" if st["aplikasi"] else "Isi dulu 'Aplikasi Meta (Facebook)' di Kunci API"}


def _konektor_ig() -> dict:
    try:
        st = akun._ig().status()
    except Exception as e:
        return {"id": "instagram", "nama": "Instagram Reels", "status": "galat", "detail": str(e)[:120]}
    n = len(st["akun"])
    if not st["didukung"]:
        return {"id": "instagram", "nama": "Instagram Reels", "status": "tidak tersedia", "detail": st["alasan"]}
    if n:
        return {"id": "instagram", "nama": "Instagram Reels", "status": "terhubung", "detail": f"{n} akun terhubung — atur per channel di Profil Channel"}
    return {"id": "instagram", "nama": "Instagram Reels", "status": "siap" if st["aplikasi"] else "belum",
            "detail": "Hubungkan akun di bagian Instagram di atas" if st["aplikasi"] else "Isi dulu 'Aplikasi Meta (Instagram)' di Kunci API"}


def konektor() -> list[dict]:
    """Platform publikasi selain channel YouTube (channel & kunci API: lihat akun.py)."""
    return [
        {"id": "threads", "nama": "Threads", "status": "ditunda", "detail": "Ditunda — fokus YouTube dulu (keputusan Bos)"},
        {"id": "tiktok", "nama": "TikTok", "status": "segera", "detail": "Rencana: unggah video yang sama ke TikTok"},
        _konektor_ig(),
        _konektor_fb(),
    ]


# ------------------------------------------------------------------ tim & pedoman
def tim() -> list[dict]:
    out = []
    for s in kc.STAFF:
        ws = TEAM / (s.workspace or "")
        skills = sorted(p.name for p in (ws / ".claude/skills").glob("*") if p.is_dir()) if s.workspace else []
        jur = kc._tail(kc.jurnal_file(s), 5) if s.workspace else ""
        out.append({
            "id": s.id, "nama": s.name, "jabatan": s.jabatan, "keahlian": s.keahlian,
            "model": kc.model_staf(s), "model_bawaan": s.model or kc.MODEL, "workspace": s.workspace, "skill": skills,
            "pedoman": rtext(ws / "pedoman.md", 20000) if s.workspace else "",
            "riwayat": riwayat_pedoman(s.id),
            "jurnal": [l[2:] for l in jur.splitlines()],
            "avatar": f"/_gw/assets/avatars/{s.workspace}.png",
        })
    return out


RIWAYAT = TEAM / "docs/pedoman-riwayat"   # cadangan tiap versi pedoman (karyawan tidak bisa menulis di docs/)
pengaturan_mod = importlib.import_module("pengaturan")  # pipeline/pengaturan.py


def _staf(sid: str):
    s = next((x for x in kc.STAFF if x.id == sid), None)
    if not s or not s.workspace:
        raise ValueError("karyawan tidak dikenal")
    return s


def riwayat_pedoman(sid: str) -> list[dict]:
    d = RIWAYAT / sid
    out = []
    for f in sorted(d.glob("*.md"), reverse=True)[:30]:
        waktu, _, oleh = f.stem.partition("_")
        out.append({"versi": f.stem, "waktu": waktu.replace("T", " "), "oleh": oleh.replace("-", " ") or "?", "ukuran": f.stat().st_size})
    return out


def simpan_pedoman(sid: str, isi: str, oleh: str = "Bos (panel web)") -> dict:
    s = _staf(sid)
    if len(isi) > 30000:
        raise ValueError("pedoman terlalu panjang (maks 30.000 karakter)")
    f = TEAM / s.workspace / "pedoman.md"
    lama = rtext(f, 40000)
    if lama.strip() == isi.strip():
        return {"ok": True, "pesan": "Tidak ada perubahan"}
    d = RIWAYAT / sid
    d.mkdir(parents=True, exist_ok=True)
    if lama:  # simpan versi lama dulu → bisa dikembalikan
        (d / f"{dt.datetime.now().strftime('%Y-%m-%dT%H-%M-%S')}_{re.sub(r'[^A-Za-z]+', '-', oleh)[:30]}.md").write_text(lama, encoding="utf-8")
    f.write_text(isi.rstrip() + "\n", encoding="utf-8")
    kc.jurnal("Raka", f"Pedoman {s.name} diubah oleh {oleh} (versi lama disimpan di riwayat)")
    return {"ok": True, "pesan": f"Pedoman {s.name} tersimpan — berlaku di pekerjaan & chat berikutnya"}


def isi_riwayat(sid: str, versi: str) -> str:
    if not re.fullmatch(r"[\w-]+", versi):
        raise ValueError("versi tidak valid")
    f = RIWAYAT / sid / f"{versi}.md"
    if not f.is_file():
        raise ValueError("versi tidak ditemukan")
    return rtext(f, 40000)


def pengaturan_suara() -> dict:
    s = pengaturan_mod.baca()["suara"]
    def suara_eleven():
        try:
            k = (konf.rahasia("elevenlabs") / "api_key").read_text().strip()
            req = urllib.request.Request("https://api.elevenlabs.io/v1/voices", headers={"xi-api-key": k})
            with urllib.request.urlopen(req, timeout=15) as r:
                v = json.loads(r.read())["voices"]
            return [{"id": x["voice_id"], "nama": x["name"].split(" - ")[0], "bahasa": (x.get("labels") or {}).get("language") or
                     ("en" if (x.get("labels") or {}).get("accent") in ("american", "british", "australian") else ""),
                     "logat": (x.get("labels") or {}).get("accent") or "", "ket": (x.get("labels") or {}).get("description") or
                     (x.get("labels") or {}).get("use_case") or ""} for x in v]
        except Exception:
            return []
    return {**s, "suara_eleven": akun.cached("suara-eleven", 3600, suara_eleven)}


pemakaian_mod = importlib.import_module("pemakaian")  # pipeline/pemakaian.py


def kuota() -> dict:
    """Halaman Kuota & Kesehatan: Claude (dari catatan sendiri), ElevenLabs (API), Gemini & YouTube (catatan), disk, layanan."""
    import shutil
    now = dt.datetime.now()
    rec = pemakaian_mod.baca(now - dt.timedelta(days=7))
    cl = [r for r in rec if r["jenis"] == "claude"]
    def ringkas(rs):
        return {"panggilan": len(rs), "keluar": sum(r.get("keluar", 0) for r in rs),
                "masuk": sum(r.get("masuk", 0) + r.get("cache", 0) for r in rs), "biaya": round(sum(r.get("biaya", 0) for r in rs), 2)}
    def sejak(rs, t):
        return [r for r in rs if dt.datetime.fromisoformat(r["waktu"]) >= t]
    awal_hari = now.replace(hour=0, minute=0, second=0, microsecond=0)
    per_staf: dict[str, list] = {}
    for r in cl:
        per_staf.setdefault(r.get("staf") or "?", []).append(r)
    limit = [r for r in rec if r["jenis"] == "limit"]
    gem = [r for r in sejak(rec, awal_hari) if r["jenis"] == "gemini"]
    gem_model: dict[str, dict] = {}
    for r in gem:
        g = gem_model.setdefault(r.get("model") or "?", {"ok": 0, "gagal": 0})
        g["ok" if r.get("hasil") == "ok" else "gagal"] += 1
    yt = [r for r in sejak(rec, awal_hari) if r["jenis"] == "youtube"]

    def eleven():
        try:
            k = (konf.rahasia("elevenlabs") / "api_key").read_text().strip()
            with urllib.request.urlopen(urllib.request.Request("https://api.elevenlabs.io/v1/user/subscription",
                                                               headers={"xi-api-key": k}), timeout=15) as r:
                d = json.loads(r.read())
            return {"pakai": d.get("character_count"), "batas": d.get("character_limit"), "paket": d.get("tier"),
                    "reset": dt.datetime.fromtimestamp(d["next_character_count_reset_unix"]).isoformat(timespec="minutes")
                    if d.get("next_character_count_reset_unix") else None}
        except Exception as e:
            return {"galat": str(e)[:120]}
    el = akun.cached("kuota-eleven", 600, eleven)

    def ukuran():
        du = sistem.ukuran_folder
        return {"output": du(OUT), "studio": du(TEAM / "nadia/catatan/studio")}
    uk = akun.cached("kuota-du", 600, ukuran)
    disk = shutil.disk_usage(HOME)
    layanan = {u: sistem.status_layanan(u) for u in LAYANAN + ["kantor-api"]}

    peringatan = []
    if el.get("batas") and el["pakai"] / el["batas"] > 0.85:
        peringatan.append(["kuning", f"Kredit ElevenLabs tinggal {100 - round(el['pakai'] / el['batas'] * 100)}% — suara cadangan & efek baru bisa terhenti"])
    if disk.free / disk.total < 0.15:
        peringatan.append(["merah", f"Ruang disk tinggal {round(disk.free / disk.total * 100)}% ({disk.free / 1e9:.1f} GB)"])
    lim_hari = [r for r in limit if dt.datetime.fromisoformat(r["waktu"]) >= awal_hari]
    if lim_hari:
        peringatan.append(["kuning", f"Kuota Claude sempat habis {len(lim_hari)}× hari ini (terakhir saat {lim_hari[-1].get('siapa')} bekerja) — pekerjaan lanjut otomatis setelah reset"])
    if len(limit) >= 6:
        peringatan.append(["merah", f"Kuota Claude habis {len(limit)}× dalam 7 hari — pertimbangkan menurunkan model sebagian karyawan (Tim & AI) atau mengurangi channel"])
    for m, g in gem_model.items():
        if g["ok"] + g["gagal"] >= 8:
            peringatan.append(["kuning", f"Gemini {m}: {g['ok'] + g['gagal']} permintaan hari ini — mendekati batas harian gratis (±10)"])
    mati = [u for u, st in layanan.items() if st != "active"]
    if mati:
        peringatan.append(["merah", "Layanan tidak aktif: " + ", ".join(mati)])
    batas7 = (now - dt.timedelta(days=7)).date().isoformat()
    tolak = {(rjson(f, {}) or {}).get("kanal") for f in OUT.glob("*/youtube.json")
             if str((rjson(f, {}) or {}).get("thumbnail", "")).startswith("gagal 403") and f.parent.name[:10] >= batas7}
    if tolak:
        nama = {p["id"]: p["nama"] for p in akun._kanal().daftar()}
        peringatan.append(["merah", "Thumbnail khusus ditolak YouTube untuk " + ", ".join(sorted(nama.get(k, k or "?") for k in tolak))
                           + " — channel belum boleh memasang thumbnail sendiri. Verifikasi channel di youtube.com/verify "
                           "(login akun channel itu); setelah itu thumbnail dipasang ulang otomatis."])
    unit = sum(r.get("unit", 0) for r in yt)
    if unit > 8000:
        peringatan.append(["kuning", f"Perkiraan kuota YouTube hari ini {unit:,}/10.000 unit"])
    return {
        "diperbarui": now.isoformat(timespec="seconds"),
        "claude": {"jam5": ringkas(sejak(cl, now - dt.timedelta(hours=5))), "hari": ringkas(sejak(cl, awal_hari)), "minggu": ringkas(cl),
                   "per_staf": sorted(({"staf": k, **ringkas(v)} for k, v in per_staf.items()), key=lambda x: -x["biaya"]),
                   "limit_minggu": len(limit), "limit_terakhir": limit[-1] if limit else None,
                   "catatan_sejak": cl[0]["waktu"] if cl else None},
        "elevenlabs": el, "gemini": gem_model,
        "youtube": {"upload": len(yt), "unit": unit, "batas": 10000},
        "disk": {"total": disk.total, "bebas": disk.free, "terpakai": disk.used, **uk},
        "layanan": layanan, "peringatan": peringatan,
    }


GW_CRED = konf.rahasia("gateway") / "credentials.json"   # akun login panel (hash scrypt, sama dengan gateway/set-password.js)


def pengaturan_umum() -> dict:
    cred = rjson(GW_CRED, {}) or {}
    return {**pengaturan_mod.baca()["umum"], "pengguna": cred.get("user"),
            "password_diubah": dt.datetime.fromtimestamp(GW_CRED.stat().st_mtime).isoformat(timespec="minutes") if GW_CRED.is_file() else None}


def ganti_password(lama: str, baru: str, ulang: str) -> dict:
    import hashlib
    import hmac
    cred = rjson(GW_CRED)
    if not cred:
        raise ValueError("akun login belum dibuat (jalankan gateway/set-password.js di server)")
    cek = hashlib.scrypt(lama.encode(), salt=bytes.fromhex(cred["salt"]), n=16384, r=8, p=1, dklen=64)
    if not hmac.compare_digest(cek, bytes.fromhex(cred["hash"])):
        raise ValueError("password lama salah")
    if len(baru) < 12:
        raise ValueError("password baru minimal 12 karakter")
    if baru != ulang:
        raise ValueError("ulangan password baru tidak sama")
    if baru == lama:
        raise ValueError("password baru sama dengan yang lama")
    salt = os.urandom(16)
    h = hashlib.scrypt(baru.encode(), salt=salt, n=16384, r=8, p=1, dklen=64)
    akun.tulis_rahasia(GW_CRED, json.dumps({"user": cred["user"], "salt": salt.hex(), "hash": h.hex()}))
    kc.jurnal("Raka", "Password panel diganti oleh Bos")
    return {"ok": True, "pesan": "Password diganti — berlaku untuk login berikutnya"}


# ------------------------------------------------------------------ lisensi
import lisensi as lisensi_mod  # noqa: E402  (pipeline/lisensi.py)


def lisensi_status() -> dict:
    st = lisensi_mod.status()
    return st | {"komputer": lisensi_mod.sidik_jari()[:12], "admin": _admin_lisensi() is not None}


def lisensi_aktivasi(kunci: str) -> dict:
    try:
        st = lisensi_mod.aktivasi(kunci)
    except (lisensi_mod.TidakAktif, ConnectionError) as e:
        raise ValueError(str(e)) from e
    kc.jurnal("Raka", f"(panel web) Lisensi diaktifkan di komputer ini — berlaku sampai {st.get('berlaku_sampai')}")
    return {"ok": True, "pesan": "Lisensi aktif ✅", "status": lisensi_status()}


def _admin_lisensi():
    """Modul admin server lisensi — HANYA ada di server kita (pemegang kunci tanda tangan)."""
    if lisensi_mod.status().get("jenis") != "pemilik":
        return None
    for d in (konf.KODE.parent / "kantor-lisensi", konf.KODE.parent / "lisensi"):
        if (d / "server_lisensi.py").is_file():
            if str(d) not in sys.path:
                sys.path.insert(0, str(d))
            return importlib.import_module("server_lisensi")
    return None


def admin_lisensi(aksi: str, lid: int | None, body: dict) -> dict:
    m = _admin_lisensi()
    if not m:
        raise ValueError("admin lisensi hanya tersedia di server pemilik")
    if aksi == "buat":
        hasil = m.buat(str(body.get("label", "")), int(body.get("hari") or 30), str(body.get("kontak", "")), str(body.get("catatan", "")))
        kc.jurnal("Raka", f"(panel web) Lisensi baru dibuat untuk {body.get('label')} ({body.get('hari')} hari)")
        return {"ok": True, "pesan": "Kunci dibuat — salin sekarang, tidak bisa ditampilkan lagi", **hasil}
    if lid is None:
        raise ValueError("lisensi tidak dipilih")
    if aksi == "masa":
        m.ubah_masa(lid, str(body.get("sampai", "")))
    elif aksi == "cabut":
        m.cabut(lid, bool(body.get("ya", True)))
    elif aksi == "reset":
        m.reset_aktivasi(lid)
    elif aksi == "bayar":
        m.bayar(lid, int(body.get("jumlah") or 0), str(body.get("catatan", "")), body.get("tanggal") or None)
    else:
        raise ValueError("aksi tidak dikenal")
    return {"ok": True, "pesan": "Tersimpan"}


def setup() -> dict:
    """Wizard / cek kesehatan setup: memeriksa sungguhan setiap syarat kantor bisa bekerja, berurutan seperti pemasangan."""
    def jalan(*cmd, timeout=20) -> str:
        try:
            r = subprocess.run(list(cmd), capture_output=True, text=True, timeout=timeout)
            return (r.stdout or r.stderr).strip() if r.returncode == 0 else ""
        except Exception:
            return ""
    langkah = []
    def tambah(id_, grup, judul, status, ket, halaman=None, petunjuk=None, aksi=None):
        langkah.append({"id": id_, "grup": grup, "judul": judul, "status": status, "keterangan": ket, "halaman": halaman,
                        "petunjuk": petunjuk, "aksi": aksi if status != "ok" else None})
    pc = sistem.WINDOWS  # tombol yang membuka jendela di desktop pemakai hanya untuk edisi PC

    # 0. Pengaturan dasar (edisi lokal / PC)
    lis = lisensi_mod.status()
    if lis.get("jenis") != "pemilik":
        tambah("lisensi", "Pengaturan dasar", "Lisensi Kantor AI", "ok" if lis["aktif"] else "belum",
               f"Aktif sampai {dt.datetime.fromtimestamp(lis['berlaku_sampai']):%d %b %Y}" if lis["aktif"] else lis["alasan"],
               "lisensi", "Masukkan kunci lisensi (KAI-…) yang Anda terima dari penjual.")
    if konf.MODE == "lokal":
        tambah("konfig", "Pengaturan dasar", "Berkas pengaturan kantor.toml", "ok" if konf.BERKAS.is_file() and konf.PEMILIK != "Pemilik" else "belum",
               f"Pemilik: {konf.SAPAAN} · data di {konf.DATA}" if konf.BERKAS.is_file() else f"Belum ada {konf.BERKAS}",
               None, "Salin kantor.contoh.toml ke lokasi itu lalu isi nama Anda (pemilik.nama).")
        tambah("jam", "Pengaturan dasar", "Zona jam komputer", "ok" if konf.jam_pc_cocok() else "peringatan",
               f"Jadwal memakai {konf.ZONA_NAMA} ({konf.ZONA_LABEL})" if konf.jam_pc_cocok() else f"Jam komputer tidak memakai zona {konf.ZONA_LABEL} — jadwal produksi bisa bergeser",
               None, "Samakan zona waktu Windows dengan waktu.zona di kantor.toml (Pengaturan Windows → Waktu & bahasa).")
    # 1. Otak AI
    ver = jalan(str(kc.CLAUDE_BIN), "--version")
    tambah("claude", "Otak AI", "Claude Code terpasang", "ok" if ver else "belum", ver or "Claude Code belum terpasang di server",
           petunjuk=None if ver else ("Tekan tombol di kanan: jendela pemasangan resmi Anthropic terbuka; tunggu sampai selesai."
                                      if pc else "Pasang Claude Code (installer resmi Anthropic), lalu jalankan `claude` sekali untuk login."),
           aksi={"id": "pasang-claude", "label": "Pasang Claude Code"} if pc else None)
    sl = konf.status_login_claude()
    login = sl["ok"]
    rec = [r for r in pemakaian_mod.baca(dt.datetime.now() - dt.timedelta(days=2)) if r["jenis"] == "claude"]
    terbukti = any(not r.get("galat") for r in rec)
    hampir = login and sl["sisa_hari"] is not None and sl["sisa_hari"] <= 7
    tambah("claude-login", "Otak AI", "Login akun Claude (Pro/Max)",
           "belum" if not login else "peringatan" if hampir or (rec and not terbukti) else "ok",
           sl["ket"] + (f" — tinggal {sl['sisa_hari']} hari, perbarui sebelum habis" if hampir else "")
           + (" · terbukti bekerja 2 hari terakhir" if login and terbukti and not hampir else ""),
           petunjuk=None if login and not hampir else ("Tekan Hubungkan Claude: jendela Claude terbuka → pilih login akun Claude → browser terbuka → "
                                        "masuk & setujui. Halaman ini berubah hijau sendiri begitu berhasil." if pc
                                        else "Di server jalankan `claude setup-token` (login ±1 tahun), simpan tokennya di ~/.kantor-claude/oauth-token "
                                             "(chmod 600), lalu Mulai ulang dari Saklar. Cara cepat: `claude` → /login (habis ±sebulan)."),
           aksi={"id": "hubungkan-claude", "label": "Hubungkan Claude"} if pc and ver else None)

    # 2. Alat produksi
    node = jalan("node", "--version")
    tambah("node", "Alat produksi", "Node.js 22+", "ok" if node and int(node.lstrip("v").split(".")[0]) >= 22 else "belum", node or "Node.js belum terpasang")
    ff = jalan("ffmpeg", "-version").splitlines()[0] if jalan("ffmpeg", "-version") else ""
    tambah("ffmpeg", "Alat produksi", "ffmpeg (olah audio & video)", "ok" if ff else "belum", ff[:60] or "ffmpeg belum terpasang")
    rem = (PIPE / "remotion/node_modules/.bin/remotion").exists()
    chrome = next((PIPE / "remotion/node_modules/.remotion/chrome-headless-shell").rglob("chrome-headless-shell"), None) if rem else None
    tambah("render", "Alat produksi", "Mesin render video (Remotion + Chrome)", "ok" if rem and chrome else "belum",
           "Siap" if rem and chrome else "Remotion/Chrome belum terpasang", petunjuk=None if rem and chrome else "Jalankan `npm install` di folder pipeline/remotion.")
    whisper = any((konf.RUMAH / ".cache/huggingface/hub").glob("models--*faster-whisper*")) if (konf.RUMAH / ".cache/huggingface/hub").is_dir() else False
    tambah("whisper", "Alat produksi", "Model Whisper (subtitle per kata)", "ok" if whisper else "peringatan",
           "Terunduh" if whisper else "Akan diunduh otomatis saat narasi pertama (±500 MB)")

    # 3. Kunci & akun
    kunci = {k["id"]: k for k in akun.daftar_kunci()}
    def k_(id_, judul, wajib, halaman="kunci", ket_ok="Tersimpan", ket_belum="Belum diisi"):
        ada = kunci.get(id_, {}).get("tersimpan")
        tambah(id_, "Kunci & akun", judul, "ok" if ada else ("belum" if wajib else "opsional"), ket_ok if ada else ket_belum, halaman)
    k_("gemini", "Kunci Gemini (suara narasi)", True)
    k_("google_oauth", "Google OAuth client (hubungkan YouTube)", True)
    k_("elevenlabs", "ElevenLabs (efek suara & suara cadangan)", False, ket_belum="Opsional — tanpa ini tidak ada efek suara baru & cadangan suara")
    k_("discord", "Bot Discord", False, ket_belum="Opsional — semua kontrol tersedia di panel")
    try:
        ig = akun._ig().status()
        rusak = [a["username"] or a["id"] for a in ig["akun"] if a["perlu_ulang"] or (a["sisa_hari"] is not None and a["sisa_hari"] < 10)]
        tambah("instagram", "Kunci & akun", "Instagram Reels (opsional)",
               "peringatan" if rusak else ("ok" if ig["akun"] else "opsional"),
               f"Perlu dihubungkan ulang: @{', @'.join(rusak)}" if rusak else
               (f"{len(ig['akun'])} akun terhubung" if ig["akun"] else (ig["alasan"] or "Belum dihubungkan")), "akun")
    except Exception as e:
        tambah("instagram", "Kunci & akun", "Instagram Reels (opsional)", "peringatan", str(e)[:120], "akun")
    try:
        fb = akun._fb().status()
        rusak = [a.get("nama") or a["id"] for a in fb["akun"] if a["perlu_ulang"]]
        tambah("facebook", "Kunci & akun", "Halaman Facebook (opsional)", "peringatan" if rusak else ("ok" if fb["akun"] else "opsional"),
               f"Perlu dihubungkan ulang: {', '.join(rusak)}" if rusak else
               (f"{len(fb['akun'])} Halaman terhubung" if fb["akun"] else (fb["alasan"] or "Belum dihubungkan")), "akun")
    except Exception as e:
        tambah("facebook", "Kunci & akun", "Halaman Facebook (opsional)", "peringatan", str(e)[:120], "akun")
    pw = GW_CRED.is_file()
    tambah("password", "Kunci & akun", "Password login panel", "ok" if pw else "belum", "Sudah dibuat" if pw else "Belum dibuat", "pengaturan")

    # 4. Channel & jadwal
    prof = akun._kanal().daftar()
    tambah("kanal", "Channel & jadwal", "Channel YouTube terhubung", "ok" if prof else "belum",
           f"{len(prof)} channel terhubung" if prof else "Belum ada channel — hubungkan dari Channel & Kinerja", "kinerja")
    aktif = [x for x in prof if x["status"] == "aktif"]
    tambah("aktif", "Channel & jadwal", "Minimal satu channel aktif (profil & jadwal terisi)", "ok" if aktif else "belum",
           ", ".join(x["nama"] for x in aktif) or "Belum ada — isi Profil & Jadwal lalu ubah status ke Aktif", "kinerja")
    tanpa = []
    hari_ini = dt.date.today()
    bulan_depan = (hari_ini.replace(day=1) + dt.timedelta(days=32)).strftime("%Y-%m")
    rencana = {**kalender(hari_ini.strftime("%Y-%m"))["hari"], **kalender(bulan_depan)["hari"]}  # 7 hari ke depan bisa lewat akhir bulan
    for x in aktif:
        if x["jenis"] != "baru":
            continue
        ada = any(e["kanal"] == x["id"] and e["status"] == "rencana" for d, es in rencana.items() if d >= dt.date.today().isoformat() for e in es)
        if not ada:
            tanpa.append(x["nama"])
    tambah("rencana", "Channel & jadwal", "Rencana topik tersusun", "ok" if aktif and not tanpa else "peringatan" if aktif else "belum",
           ("Semua channel aktif punya rencana" if not tanpa else "Belum ada rencana: " + ", ".join(tanpa)) if aktif else "Menunggu channel aktif", "jadwal")

    # 5. Otomatisasi
    timer = {t: sistem.status_layanan(t) == "active" for t in ("kantor-harian.timer", "kantor-slot.timer", "kantor-rencana.timer", "kantor-sync-youtube.timer")}
    tambah("otomatis", "Otomatisasi", "Penjadwal otomatis berjalan", "ok" if all(timer.values()) else "belum",
           "Produksi harian, slot per jam, rencana mingguan, sinkron YouTube" if all(timer.values()) else "Tidak aktif: " + ", ".join(t for t, v in timer.items() if not v),
           "operasional")
    wajib = [l for l in langkah if l["status"] != "opsional"]
    return {"langkah": langkah, "selesai": sum(1 for l in wajib if l["status"] == "ok"), "total": len(wajib)}


# ------------------------------------------------------------------ workflow (alur kerja hari ini, per channel)
MENIT_BAWAAN = {"riset": 12, "naskah": 8, "adaptasi": 6, "suara": 4, "animasi": 25, "qc": 8, "paket": 4}
TUGAS = {
    "riset": ("Dimas", "Riset konten", "Meriset topik hari ini: mencari minimal 3 sumber tepercaya (museum, universitas, lembaga resmi), "
              "memeriksa fakta inti, menandai bagian yang ternyata mitos/legenda, dan mengumpulkan 2–4 detail dramatis untuk cerita.",
              "Paket riset (fakta, sumber, catatan 'hati-hati')"),
    "naskah": ("Sekar", "Naskah & storyboard", "Menulis naskah 40–50 detik dengan hook kuat di 3 detik pertama, membagi cerita menjadi adegan, "
               "menentukan tokoh, latar, efek suara, dan teks layar untuk tiap adegan.", "Naskah + storyboard per adegan"),
    "adaptasi": ("Sekar", "Adaptasi bahasa", "Mengadaptasi naskah video induk ke bahasa channel ini — bukan terjemahan kata per kata: "
                 "judul, hook, dan penutup ditulis ulang agar terasa alami bagi penonton negara tujuan.", "Naskah versi bahasa lain"),
    "suara": ("Bayu", "Suara narasi", "Membuat narasi dengan suara profil channel (Gemini; cadangan ElevenLabs), memeriksa logat, tempo, "
              "dan pelafalan, lalu menyelaraskan teks per kata untuk subtitle.", "narasi.wav + waktu per kata"),
    "animasi": ("Nadia", "Animasi & render", "Menyusun animasi tiap adegan, subtitle per kata, musik & efek suara, lalu merender video "
                "vertikal 1080×1920.", "video.mp4 + thumbnail"),
    "qc": ("Laras", "Quality control", "Memeriksa fakta, ejaan, durasi, sinkron suara–gambar, dan kepatuhan kebijakan YouTube. "
           "Bila ada temuan, video dikembalikan ke tahap yang perlu diperbaiki.", "Laporan QC (LOLOS / REVISI)"),
    "paket": ("Yoga", "Paket publikasi", "Menyiapkan judul final, deskripsi, tag, dan jadwal tayang, lalu mengirim video ke Bos untuk ditonton.",
              "Paket publikasi + tombol ✅/❌"),
    "persetujuan": ("Bos", "Persetujuan Bos", "Bos menonton video lalu menekan ✅ (tayang) atau ❌ (revisi dengan alasan). "
                    "Pada mode otomatis, video yang lolos QC disetujui sendiri.", "Keputusan tayang"),
    "tayang": ("Yoga", "Unggah & tayang", "Mengunggah ke YouTube dan menjadwalkan tayang pada jam tayang channel.", "Video tayang di YouTube"),
}


def _rata_menit() -> dict:
    """Perkiraan durasi tiap tahap dari riwayat nyata (alur.json 10 produksi terakhir); bawaan bila belum ada."""
    kumpul: dict[str, list[float]] = {}
    for f in sorted(OUT.glob("*/alur.json"), key=lambda x: x.stat().st_mtime)[-10:]:
        for x in (rjson(f, {}) or {}).get("tahap", []):
            try:
                m = (dt.datetime.fromisoformat(x["selesai"]) - dt.datetime.fromisoformat(x["mulai"])).total_seconds() / 60
            except Exception:
                continue
            if 0.5 <= m <= 240:
                kumpul.setdefault(x["tahap"], []).append(m)
    return {t: round(sum(v) / len(v)) if (v := kumpul.get(t)) else MENIT_BAWAAN[t] for t in MENIT_BAWAAN}


def workflow() -> dict:
    hari = dt.date.today()
    kal = {e["kanal"]: e for e in (kalender(hari.strftime("%Y-%m")).get("hari", {}).get(hari.isoformat()) or [])}
    rata = akun.cached("rata-menit", 600, _rata_menit)
    profil = {p["id"]: p for p in akun._kanal().daftar()}
    saklar_ = saklar()
    aktif_jadwal = not saklar_["jeda"] and saklar_["lisensi"]["aktif"]
    now = dt.datetime.now()
    kanal = []
    for k in kendali_hari_ini():
        pf, e = profil.get(k["kanal"], {}), kal.get(k["kanal"], {})
        studio = (pf.get("konten") or {}).get("mesin") == "studio"
        urutan = (["adaptasi"] if k["jenis"] == "turunan" else [] if studio else ["riset"]) + \
                 (["naskah"] if k["jenis"] != "turunan" else []) + ["suara", "animasi", "qc", "paket", "persetujuan", "tayang"]
        alur = (rjson(OUT / k["slug"] / "alur.json", {}) or {}).get("tahap", []) if k.get("slug") else []
        catat = {}
        for x in alur:  # tahap terakhir per nama (revisi QC bisa mengulang tahap)
            nama = "adaptasi" if k["jenis"] == "turunan" and x["tahap"] == "naskah" else x["tahap"]
            catat[nama] = x
        sel = k.get("selesai") or {}
        selesai_map = {"riset": sel.get("riset"), "naskah": sel.get("naskah"), "adaptasi": sel.get("naskah"), "suara": sel.get("suara"),
                       "animasi": sel.get("render"), "qc": sel.get("qc"), "paket": sel.get("paket"),
                       "persetujuan": sel.get("keputusan"), "tayang": sel.get("youtube")}
        try:
            jm = dt.datetime.combine(hari, dt.time(*map(int, (e.get("mulai") or pf.get("jadwal", {}).get("jam_produksi") or "05:00").split(":"))))
        except Exception:
            jm = now
        jt = e.get("tayang") or (pf.get("jadwal") or {}).get("jam_tayang")
        kursor = jm if k["status"] == "belum" else now
        simpul = []
        for i, t in enumerate(urutan):
            siapa, judul, tugas, keluaran = TUGAS[t]
            c = catat.get(t, {})
            if selesai_map.get(t):
                st = "selesai"
            elif k["status"] == "berjalan" and k.get("tahap") in (t, "naskah" if t == "adaptasi" else None):
                st = "berjalan"
            elif t == "persetujuan" and k["status"] == "menunggu_bos":
                st = "menunggu"
            elif k["status"] == "dilewati":
                st = "dilewati"
            else:
                st = "belum"
            menit = rata.get(t)
            mulai = c.get("mulai")
            perkiraan_mulai = None
            if st == "belum" and t not in ("persetujuan", "tayang"):
                perkiraan_mulai = kursor.isoformat(timespec="seconds")
                kursor += dt.timedelta(minutes=menit or 5)
            elif st == "berjalan" and mulai:
                sisa = max(1, (menit or 5) - (now - dt.datetime.fromisoformat(mulai)).total_seconds() / 60)
                kursor = now + dt.timedelta(minutes=sisa)
            if t == "tayang" and jt and st != "selesai":
                try:
                    perkiraan_mulai = dt.datetime.combine(hari, dt.time(*map(int, jt.split(":")))).isoformat(timespec="seconds")
                except Exception:
                    pass
            staf = kc.BY_ID.get(siapa.lower())  # id karyawan tetap; nama tampilan bisa diganti di kantor.toml
            simpul.append({"id": t, "judul": judul, "siapa": staf.name if staf else siapa, "status": st, "tugas": tugas, "keluaran": keluaran,
                           "menit": menit, "mulai": mulai, "selesai": c.get("selesai") if st == "selesai" else None,
                           "perkiraan_mulai": perkiraan_mulai, "berikut": urutan[i + 1] if i + 1 < len(urutan) else None,
                           "model": pengaturan_mod.model_staf(staf.id, staf.model or kc.MODEL) if staf else None})
        kanal.append({"kanal": k["kanal"], "nama": k["nama"], "jenis": k["jenis"], "status": k["status"], "keterangan": k["keterangan"],
                      "judul": k.get("judul") or e.get("judul"), "topik": e.get("topik"), "risiko": e.get("risiko"), "tayang": jt,
                      "berjalan": k["status"] == "berjalan", "simpul": simpul})
    return {"sekarang": now.isoformat(timespec="seconds"), "aktif": any(x["berjalan"] for x in kanal), "jadwal_aktif": aktif_jadwal,
            "lampu": saklar_["lampu"], "kanal": kanal}


def _bag_turunan(slug_t: str, g: tuple[bool, bool] | None) -> str | None:
    run = rjson(OUT / slug_t / "run.json", {}) or {}
    if run.get("fmt"):
        return "panjang" if str(run["fmt"]).endswith("panjang") else "short"
    return None if g is None else ("panjang" if g[1] else "short")


# ------------------------------------------------------------------ alur kerja v2 (diagram "sistem saraf" di halaman utama panel)
def _giliran_panjang(prof: dict, tgl: dt.date) -> tuple[bool, bool] | None:
    """(induk panjang?, turunan panjang?) hari itu — Bos 2026-11-24: Minggu Indonesia panjang, Sabtu channel luar panjang."""
    try:
        t = importlib.import_module("teater")
        return t.induk_panjang(prof, tgl), t.giliran_panjang(prof, tgl)
    except Exception:
        return None


def _jejak_alur(slug: str) -> tuple[list[dict], list[dict]]:
    """Pecah alur.json induk jadi (langkah induk, langkah turunan) + petakan tiap tahap ke simpul diagram.
    Laras tercatat 'qc' untuk uji baca maupun QC: qc sebelum 'suara' = uji baca. Animasi setelah 'paket' = thumbnail.
    Fase induk berakhir pada 'qc' pertama setelah 'paket'; tahap sesudahnya milik versi turunan (adaptasi bahasa)."""
    tahap = (rjson(OUT / slug / "alur.json", {}) or {}).get("tahap", [])
    fase: list[list[dict]] = [[]]
    sudah_suara = sudah_paket = False
    for x in tahap:
        t = x.get("tahap")
        if t == "qc":
            simpul, aksi = ("qc", "QC video") if sudah_paket else ("uji", "Uji baca naskah")
        elif t == "naskah":
            simpul, aksi = "sekar", ("Adaptasi naskah" if len(fase) > 1 else "Menulis naskah")
        else:
            simpul, aksi = {"riset": ("dimas", "Riset & cek fakta"), "suara": ("bayu", "Membuat suara per tokoh"),
                            "animasi": ("nadia", "Menggambar thumbnail" if sudah_paket else "Menggambar & merender film"),
                            "paket": ("yoga", "Judul, deskripsi & teks thumbnail")}.get(t, (None, t))
        if not simpul:
            continue
        fase[-1].append({"simpul": simpul, "tahap": t, "aksi": aksi, "mulai": x.get("mulai"), "selesai": x.get("selesai")})
        sudah_suara |= t == "suara"
        sudah_paket |= t == "paket"
        if t == "qc" and sudah_paket and x.get("selesai"):
            fase.append([])
            sudah_suara = sudah_paket = False
    return fase[0], (fase[1] if len(fase) > 1 else [])


def _unggahan(slug: str) -> dict:
    """Persetujuan & unggahan YouTube dari subfolder <slug>-panjang / <slug>-b1."""
    for akhiran in ("-panjang", "-b1"):
        d = OUT / f"{slug}{akhiran}"
        if (d / "publikasi.json").is_file() or (d / "keputusan.json").is_file():
            kep, yt, pub = rjson(d / "keputusan.json"), rjson(d / "youtube.json"), rjson(d / "publikasi.json", {}) or {}
            return {"paket": True, "keputusan": (kep or {}).get("keputusan"), "keputusan_waktu": (kep or {}).get("waktu"),
                    "lewat": (kep or {}).get("lewat"), "youtube": {"id": yt.get("id"), "url": yt.get("url"), "publish_at": yt.get("publish_at")} if yt else None,
                    "judul": pub.get("judul"), "jadwal": pub.get("publish_at")}
    return {"paket": False}


def alur(tanggal: str | None = None) -> dict:
    """Keadaan seluruh sistem hari ini untuk diagram alur kerja: 4 channel (induk + turunan), tahap per simpul dengan jam,
    pekerjaan yang sedang berjalan, gagal/menunggu, mode persetujuan, kuota, rata-rata durasi tahap."""
    tgl = dt.date.fromisoformat(tanggal) if tanggal else dt.date.today()
    km = akun._kanal()
    profil = {p["id"]: p for p in km.daftar()}
    utama = akun._publish().kanal_utama()
    induk = sorted([p for p in profil.values() if p["jenis"] != "turunan" and p["status"] == "aktif" and (p.get("teater") or {}).get("aktif")],
                   key=lambda p: (p["id"] != utama, p["nama"]))
    kuota_ = akun.cached("kuota-alur", 60, kuota)
    # Bos 2026-11-24: "tertahan kuota" hanya bila ada proses yang SEDANG menunggu (kuota bisa direset lebih cepat oleh Bos)
    try:
        tunggu_ = importlib.import_module("kuota").sedang_menunggu()
    except Exception:
        tunggu_ = None
    reset = (tunggu_ or {}).get("reset")
    claude_habis = bool(tunggu_)
    kanal_out, slot_id = [], ["asal", "happy", "konon", "old"]
    for i, pf in enumerate(induk[:2]):
        slug = f"{tgl.isoformat()}-{km.kode(pf)}-v2"
        # produksi lain channel ini yang SEDANG berjalan hari ini (mis. uji konsep baru "-v3uji") → itu yang ditampilkan
        # (tanggal apa pun: uji/produksi untuk tanggal besok yang dikerjakan malam ini juga harus terlihat hidup)
        hidup = [d.name for d in sorted(OUT.glob(f"20*-{km.kode(pf)}-*"), key=lambda d: d.stat().st_mtime, reverse=True)[:12]
                 if d.is_dir() and not d.name.endswith(("-en", "-panjang", "-b1")) and (d / "status.json").is_file()
                 and kendali_mod.kerja_berjalan(d.name)]
        if hidup:
            slug = hidup[0]
        g = _giliran_panjang(pf, tgl)
        run = rjson(OUT / slug / "run.json", {}) or {}
        bag_induk = "panjang" if str(run.get("fmt", "")).endswith("panjang") else "short" if run else (None if g is None else ("panjang" if g[0] else "short"))
        lang_induk, lang_turunan = _jejak_alur(slug)
        turunan = [t for t in km.turunan_dari(pf["id"])][:1]
        anggota = [(pf, slug, bag_induk, lang_induk, "induk")] + \
                  [(tp, f"{slug}-{tp['bahasa']}", _bag_turunan(f"{slug}-{tp['bahasa']}", g), lang_turunan, "turunan") for tp in turunan]
        for j, (pr, sl, bag, langkah, jenis) in enumerate(anggota):
            up = _unggahan(sl)
            # sejak 2026-11-22 channel luar diproduksi proses sendiri (jam produksinya sendiri) → penanda & jejak di foldernya
            sendiri = jenis == "turunan" and ((OUT / sl / "alur.json").is_file() or (OUT / sl / "status.json").is_file() or not lang_turunan)
            kunci = sl if jenis == "induk" or sendiri else slug
            if sendiri:
                langkah = _jejak_alur(sl)[0]
            kerja = kendali_mod.kerja_berjalan(kunci) if (OUT / kunci).is_dir() else None
            status_f = rjson(OUT / kunci / "status.json")
            gagal = rjson(OUT / kunci / "teater-gagal.json")
            fase_ini = not up["paket"] if (jenis == "induk" or sendiri) else (_unggahan(slug)["paket"] and not up["paket"])
            sekarang = None
            if kerja and fase_ini:
                sekarang = {"siapa": kerja.get("siapa"), "tahap": kerja.get("tahap"), "keterangan": kerja.get("keterangan"),
                            "sejak": (langkah[-1]["mulai"] if langkah else kerja.get("mulai")), "tunggu_claude": claude_habis, "lanjut": reset if claude_habis else None}
            elif status_f and fase_ini and not kerja:
                sekarang = {"siapa": status_f.get("siapa"), "tahap": status_f.get("tahap"), "keterangan": status_f.get("keterangan"), "terhenti": True,
                            "sejak": status_f.get("diperbarui")}
            st = "selesai" if up.get("youtube") else "menunggu_bos" if up["paket"] and not up.get("keputusan") else \
                 "unggah" if up.get("keputusan") == "setuju" else "ditolak" if up.get("keputusan") else \
                 "jalan" if sekarang and not sekarang.get("terhenti") else                  "siap" if langkah and langkah[-1]["simpul"] == "qc" and langkah[-1].get("selesai") and not sekarang else "terhenti" if (gagal and fase_ini and not kerja) or (sekarang and sekarang.get("terhenti")) else \
                 "antre"
            jad = pr.get("jadwal") or {}
            kanal_out.append({
                "slot": slot_id[i * 2 + j], "id": pr["id"], "nama": pr["nama"], "jenis": jenis, "bahasa": pr.get("bahasa"),
                "format": bag, "tayang": jad.get("jam_tayang"), "mulai_jadwal": jad.get("jam_produksi"),
                "slug": sl, "topik": (rjson(OUT / sl / "run.json", {}) or {}).get("topik") or (run.get("topik") if jenis == "induk" else None), "judul": up.get("judul"), "status": st, "langkah": langkah, "sekarang": sekarang,
                "gagal": ({"waktu": gagal.get("waktu"), "coba": gagal.get("coba"), "galat": (gagal.get("galat") or "")[:200]} if gagal and fase_ini and not kerja else None),  # sedang dikerjakan lagi → bukan gagal
                "persetujuan": {k: up.get(k) for k in ("keputusan", "keputusan_waktu", "lewat")}, "youtube": up.get("youtube"),
                "mode_aman": (OUT / sl / "mode-aman.json").is_file(),
            })
    pg = pengaturan_mod.baca().get("umum", {})
    gem = kuota_.get("gemini") or {}
    lay = kuota_.get("layanan") or {}
    return {
        "sekarang": dt.datetime.now().isoformat(timespec="seconds"), "tanggal": tgl.isoformat(),
        "persetujuan": pg.get("persetujuan", "manual"), "jadwal_aktif": not saklar()["jeda"],
        "kanal": kanal_out, "rata_menit": akun.cached("rata-menit", 600, _rata_menit),
        "sehat": {
            "claude": {"panggilan_5jam": ((kuota_.get("claude") or {}).get("jam5") or {}).get("panggilan"), "habis": claude_habis, "reset": reset},
            "gemini_cadangan": any("cadangan" in k and (v or {}).get("ok") for k, v in gem.items()),
            "youtube": kuota_.get("youtube"), "layanan": {"aktif": sum(1 for v in lay.values() if v == "active"), "total": len(lay)},
            "peringatan": ([["kuning", f"Film {k['nama']} dibuat dengan mode aman (gagal 2× dengan kamera berjalan → gaya kamera versi lama). Video tetap jadi."]
                            for k in kanal_out if k.get("mode_aman")] + kuota_.get("peringatan", []))[:6],
        },
        "jurnal": jurnal(12),
        # pagi sebelum produksi: kartu agen tetap menampilkan hasil terakhir (kemarin), bukan kosong
        "agen": akun.cached(f"agen-{tgl.isoformat()}", 30, lambda: _agen(
            kanal_out if tanggal or any(k["langkah"] for k in kanal_out) else alur((tgl - dt.timedelta(days=1)).isoformat())["kanal"], kuota_)),
    }


def _tujuh_hari() -> dict:
    """Kinerja 7 hari per simpul diagram: rata-rata menit, berapa kali tahap diulang, berapa produksi gagal di simpul itu."""
    batas = (dt.date.today() - dt.timedelta(days=7)).isoformat()
    menit: dict[str, list[float]] = {}
    ulang: dict[str, int] = {}
    gagal: dict[str, int] = {}
    for d in OUT.glob("20*"):
        if not d.is_dir() or d.name[:10] < batas or not (d / "alur.json").is_file():
            continue
        for fase in _jejak_alur(d.name):
            hit: dict[tuple, int] = {}
            for x in fase:
                kunci_ = (x["simpul"], x["aksi"])
                hit[kunci_] = hit.get(kunci_, 0) + 1
                try:
                    m = (dt.datetime.fromisoformat(x["selesai"]) - dt.datetime.fromisoformat(x["mulai"])).total_seconds() / 60
                    if 0 <= m <= 240:
                        menit.setdefault(x["simpul"], []).append(m)
                except Exception:
                    pass
            for (s, _), n in hit.items():
                ulang[s] = ulang.get(s, 0) + max(0, n - 1)
            if fase and (d / "teater-gagal.json").is_file():
                s = fase[-1]["simpul"]
                gagal[s] = gagal.get(s, 0) + 1
    return {s: {"rata": round(sum(v) / len(v), 1) if (v := menit.get(s)) else None, "ulang": ulang.get(s, 0), "gagal": gagal.get(s, 0)}
            for s in set(menit) | set(ulang) | set(gagal)}


def _agen(kanal: list[dict], kuota_: dict) -> dict:
    """Ringkasan 'Hasil terakhir' per simpul diagram — tiga baris yang sama untuk semua agen: hasil · angka · catatan."""
    hasil: dict[str, dict] = {}
    def isi(s, h, a=None, c=None):
        hasil[s] = {"hasil": h, "angka": a, "catatan": c}
    induk = [k for k in kanal if k["jenis"] == "induk"]
    def terakhir(simpul):  # channel terakhir yang dikerjakan simpul ini hari ini
        cocok = [(l.get("selesai") or l.get("mulai") or "", k) for k in kanal for l in k["langkah"] if l["simpul"] == simpul]
        return max(cocok, key=lambda x: x[0])[1] if cocok else None
    def dir_induk(k):
        return OUT / (k["slug"][:-3] if k["jenis"] == "turunan" and k["slug"].endswith(f"-{k.get('bahasa')}") else k["slug"])
    # Penjadwal
    sk = saklar()
    b = sk.get("berikut") or {}
    jalan_hari = any(k["langkah"] for k in kanal)
    isi("jadwal", "Produksi harian dipicu 05.00" if jalan_hari else "Belum memicu produksi hari ini",
        (f"berikutnya {dt.datetime.fromtimestamp(b['berikut'] / 1000):%H.%M} · "
         + {"kantor-slot.timer": "cek slot", "kantor-harian.timer": "produksi harian"}.get(b.get("unit", ""), b.get("unit", "").replace(".timer", ""))) if b.get("berikut") else None,
        "Sistem dijeda oleh Bos — tidak memicu produksi" if sk["jeda"] else None)
    # Raka
    rencana = sorted((TEAM / "raka/catatan/rencana").glob("*/jadwal-*.md"), key=lambda f: f.name)
    if rencana:
        tgl_r = rencana[-1].stem.replace("jadwal-", "")
        isi("raka", f"Tugas hari ini dibagikan · {len(kanal)} video", f"rencana minggu {tgl_r[8:10]}/{tgl_r[5:7]}",
            f"{len({f.parent.name for f in rencana if f.name == rencana[-1].name})} channel punya rencana")
    # Dimas
    k = terakhir("dimas") or (induk[-1] if induk else None)
    if k:
        bj = rjson(dir_induk(k) / "bukti.json", {}) or {}
        foto = [v for v in bj.values() if v]
        ilu = sum(1 for v in foto if v.get("jenis") == "ilustrasi")
        isi("dimas", f"Topik: {k.get('topik') or '-'}", f"{len(foto)} foto asli" if bj else None,
            f"{ilu} foto ilustrasi (diberi disclaimer)" if ilu else None)
    # Sekar + Laras uji
    k = terakhir("sekar")
    if k:
        d = dir_induk(k)
        dlg = rjson(d / "short" / "dialog.json") or rjson(d / "panjang" / "dialog.json") or {}
        kata = dlg.get("words") or []
        uji = (rjson(d / "naskah-lolos.json", {}) or {}).get("uji")
        isi("sekar", f"Naskah {k['nama']}" + (f" · “{k['judul']}”" if k.get("judul") else ""),
            f"{len(kata)} kata · ±{round(kata[-1]['end'])} dtk" if kata else None,
            f"baru lolos uji baca pada percobaan ke-{uji}" if uji and uji > 1 else None)
        if uji:
            isi("uji", f"Naskah {k['nama']} lolos", f"percobaan {uji}/3", "diulang sebelum lolos" if uji > 1 else None)
    # Bayu
    k = terakhir("bayu")
    if k:
        d = dir_induk(k)
        sub = next((p for p in (d / "short", d / "panjang") if p.is_dir()), None)
        tokoh = len({f.stem.split("-")[1] for f in sub.glob("tokoh-*.wav")}) if sub else 0
        dlg = rjson(sub / "dialog.json", {}) if sub else {}
        dur = (dlg.get("words") or [{}])[-1].get("end") if dlg else None
        gem = kuota_.get("gemini") or {}
        isi("bayu", f"Suara {k['nama']}" + (f" · {tokoh} suara tokoh" if tokoh else ""), f"±{round(dur)} dtk audio" if dur else None,
            "Gemini akun cadangan dipakai" if any("cadangan" in m and (v or {}).get("ok") for m, v in gem.items()) else None)
    # Nadia
    k = terakhir("nadia")
    if k:
        film = [l for l in k["langkah"] if l["simpul"] == "nadia" and "thumbnail" not in l["aksi"].lower()]
        m = None
        if film and film[-1].get("selesai"):
            m = round((dt.datetime.fromisoformat(film[-1]["selesai"]) - dt.datetime.fromisoformat(film[-1]["mulai"])).total_seconds() / 60)
        thumb = any("thumbnail" in l["aksi"].lower() for l in k["langkah"])
        aman = (OUT / k["slug"] / "mode-aman.json").is_file()
        isi("nadia", f"Film {k['nama']}" + (" + thumbnail" if thumb else ""), f"render {m} mnt" if m is not None else "sedang dirender",
            "mode aman: gagal 2× dengan kamera berjalan → gaya kamera versi lama" if aman else None)
    # Yoga
    k = terakhir("yoga")
    if k:
        pub = next((rjson(OUT / f"{k['slug']}{a}" / "publikasi.json") for a in ("-panjang", "-b1") if (OUT / f"{k['slug']}{a}" / "publikasi.json").is_file()), None) or {}
        yt = next((rjson(OUT / f"{k['slug']}{a}" / "youtube.json") for a in ("-panjang", "-b1") if (OUT / f"{k['slug']}{a}" / "youtube.json").is_file()), None) or {}
        th = str(yt.get("thumbnail") or "")
        isi("yoga", f"“{pub.get('judul') or k.get('judul') or '-'}”", f"{len(pub.get('tags') or [])} tags" if pub else None,
            "Thumbnail ditolak YouTube (channel belum terverifikasi)" if th.startswith("gagal 403") else "Thumbnail gagal dipasang" if th.startswith("gagal") else None)
    # Laras QC
    k = terakhir("qc")
    if k:
        cq = rjson(dir_induk(k) / "catatan-qc.json", {}) or {}
        catat = [c for v in cq.values() for c in (v or [])]
        isi("qc", f"Video {k['nama']} " + ("lolos" if not catat else "lolos dengan catatan"), f"{len(catat)} catatan",
            str(catat[0])[:140] if catat else None)
    # Persetujuan
    kep = [k for k in kanal if k["persetujuan"].get("keputusan")]
    tunggu = [k for k in kanal if k["status"] == "menunggu_bos"]
    if kep or tunggu:
        akhir = max(kep, key=lambda k: k["persetujuan"].get("keputusan_waktu") or "") if kep else None
        isi("setuju", f"{akhir['nama']}: {'disetujui' if akhir['persetujuan']['keputusan'] == 'setuju' else 'ditolak'}"
            + (" otomatis" if akhir["persetujuan"].get("lewat") else " oleh Bos") if akhir else "Belum ada keputusan",
            f"{sum(1 for k in kep if k['persetujuan']['keputusan'] == 'setuju')}/{len(kanal)} disetujui hari ini",
            f"{len(tunggu)} video menunggu Bos" if tunggu else None)
    # Unggah
    sudah = [k for k in kanal if k.get("youtube")]
    tertunda = len(list(OUT.glob(f"{dt.date.today().isoformat()}-*/unggah-tertunda.json")))
    yt = kuota_.get("youtube") or {}
    if sudah or tertunda:
        isi("unggah", f"{len(sudah)}/{len(kanal)} video terjadwal di YouTube", f"kuota {yt.get('unit', 0):,}/{yt.get('batas', 10000):,} unit".replace(",", "."),
            f"{tertunda} unggahan tertunda, dicoba lagi tiap 2 jam" if tertunda else None)
    # Tari
    lap = sorted((TEAM / "tari/catatan/analisis").glob("*.md"), key=lambda f: f.stat().st_mtime)
    if lap:
        f = lap[-1]
        d10 = f.stem[-10:]
        isi("tari", f"Laporan {f.stem.split('-')[0]} {d10[8:10]}/{d10[5:7]}", f"{len(lap)} laporan tersimpan", None)
    return {"hasil": hasil, "tujuh": _tujuh_hari()}


# ------------------------------------------------------------------ saklar utama
def saklar() -> dict:
    """Satu lampu untuk seluruh kantor: hijau normal · kuning dijeda/perlu perhatian · merah berhenti/ada yang belum siap."""
    st = akun.cached("setup-saklar", 12, setup)
    lis = lisensi_mod.status()
    jeda = sistem.jadwal_dijeda()
    layanan = {u: sistem.status_layanan(u) for u in LAYANAN}
    if layanan.get("discord-bot") == "unknown":
        layanan.pop("discord-bot")  # Discord opsional & tidak diatur
    mati = [u for u, v in layanan.items() if v != "active"]
    belum = [l for l in st["langkah"] if l["status"] == "belum"]
    perhatian = [l for l in st["langkah"] if l["status"] == "peringatan"]
    alasan = []
    if not lis["aktif"]:
        alasan.append({"teks": f"Lisensi: {lis['alasan']}", "halaman": "lisensi"})
    alasan += [{"teks": f"{l['judul']}: {l['keterangan']}", "halaman": l.get("halaman") or "setup"} for l in belum]
    if mati:
        alasan.append({"teks": "Layanan mati: " + ", ".join(mati) + " — coba Mulai ulang", "halaman": "operasional"})
    if jeda:
        alasan.append({"teks": "Jadwal produksi dijeda oleh Bos", "halaman": None})
    alasan += [{"teks": f"{l['judul']}: {l['keterangan']}", "halaman": l.get("halaman") or "setup"} for l in perhatian]
    lampu = "merah" if (not lis["aktif"] or belum or mati) else "kuning" if (jeda or perhatian) else "hijau"
    berikut = sorted((t for t in sistem.daftar_timer(sistem.TIMER_PRODUKSI) if t.get("berikut")), key=lambda t: t["berikut"])
    try:
        berjalan = len(kendali_mod._proses())
    except Exception:
        berjalan = 0
    judul = {"hijau": "Kantor berjalan normal", "kuning": "Kantor dijeda" if jeda else "Kantor berjalan — ada yang perlu dicek",
             "merah": "Kantor belum bisa bekerja otomatis"}[lampu]
    return {"lampu": lampu, "judul": judul, "alasan": alasan[:6], "jeda": jeda, "berjalan": berjalan,
            "berikut": berikut[0] if berikut else None, "layanan": layanan, "selesai": st["selesai"], "total": st["total"],
            "lisensi": {"aktif": lis["aktif"], "jenis": lis.get("jenis")}, "pc": sistem.WINDOWS}


def aksi_saklar(aksi: str) -> dict:
    if aksi in ("jeda", "jalan"):
        if not sistem.atur_jeda(aksi == "jeda"):
            raise ValueError("gagal mengubah jadwal")
        kc.jurnal("Raka", f"(panel web) Bos {'MENJEDA semua jadwal produksi' if aksi == 'jeda' else 'menjalankan kembali semua jadwal'}")
        return {"ok": True, "pesan": "Semua jadwal dijeda — produksi yang sedang berjalan dibiarkan selesai" if aksi == "jeda"
                else "Semua jadwal berjalan lagi"}
    if aksi == "mulai-ulang":
        sistem.mulai_ulang_semua()
        kc.jurnal("Raka", "(panel web) Bos memulai ulang semua layanan kantor")
        return {"ok": True, "pesan": "Kantor dinyalakan ulang — halaman tersambung lagi dalam ±15 detik"}
    if aksi in ("pasang-claude", "hubungkan-claude"):
        if not sistem.WINDOWS:
            raise ValueError("di server, pasang & login Claude Code lewat terminal (SSH)")
        if aksi == "pasang-claude":  # installer resmi Anthropic, ditampilkan di jendela agar pemakai melihat prosesnya
            sistem.buka_jendela(["powershell", "-NoExit", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command",
                                 "Write-Host 'Memasang Claude Code (installer resmi Anthropic)...'; irm https://claude.ai/install.ps1 | iex; "
                                 "Write-Host ''; Write-Host 'Selesai. Tutup jendela ini lalu kembali ke panel Kantor AI.'"], "Pasang Claude Code")
            return {"ok": True, "pesan": "Jendela pemasangan terbuka — tunggu sampai selesai, panel mendeteksi otomatis"}
        sistem.buka_jendela(["cmd", "/k", kc.CLAUDE_BIN], "Hubungkan Claude")
        return {"ok": True, "pesan": "Jendela Claude terbuka — pilih login akun Claude, lalu ikuti langkah di browser"}
    raise ValueError("aksi tidak dikenal")


def keputusan() -> list[dict]:
    return list(reversed(md_table(rtext(TEAM / "raka/catatan/keputusan.md"))))


def jurnal(n: int = 150) -> list[str]:
    return [l[2:] for l in reversed(kc._tail(kc.JURNAL_TIM, n).splitlines())]


# ------------------------------------------------------------------ operasional
def operasional() -> dict:
    act = {u: sistem.status_layanan(u) for u in LAYANAN}
    timers = sistem.daftar_timer(TIMER)
    st = subprocess.run([*KANTOR, "status"], capture_output=True, text=True, timeout=30).stdout
    log = OUT / f"harian-{dt.date.today().isoformat()}.log"
    return {"layanan": act, "timer": timers, "status": st,
            "log": "\n".join(rtext(log).splitlines()[-60:]) if log.is_file() else "(belum ada produksi hari ini)"}


def aksi_operasional(aksi: str) -> dict:
    if aksi not in ("lanjutkan", "produksi", "jadwal", "sinkron-youtube"):
        raise ValueError("aksi tidak dikenal")
    if aksi == "sinkron-youtube":
        r = subprocess.run([PY, str(PIPE / "sync_youtube.py")], cwd=PIPE, capture_output=True, text=True, timeout=120)
    else:
        r = subprocess.run([*KANTOR, aksi], capture_output=True, text=True, timeout=60)
    kc.jurnal("Raka", f"(panel web) Bos menjalankan: {aksi} → {(r.stdout or r.stderr).strip()[:160]}")
    return {"ok": r.returncode == 0, "pesan": (r.stdout or r.stderr).strip()[-600:]}


def ringkasan() -> dict:
    prod = daftar_produksi()
    hari_ini = dt.date.today().isoformat()
    return {
        "menunggu": sum(1 for p in prod if p["selesai"]["paket"] and not p["keputusan"]),
        "hari_ini": next((p for p in prod if p["slug"].startswith(hari_ini) and p["label"] and "Produksi" in p["label"]
                          and p["tahap"] != "selesai"), None)
                    or next((p for p in prod if p["slug"].startswith(hari_ini) and p["label"] and "Produksi" in p["label"]), None),
        "jumlah_video": sum(1 for p in prod if p["youtube"]),
    }


# ------------------------------------------------------------------ HTTP
class H(BaseHTTPRequestHandler):
    server_version = "KantorAPI/1"

    def log_message(self, fmt, *args):  # tenang
        pass

    def kirim(self, code: int, data, ctype="application/json; charset=utf-8"):
        body = data if isinstance(data, bytes) else json.dumps(data, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def alihkan(self, lokasi: str):
        self.send_response(302)
        self.send_header("Location", lokasi)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", "0")
        self.end_headers()

    def berkas(self, p: Path):
        """File media dengan dukungan Range (video bisa digeser di pemutar)."""
        if not p.is_file():
            return self.kirim(404, {"error": "tidak ada"})
        size = p.stat().st_size
        ctype = mimetypes.guess_type(p.name)[0] or "application/octet-stream"
        rng = self.headers.get("Range")
        start, end = 0, size - 1
        if rng and rng.startswith("bytes="):
            a, _, b = rng[6:].partition("-")
            start = int(a) if a else max(0, size - int(b))
            end = int(b) if a and b else size - 1
        length = end - start + 1
        self.send_response(206 if rng else 200)
        self.send_header("Content-Type", ctype)
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(length))
        if rng:
            self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        self.end_headers()
        with p.open("rb") as f:
            f.seek(start)
            left = length
            while left > 0:
                chunk = f.read(min(1 << 16, left))
                if not chunk:
                    break
                try:
                    self.wfile.write(chunk)
                except (BrokenPipeError, ConnectionResetError):
                    return
                left -= len(chunk)

    def _media_publik(self) -> bool:
        """/kantor-media/<token>.mp4 — satu-satunya jalur yang boleh lewat rute publik Caddy (header X-Kantor-Publik)."""
        jalur = urlparse(self.path).path
        publik = self.headers.get("X-Kantor-Publik") is not None
        if not jalur.startswith("/kantor-media/"):
            if publik:
                self.kirim(404, {"error": "tidak ditemukan"})
                return True
            return False
        m = re.fullmatch(r"/kantor-media/([A-Za-z0-9_-]{43})\.mp4", jalur)
        f = akun._ig().berkas_media(m.group(1)) if m else None
        if not f:
            self.kirim(404, {"error": "tidak ditemukan"})
        elif self.command == "HEAD":
            self.send_response(200)
            self.send_header("Content-Type", "video/mp4")
            self.send_header("Content-Length", str(f.stat().st_size))
            self.send_header("Accept-Ranges", "bytes")
            self.end_headers()
        else:
            self.berkas(f)
        return True

    def do_HEAD(self):
        if not self._media_publik():
            self.kirim(405, {"error": "tidak didukung"})

    def do_GET(self):
        if self._media_publik():
            return
        u = urlparse(self.path)
        parts = [unquote(x) for x in u.path.split("/") if x]
        if parts and parts[0] == "kantor-api":
            parts = parts[1:]
        q = parse_qs(u.query)
        try:
            if parts == ["ringkasan"]:
                return self.kirim(200, ringkasan())
            if parts == ["produksi"]:
                return self.kirim(200, daftar_produksi())
            if len(parts) == 2 and parts[0] == "produksi" and SLUG_RE.match(parts[1]):
                return self.kirim(200, detail_produksi(parts[1]))
            if parts == ["kendali"]:
                return self.kirim(200, kendali_hari_ini())
            if parts == ["kalender"]:
                return self.kirim(200, kalender((q.get("bulan") or [None])[0]))
            if parts == ["kanal"]:
                return self.kirim(200, akun.daftar_kanal())
            if parts == ["kanal", "callback"]:
                return self.alihkan(akun.callback(q))
            if parts == ["instagram"]:
                return self.kirim(200, akun.daftar_instagram())
            if parts == ["instagram", "callback"]:
                return self.alihkan(akun.callback_instagram(q))
            if parts == ["facebook"]:
                return self.kirim(200, akun.daftar_facebook())
            if parts == ["facebook", "callback"]:
                return self.alihkan(akun.callback_facebook(q))
            if len(parts) == 2 and parts[0] == "kanal":
                return self.kirim(200, akun.detail_kanal(parts[1]))
            if parts == ["kunci"]:
                return self.kirim(200, akun.daftar_kunci())
            if parts == ["konektor"]:
                return self.kirim(200, konektor())
            if len(parts) == 4 and parts[0] == "tim" and parts[2] == "riwayat":
                return self.kirim(200, {"isi": isi_riwayat(parts[1], parts[3])})
            if parts == ["suara"]:
                return self.kirim(200, pengaturan_suara())
            if parts == ["kuota"]:
                return self.kirim(200, kuota())
            if parts == ["pengaturan"]:
                return self.kirim(200, pengaturan_umum())
            if parts == ["setup"]:
                return self.kirim(200, setup())
            if parts == ["lisensi"]:
                return self.kirim(200, lisensi_status())
            if parts == ["saklar"]:
                return self.kirim(200, saklar())
            if parts == ["workflow"]:
                return self.kirim(200, workflow())
            if parts == ["alur"]:
                return self.kirim(200, alur((q.get("tanggal") or [None])[0]))
            if len(parts) == 3 and parts[0] == "agen" and parts[2] in ("hasil", "log", "chat"):
                if parts[2] == "hasil":
                    return self.kirim(200, agen_panel.hasil(parts[1], akun.cached("alur-kanal", 20, lambda: alur()["kanal"])))
                return self.kirim(200, agen_panel.log(parts[1]) if parts[2] == "log" else agen_panel.chat(parts[1]))
            if len(parts) >= 3 and parts[0] == "berkas" and SLUG_RE.match(parts[1]):
                f = agen_panel.berkas("/".join(parts[1:]))
                return self.berkas(f) if f else self.kirim(404, {"error": "tidak ada"})
            if parts == ["admin-lisensi"]:
                m = _admin_lisensi()
                return self.kirim(200, {"tersedia": bool(m), "daftar": m.daftar() if m else []})
            if len(parts) == 3 and parts[0] == "admin-lisensi" and parts[2] == "riwayat" and parts[1].isdigit():
                m = _admin_lisensi()
                return self.kirim(200, {"riwayat": m.riwayat(int(parts[1])) if m else []})
            if parts == ["tim"]:
                return self.kirim(200, tim())
            if parts == ["keputusan"]:
                return self.kirim(200, keputusan())
            if parts == ["jurnal"]:
                return self.kirim(200, jurnal(int(q.get("n", ["150"])[0])))
            if parts == ["operasional"]:
                return self.kirim(200, operasional())
            if len(parts) == 3 and parts[0] == "media" and SLUG_RE.match(parts[1]) and parts[2] in ("video.mp4", "short.mp4", "panjang.mp4"):
                return self.berkas(OUT / parts[1] / parts[2])
            if len(parts) == 2 and parts[0] == "thumb" and SLUG_RE.match(parts[1]) and (OUT / parts[1] / "thumbnail.jpg").is_file():
                return self.berkas(OUT / parts[1] / "thumbnail.jpg")
            if len(parts) == 2 and parts[0] == "thumb" and SLUG_RE.match(parts[1]):
                d = TEAM / "nadia/catatan/render" / parts[1]
                f = next(iter(sorted(d.glob("adegan-1.jpg"))), None) or next(iter(sorted(d.glob("frame-1*.jpg"))), None)
                return self.berkas(f) if f else self.kirim(404, {"error": "tidak ada"})
            return self.kirim(404, {"error": "tidak ditemukan"})
        except ValueError as e:
            return self.kirim(400, {"error": str(e)})
        except Exception as e:
            return self.kirim(500, {"error": str(e)[:300]})

    def do_POST(self):
        if self.headers.get("X-Kantor") != "1" or self.headers.get("X-Kantor-Publik") is not None:
            return self.kirim(403, {"error": "ditolak"})
        u = urlparse(self.path)
        parts = [unquote(x) for x in u.path.split("/") if x]
        if parts and parts[0] == "kantor-api":
            parts = parts[1:]
        try:
            n = int(self.headers.get("Content-Length") or 0)
            if n > 40000:
                return self.kirim(413, {"error": "terlalu besar"})
            body = json.loads(self.rfile.read(n) or b"{}") if n else {}
        except Exception:
            return self.kirim(400, {"error": "JSON tidak valid"})
        try:
            if len(parts) == 2 and parts[0] == "persetujuan" and SLUG_RE.match(parts[1]):
                return self.kirim(200, putuskan(parts[1], str(body.get("aksi", "")), str(body.get("alasan", ""))))
            if len(parts) == 2 and parts[0] == "operasional":
                return self.kirim(200, aksi_operasional(parts[1]))
            if len(parts) == 3 and parts[0] == "tim" and parts[2] == "model":
                pengaturan_mod.atur_model(_staf(parts[1]).id, str(body.get("model", "")))
                kc.jurnal("Raka", f"Model AI {_staf(parts[1]).name} diganti Bos → {body.get('model')}")
                return self.kirim(200, {"ok": True, "pesan": "Model tersimpan — berlaku di pekerjaan & chat berikutnya"})
            if len(parts) == 3 and parts[0] == "tim" and parts[2] == "pedoman":
                return self.kirim(200, simpan_pedoman(parts[1], str(body.get("isi", ""))))
            if len(parts) == 3 and parts[0] == "tim" and parts[2] == "kembalikan":
                return self.kirim(200, simpan_pedoman(parts[1], isi_riwayat(parts[1], str(body.get("versi", ""))), "Bos (kembalikan versi)"))
            if len(parts) == 2 and parts[0] == "saklar":
                return self.kirim(200, aksi_saklar(parts[1]))
            if parts == ["lisensi", "aktivasi"]:
                return self.kirim(200, lisensi_aktivasi(str(body.get("kunci", ""))))
            if parts == ["admin-lisensi", "buat"]:
                return self.kirim(200, admin_lisensi("buat", None, body))
            if len(parts) == 3 and parts[0] == "admin-lisensi" and parts[1].isdigit():
                return self.kirim(200, admin_lisensi(parts[2], int(parts[1]), body))
            if parts == ["pengaturan", "umum"]:
                pengaturan_mod.atur_umum(body)
                kc.jurnal("Raka", "Pengaturan umum diubah Bos: " + ", ".join(f"{k}={v}" for k, v in body.items()))
                return self.kirim(200, {"ok": True, "pesan": "Pengaturan tersimpan"})
            if parts == ["pengaturan", "password"]:
                return self.kirim(200, ganti_password(str(body.get("lama", "")), str(body.get("baru", "")), str(body.get("ulang", ""))))
            if parts == ["suara"]:
                pengaturan_mod.atur_suara(body)
                kc.jurnal("Raka", "Pengaturan suara cadangan diubah Bos lewat panel")
                return self.kirim(200, {"ok": True, "pesan": "Pengaturan suara tersimpan"})
            if len(parts) == 3 and parts[0] == "agen" and parts[2] == "chat":
                return self.kirim(200, agen_panel.kirim(parts[1], str(body.get("teks", ""))))
            if len(parts) == 3 and parts[0] == "agen" and parts[2] == "sesi-baru":
                return self.kirim(200, agen_panel.sesi_baru(parts[1]))
            if len(parts) == 2 and parts[0] == "kendali":
                return self.kirim(200, aksi_kendali(parts[1], body))
            if len(parts) == 2 and parts[0] == "kalender":
                return self.kirim(200, ubah_jadwal(parts[1], body))
            if parts == ["kanal", "hubungkan"]:
                return self.kirim(200, akun.hubungkan())
            if parts == ["kanal", "lokal"]:  # channel tanpa YouTube (perubahan pemilik)
                return self.kirim(200, akun.buat_kanal_lokal(str(body.get("nama", ""))))
            if parts == ["instagram", "hubungkan"]:
                return self.kirim(200, akun.hubungkan_instagram())
            if len(parts) == 3 and parts[0] == "instagram" and parts[2] == "putuskan" and parts[1].isdigit():
                return self.kirim(200, akun.putuskan_instagram(parts[1]))
            if len(parts) == 3 and parts[0] == "instagram" and parts[1] in ("kirim", "lewati") and SLUG_RE.match(parts[2]):
                return self.kirim(200, akun.instagram_aksi(parts[1], parts[2]))
            if parts == ["facebook", "hubungkan"]:
                return self.kirim(200, akun.hubungkan_facebook())
            if len(parts) == 3 and parts[0] == "facebook" and parts[2] == "putuskan" and parts[1].isdigit():
                return self.kirim(200, akun.putuskan_facebook(parts[1]))
            if len(parts) == 3 and parts[0] == "facebook" and parts[1] in ("kirim", "lewati") and SLUG_RE.match(parts[2]):
                return self.kirim(200, akun.facebook_aksi(parts[1], parts[2]))
            if len(parts) == 3 and parts[0] == "kanal" and parts[2] == "putuskan":
                return self.kirim(200, akun.putuskan_kanal(parts[1]))
            if len(parts) == 3 and parts[0] == "kanal" and parts[2] == "utama":
                return self.kirim(200, akun.jadikan_utama(parts[1]))
            if len(parts) == 3 and parts[0] == "kanal" and parts[2] == "profil":
                return self.kirim(200, akun.ubah_profil(parts[1], body.get("perubahan")))
            if len(parts) == 3 and parts[0] == "kanal" and parts[2] == "riset-jam":
                return self.kirim(200, akun.riset_jam(parts[1]))
            if len(parts) == 2 and parts[0] == "kunci":
                return self.kirim(200, akun.simpan_kunci(parts[1], body))
            if len(parts) == 3 and parts[0] == "kunci" and parts[2] == "uji":
                return self.kirim(200, akun.uji_kunci(parts[1]))
            if len(parts) == 3 and parts[0] == "kunci" and parts[2] == "hapus":
                return self.kirim(200, akun.hapus_kunci(parts[1]))
            return self.kirim(404, {"error": "tidak ditemukan"})
        except ValueError as e:
            return self.kirim(400, {"error": str(e)})
        except Exception as e:
            return self.kirim(500, {"error": str(e)[:300]})


if __name__ == "__main__":
    try:
        akun.migrasi()
    except Exception as e:
        print(f"migrasi token YouTube gagal: {e}", flush=True)
    print(f"kantor-api di 127.0.0.1:{PORT}", flush=True)
    ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()
