"""kuota.py — tunggu kuota Claude Pro pulih lalu LANJUTKAN langkah yang sama (bukan mengulang tahap).

Dipakai setiap pemanggilan karyawan (produksi, turunan, studio, rencana, tugas, rapat): bila balasan claude berisi
"You've hit your session limit · resets 5:20am", proses diam sampai jam reset (+5 menit), memberi tahu Bos sekali di
Discord & jurnal, lalu menjalankan ulang langkah itu saja. Batas mingguan (reset > 6 jam lagi) tidak ditunggu di sini —
dilaporkan sebagai galat agar Raka/pengatur harian yang memutuskan.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import subprocess
import time
from pathlib import Path

LIMIT_RE = re.compile(r"hit your (?:session |weekly |usage )?limit|usage limit|rate.?limit|quota|kuota|resets?\s+\d", re.I)
RESET_RE = re.compile(r"resets?\s+(?:at\s+)?(\d{1,2})(?::(\d\d))?\s*(am|pm)", re.I)
DEFAULT_DETIK = 30 * 60
CEK_TIAP = 10 * 60      # cek kuota pulih lebih cepat (reset gratis) tiap 10 menit
MODEL_CEK = "claude-haiku-5-5"
MAKS_TUNGGU = 6 * 3600   # jendela kuota 5 jam; lebih lama = batas mingguan → jangan diam berjam-jam


def adalah_limit(teks: str) -> bool:
    return bool(LIMIT_RE.search(teks or ""))


def detik_tunggu(teks: str) -> int:
    """Detik sampai kuota reset (dari pesan 'resets 5:20am'), +5 menit cadangan, minimal 5 menit."""
    m = RESET_RE.search(teks or "")
    if not m:
        return DEFAULT_DETIK
    h, mi, ap = int(m.group(1)) % 12, int(m.group(2) or 0), m.group(3).lower()
    h += 12 if ap == "pm" else 0
    now = dt.datetime.now()
    t = now.replace(hour=h, minute=mi, second=0, microsecond=0)
    if t <= now:
        if now - t < dt.timedelta(hours=2):  # jam reset baru saja lewat → kuota mestinya sudah pulih
            return 300
        t += dt.timedelta(days=1)
    return max(300, int((t - now).total_seconds()) + 300)


def tunggu(teks: str, siapa: str, log=print, kabari=None) -> bool:
    """Tunggu sampai kuota pulih. Kembalikan False bila terlalu lama (batas mingguan) — pemanggil melapor galat."""
    detik = detik_tunggu(teks)
    if detik > MAKS_TUNGGU:
        return False
    lanjut = dt.datetime.now() + dt.timedelta(seconds=detik)
    try:
        import pemakaian
        pemakaian.catat("limit", siapa=siapa, reset=lanjut.isoformat(timespec="minutes"), pesan=teks[:160])
    except Exception:
        pass
    log(f"   ⏳ kuota Claude habis ({siapa}) — tunggu {detik // 60} menit, lanjut ±{lanjut:%H.%M} dari langkah yang sama")
    if kabari:
        try:
            kabari(f"Bos, kuota Claude habis saat {siapa} bekerja. Pekerjaan kujeda dan OTOMATIS kulanjutkan dari langkah "
                   f"yang sama sekitar jam {lanjut:%H.%M} ⏳ (tidak mengulang dari awal).")
        except Exception:
            pass
    penanda = _penanda()
    try:
        penanda.write_text(json.dumps({"pid": os.getpid(), "siapa": siapa, "reset": lanjut.isoformat(timespec="minutes"),
                                       "sejak": dt.datetime.now().isoformat(timespec="seconds")}), encoding="utf-8")
    except OSError:
        pass
    try:
        # Bos 2026-11-24: kuota bisa pulih LEBIH CEPAT (reset gratis dari Claude) → cek tiap 10 menit dengan panggilan kecil
        akhir = time.time() + detik
        while time.time() < akhir:
            time.sleep(min(CEK_TIAP, max(1, akhir - time.time())))
            if time.time() < akhir and sudah_pulih():
                log(f"   ✅ kuota Claude pulih lebih cepat — {siapa} lanjut sekarang")
                break
    finally:
        penanda.unlink(missing_ok=True)
    return True


def _penanda() -> Path:
    import konfigurasi as konf
    return Path(konf.OUTPUT) / f"menunggu-kuota-{os.getpid()}.json"


def sudah_pulih() -> bool:
    """Panggilan Claude sekecil mungkin: berhasil & bukan pesan limit = kuota sudah bisa dipakai lagi."""
    try:
        import konfigurasi as konf
        r = subprocess.run([konf.CLAUDE_BIN, "-p", "jawab satu kata: ok", "--model", MODEL_CEK], capture_output=True, text=True,
                           timeout=120, cwd=str(Path.home()))
        keluar = (r.stdout or "") + (r.stderr or "")
        return r.returncode == 0 and not adalah_limit(keluar) and bool(r.stdout.strip())
    except Exception:
        return False


def sedang_menunggu() -> dict | None:
    """Proses yang SEDANG menunggu kuota (untuk panel). None = tidak ada yang tertahan."""
    import konfigurasi as konf
    for f in sorted(Path(konf.OUTPUT).glob("menunggu-kuota-*.json")):
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
        except Exception:
            continue
        if Path(f"/proc/{d.get('pid')}").exists():
            return d
        f.unlink(missing_ok=True)   # proses sudah mati → penanda basi
    return None
