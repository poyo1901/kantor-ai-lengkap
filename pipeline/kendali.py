"""kendali.py — kendali produksi dari panel (dan Raka): status langsung, Mulai/Lanjutkan, Hentikan, Ulang dari tahap X.

Penanda kerja: setiap produksi yang berjalan menulis ~/kantor-output/<slug>/status.json {pid, tahap, siapa, mulai,
diperbarui, log} lewat `mulai_kerja(slug)` + `tahap(nama_karyawan)` (dipanggil dari working() di produksi.py, slot.py,
turunan.py). Penanda dihapus saat proses selesai. Panel membaca penanda + hasil tahap untuk status per channel hari ini.

Semua aksi memakai jalur yang sudah teruji: harian.py (channel utama, lanjut dari tahap terakhir), produksi.py
--dari-naskah/--dari-suara/--resume, slot.py (channel lain), turunan.py (versi bahasa lain).
"""
from __future__ import annotations

import atexit
import datetime as dt
import json
import os
import subprocess
import sys
from pathlib import Path

import konfigurasi as konf  # noqa: E402
import sistem  # noqa: E402

HOME = konf.DATA
OUT = konf.OUTPUT
TEAM = konf.TIM
PIPE = Path(__file__).resolve().parent
PY = konf.PYTHON
TAHAP_KARYAWAN = {"dimas": "riset", "sekar": "naskah", "bayu": "suara", "nadia": "animasi", "laras": "qc", "yoga": "paket", "raka": None}
NAMA_TAHAP = {"riset": "Riset", "naskah": "Naskah", "suara": "Suara", "animasi": "Animasi", "qc": "QC", "paket": "Paket"}
_slug: str | None = None


# ------------------------------------------------------------------ penanda kerja (ditulis proses produksi)
def _status_file(slug: str) -> Path:
    return OUT / slug / "status.json"


def mulai_kerja(slug: str, log: str | None = None) -> None:
    """Dipanggil proses produksi saat mulai mengerjakan slug ini."""
    global _slug
    _slug = slug
    f = _status_file(slug)
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps({"pid": os.getpid(), "tahap": None, "siapa": None, "mulai": dt.datetime.now().isoformat(timespec="seconds"),
                             "diperbarui": dt.datetime.now().isoformat(timespec="seconds"), "log": log}, ensure_ascii=False))
    atexit.register(selesai_kerja, slug)


def _catat_alur(slug: str, baru: str | None) -> None:
    """Tutup tahap yang sedang terbuka lalu buka tahap baru (None = tutup saja). Disimpan permanen di <slug>/alur.json."""
    f = OUT / slug / "alur.json"
    try:
        d = json.loads(f.read_text(encoding="utf-8"))
    except Exception:
        d = {"tahap": []}
    now = dt.datetime.now().isoformat(timespec="seconds")
    for x in d["tahap"]:
        x.setdefault("selesai", now)
    if baru:
        d["tahap"].append({"tahap": baru, "mulai": now})
    try:
        f.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    except OSError:
        pass


def tahap(nama: str, keterangan: str = "") -> None:
    """Catat tahap yang sedang dikerjakan (dari working(nama, status))."""
    if not _slug:
        return
    f = _status_file(_slug)
    try:
        d = json.loads(f.read_text(encoding="utf-8"))
    except Exception:
        return
    t = TAHAP_KARYAWAN.get(nama.lower())
    if t:
        if t != d.get("tahap"):
            _catat_alur(_slug, t)
        d["tahap"] = t
    d.update(siapa=nama.title(), keterangan=keterangan[:120], diperbarui=dt.datetime.now().isoformat(timespec="seconds"))
    f.write_text(json.dumps(d, ensure_ascii=False))


def selesai_kerja(slug: str) -> None:
    f = _status_file(slug)
    try:
        if json.loads(f.read_text(encoding="utf-8")).get("pid") == os.getpid():
            f.unlink()
            _catat_alur(slug, None)
    except Exception:
        pass


# ------------------------------------------------------------------ status (dibaca panel)
def _hidup(pid: int) -> bool:
    return sistem.hidup(pid)


def _proses() -> list[tuple[int, str]]:
    """(pid, perintah) semua proses pipeline kantor yang sedang berjalan."""
    return sistem.cari_proses("harian.py", "produksi.py", "slot.py", "turunan.py", "studio.py")


def kerja_berjalan(slug: str) -> dict | None:
    f = _status_file(slug)
    try:
        d = json.loads(f.read_text(encoding="utf-8"))
    except Exception:
        return None
    if not _hidup(int(d.get("pid", 0))):
        f.unlink(missing_ok=True)
        return None
    return d


def proses_kanal(prof: dict, utama: str | None) -> list[tuple[int, str]]:
    """Proses yang sedang bekerja/menunggu untuk channel ini (mis. harian.py menunggu kuota)."""
    import kanal
    kd = kanal.kode(prof)
    hasil = []
    for pid, args in _proses():
        if prof["id"] == utama and ("harian.py" in args or ("produksi.py" in args)):
            hasil.append((pid, args))
        elif prof["jenis"] == "turunan" and "turunan.py" in args and prof["id"] in args:
            hasil.append((pid, args))
        elif "slot.py" in args and (kd in args or prof["nama"].lower() in args.lower() or "--kanal" not in args):
            hasil.append((pid, args))
    return hasil


# ------------------------------------------------------------------ aksi
def _jurnal(teks: str) -> None:
    try:
        sys.path.insert(0, str(konf.KODE_CHAT))
        import importlib
        importlib.import_module("kantor_chat").jurnal("Raka", teks)
    except Exception:
        pass


def _kantor(*args: str) -> str:
    r = subprocess.run([*sistem.kantor_cli(), *args], capture_output=True, text=True, timeout=60)
    teks = (r.stdout or r.stderr).strip()
    if r.returncode != 0:
        raise ValueError(teks[-300:] or "perintah gagal")
    return teks[-300:]


def _wajib_lisensi() -> None:
    import lisensi
    try:
        lisensi.wajib("produksi")
    except lisensi.TidakAktif as e:
        raise ValueError(str(e)) from e


def mulai(prof: dict, utama: str | None, slug_induk: str | None = None) -> str:
    """Mulai / lanjutkan produksi channel ini hari ini dari tahap terakhir."""
    _wajib_lisensi()
    import kanal
    if prof["id"] == utama:
        teks = _kantor("lanjutkan")
    elif prof["jenis"] == "turunan":
        induk = kanal.baca(prof["induk"])
        if induk["id"] == utama:
            if not slug_induk:
                raise ValueError("video induk hari ini belum ada — jalankan channel induk dulu")
            teks = _kantor("turunan", slug_induk, prof["id"])
        else:
            teks = _kantor("slot", kanal.kode(induk))  # slot channel induk melanjutkan ke versi bahasa lain
    else:
        teks = _kantor("slot", kanal.kode(prof))
    _jurnal(f"(panel web) Bos menjalankan/melanjutkan produksi {prof['nama']}")
    return teks


def hentikan(prof: dict, utama: str | None) -> str:
    """Hentikan pekerjaan channel ini sekarang (bisa dilanjutkan nanti dari tahap terakhir)."""
    proses = proses_kanal(prof, utama)
    if not proses:
        raise ValueError("tidak ada proses yang berjalan untuk channel ini")
    for unit in ("kantor-harian.service", "kantor-slot.service"):  # dijalankan timer → hentikan layanannya
        aktif = sistem.status_layanan(unit) == "active"
        if aktif and ((unit.startswith("kantor-harian") and prof["id"] == utama) or (unit.startswith("kantor-slot") and prof["id"] != utama)):
            sistem.hentikan_layanan(unit)
    for pid, _ in proses_kanal(prof, utama):  # sisa (dijalankan dari perintah/panel) — hentikan seluruh grup prosesnya
        sistem.hentikan_proses(pid)
    lock = OUT / ".produksi.lock"
    try:
        if not _hidup(int(lock.read_text())):
            lock.unlink()
    except Exception:
        pass
    _jurnal(f"(panel web) Bos MENGHENTIKAN produksi {prof['nama']} — bisa dilanjutkan dari tahap terakhir")
    return f"Produksi {prof['nama']} dihentikan. Tekan Lanjutkan untuk meneruskan dari tahap terakhir."


ULANG = ("naskah", "suara", "animasi", "qc")


def ulang(prof: dict, utama: str | None, slug: str, dari: str) -> str:
    """Ulang dari tahap tertentu: hasil tahap itu & sesudahnya dibuang, lalu produksi dilanjutkan."""
    _wajib_lisensi()
    if dari not in ULANG:
        raise ValueError(f"tahap harus salah satu: {', '.join(ULANG)}")
    d = OUT / slug
    if (d / "youtube.json").is_file() or (d / "keputusan.json").is_file():
        raise ValueError("video ini sudah diputuskan/diunggah — pakai Revisi, bukan ulang")
    if kerja_berjalan(slug) or proses_kanal(prof, utama):
        raise ValueError("produksi channel ini sedang berjalan — hentikan dulu")
    if prof["id"] == utama:  # channel utama: jalur produksi.py yang sudah ada
        mode = {"naskah": "--dari-naskah", "suara": "--dari-suara", "animasi": "--dari-suara", "qc": "--resume"}[dari]
        log = OUT / f"ulang-{slug}.log"
        sistem.jalankan_latar([PY, "-u", str(PIPE / "produksi.py"), mode, slug], PIPE, log)
    else:  # channel lain & versi bahasa lain: buang hasil mulai tahap itu, lalu lanjutkan (langkah lain dipakai ulang)
        buang = {"naskah": ["naskah", "suara", "animasi", "qc", "paket"], "suara": ["suara", "animasi", "qc", "paket"],
                 "animasi": ["animasi", "qc", "paket"], "qc": ["qc", "paket"]}[dari]
        sb = TEAM / "sekar/catatan/naskah"
        for t in buang:
            if t == "naskah":
                for f in [sb / f"{slug}.storyboard.json", *sb.glob(f"{slug.rsplit('-', 1)[0]}.*.storyboard.json")] if prof["jenis"] == "turunan" \
                        else [sb / f"{slug}.storyboard.json"]:
                    f.unlink(missing_ok=True)
            if t == "suara":
                for n in ("narasi.wav", "narasi.mp3", "naskah.sha", "words.json", "audio-report.json"):
                    (d / n).unlink(missing_ok=True)
            if t == "animasi":
                (d / "video.mp4").unlink(missing_ok=True)
            if t == "qc":
                (TEAM / "laras/catatan/qa" / f"{slug}.md").unlink(missing_ok=True)
            if t == "paket":
                (d / "publikasi.json").unlink(missing_ok=True)
        mulai(prof, utama, slug_induk=slug.rsplit("-", 1)[0] if prof["jenis"] == "turunan" else None)
    _jurnal(f"(panel web) Bos meminta {prof['nama']} ({slug}) diulang dari tahap {NAMA_TAHAP.get(dari, dari)}")
    return f"{prof['nama']}: diulang dari tahap {NAMA_TAHAP.get(dari, dari)}."
