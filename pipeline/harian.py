"""harian.py — produksi harian otomatis (dijalankan timer systemd jam 05.00 WIB, atau manual).

Menjalankan produksi kartun hari ini sesuai jadwal mingguan. Bila gagal karena LIMIT (kuota Claude Pro), menunggu sampai
kuota reset lalu MELANJUTKAN dari tahap terakhir yang sudah selesai (bukan mengulang dari awal):
  riset ada → --dari-naskah · naskah valid → --dari-suara · video ada → --resume (QC)
Batas waktu 15.30 WIB (paket harus sempat disetujui Bos sebelum tayang 17.00): lewat dari itu → Raka melapor, video
digeser ke jadwal berikutnya.

Jalankan: ~/kantor-tools/.venv/bin/python ~/kantor-pipeline/harian.py
"""
from __future__ import annotations

import datetime as dt
import json
import re
import subprocess
import sys
import time
from pathlib import Path

import konfigurasi as konf  # noqa: E402

import discord_out as dc

HOME = konf.DATA
PIPE = Path(__file__).resolve().parent
PY = Path(konf.PYTHON)
OUTPUT = konf.OUTPUT
TEAM = konf.TIM
BATAS = dt.time(15, 30)
RETRY_DEFAULT = 30 * 60
MAX_PERCOBAAN = 8
from kuota import LIMIT_RE  # noqa: E402  (deteksi limit yang sama dengan karyawan)


def log(msg: str) -> None:
    print(f"[{dt.datetime.now():%H:%M:%S}] {msg}", flush=True)


def label_hari_ini() -> str:
    return f"Produksi {dt.date.today().isoformat()}"


def slug_hari_ini() -> str | None:
    """Folder produksi hari ini (run.json dengan label hari ini)."""
    for d in sorted(OUTPUT.glob(f"{dt.date.today().isoformat()}-*"), key=lambda p: p.stat().st_mtime, reverse=True):
        meta = d / "run.json"
        if meta.is_file() and json.loads(meta.read_text()).get("label") == label_hari_ini():
            return d.name
    return None


def langkah_berikut(slug: str | None) -> list[str]:
    """Argumen produksi.py untuk melanjutkan dari tahap terakhir yang selesai."""
    if not slug:
        return ["--kartun", label_hari_ini()]
    out = OUTPUT / slug
    sb = TEAM / "sekar/catatan/naskah" / f"{slug}.storyboard.json"
    if (out / "video.mp4").is_file() and (PIPE / "remotion/src/cartoon/episodes" / f"{slug}.tsx").is_file():
        return ["--resume", slug]
    if sb.is_file():
        try:
            if json.loads(sb.read_text(encoding="utf-8")).get("scenes"):
                return ["--dari-suara", slug]
        except json.JSONDecodeError:
            pass
    return ["--dari-naskah", slug]


def selesai(slug: str | None) -> bool:
    return bool(slug) and (OUTPUT / slug / "publikasi.json").is_file()


def tunggu_reset(teks: str) -> int:
    """Detik sampai kuota reset (dari pesan 'resets 11pm'), minimal 5 menit; default 30 menit."""
    m = re.search(r"resets?\s+(?:at\s+)?(\d{1,2})(?::(\d\d))?\s*(am|pm)", teks, re.I)
    if not m:
        return RETRY_DEFAULT
    h, mi, ap = int(m.group(1)) % 12, int(m.group(2) or 0), m.group(3).lower()
    h += 12 if ap == "pm" else 0
    now = dt.datetime.now()
    t = now.replace(hour=h, minute=mi, second=0, microsecond=0)
    if t <= now:
        t += dt.timedelta(days=1)
    return max(300, int((t - now).total_seconds()) + 300)


def jalankan(args: list[str], logfile: Path) -> tuple[int, str]:
    with logfile.open("a", encoding="utf-8") as lf:
        lf.write(f"\n===== {dt.datetime.now():%H:%M} produksi.py {' '.join(args)} =====\n")
        lf.flush()
        p = subprocess.run([str(PY), "-u", str(PIPE / "produksi.py"), *args], cwd=PIPE, stdout=lf, stderr=subprocess.STDOUT)
    teks = logfile.read_text(encoding="utf-8", errors="replace")
    return p.returncode, teks[-4000:]


def buat_turunan(slug: str | None, logfile: Path) -> None:
    """Setelah video induk selesai: versi bahasa lain untuk channel turunan yang aktif hari ini (Profil Channel)."""
    if not slug:
        return
    log(f"Cek channel turunan untuk {slug}")
    with logfile.open("a", encoding="utf-8") as lf:
        subprocess.run([sys.executable, "-u", str(Path(__file__).with_name("turunan.py")), "--otomatis", slug],
                       cwd=Path(__file__).parent, stdout=lf, stderr=subprocess.STDOUT)


def main() -> int:
    logfile = OUTPUT / f"harian-{dt.date.today().isoformat()}.log"
    import lisensi
    try:
        lisensi.wajib("produksi harian")
    except lisensi.TidakAktif as e:
        print(e, flush=True)
        return 4
    try:  # channel utama sudah pindah ke teater serial → diproduksi slot.py/teater.py, bukan di sini
        import kanal as _k
        if _k._utama() and (_k.baca(_k._utama()).get("teater") or {}).get("aktif"):
            log("Channel utama memakai teater serial — produksi harian lama dilewati (lihat slot/teater).")
            return 0
    except Exception:
        pass
    try:  # Bos melewati hari ini di kalender panel → tidak ada produksi channel utama (turunannya ikut)
        import jadwal
        import kanal
        lewati = (jadwal.ambil(kanal._utama() or "", dt.date.today()) or {}).get("aksi") == "lewati"
    except Exception:
        lewati = False
    if lewati and not slug_hari_ini():
        log("Hari ini DILEWATI oleh Bos (kalender) — tidak ada produksi.")
        return 0
    for percobaan in range(1, MAX_PERCOBAAN + 1):
        slug = slug_hari_ini()
        if selesai(slug):
            log(f"Produksi hari ini sudah selesai ({slug}).")
            buat_turunan(slug, logfile)
            return 0
        if dt.datetime.now().time() > BATAS:
            dc.say("raka", f"{konf.SAPAAN}, produksi hari ini belum selesai sampai batas {BATAS:%H.%M} (kuota/kendala). "
                           f"Video hari ini kugeser ke jadwal berikutnya ya 🙏")
            log("Lewat batas waktu — berhenti.")
            return 1
        args = langkah_berikut(slug)
        log(f"Percobaan {percobaan}: produksi.py {' '.join(args)}")
        code, tail = jalankan(args, logfile)
        if code == 0 or selesai(slug_hari_ini()):
            log("SELESAI")
            buat_turunan(slug_hari_ini(), logfile)
            return 0
        if code == 2:  # produksi lain masih berjalan (kunci)
            log("Produksi lain sedang berjalan — coba lagi 10 menit lagi.")
            time.sleep(600)
            continue
        if LIMIT_RE.search(tail.splitlines()[-1] if tail.strip() else "") or LIMIT_RE.search(tail[-1500:]):
            detik = tunggu_reset(tail)
            lanjut = dt.datetime.now() + dt.timedelta(seconds=detik)
            if lanjut.time() > BATAS and lanjut.date() == dt.date.today() or lanjut.date() > dt.date.today():
                dc.say("raka", f"{konf.SAPAAN}, kuota Claude habis dan baru pulih sekitar {lanjut:%H.%M} — lewat batas "
                               f"{BATAS:%H.%M}. Produksi hari ini kugeser ke jadwal berikutnya 🙏")
                return 1
            dc.say("raka", f"Bos, kuota Claude sedang habis. Produksi hari ini kujeda dan otomatis kulanjutkan dari tahap "
                           f"terakhir sekitar jam {lanjut:%H.%M} ⏳")
            log(f"Limit — tunggu {detik // 60} menit")
            time.sleep(detik)
            continue
        log("Gagal bukan karena limit — coba ulang sekali lagi dalam 10 menit.")
        if percobaan >= 2:
            return 1
        time.sleep(600)
    return 1


if __name__ == "__main__":
    sys.exit(main())
