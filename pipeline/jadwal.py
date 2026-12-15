"""jadwal.py — perubahan jadwal oleh Bos (panel web / Raka): ganti topik, lewati hari, tukar dua tanggal.

Rencana mingguan tetap ditulis tim (file markdown). Perubahan Bos disimpan terpisah di
`raka/catatan/rencana/perubahan.json` dan SELALU menang atas rencana: dibaca kalender panel, produksi harian channel
utama (harian.py/produksi.py), slot produksi channel lain (slot.py). Versi bahasa lain (turunan) mengikuti induknya.

Bentuk data: {"<channel_id>": {"YYYY-MM-DD": {"aksi": "ganti"|"lewati", "judul", "topik", "catatan", "oleh", "waktu"}}}
"""
from __future__ import annotations

import datetime as dt
import json
import re
from pathlib import Path

import konfigurasi as konf  # noqa: E402

HOME = konf.DATA
FILE = konf.TIM / "raka/catatan/rencana/perubahan.json"

# ---------------------------------------------------------------- tanggal di file rencana (raka/catatan/rencana/**/jadwal-*.md)
# Tim menulis kolom Tanggal sebagai "30/10" atau "2026-10-30" — keduanya harus terbaca kalender panel, slot, & rencana.
_TGL = r"(?:(\d{4})-(\d{1,2})-(\d{1,2})|(\d{1,2})/(\d{1,2})(?:/(\d{4}))?)(?![\d/-])"
_TGL_SEL = re.compile(r"(?<![\d/-])" + _TGL)              # di mana pun dalam sel kolom Tanggal ("Selasa, 27/10")


def tanggal_berkas(f: Path) -> dt.date | None:
    """jadwal-2026-10-30.md → 2026-10-30 (tanggal mulai rencana)."""
    try:
        return dt.date.fromisoformat(f.stem.replace("jadwal-", "")[:10])
    except ValueError:
        return None


def _jadi_tanggal(m: re.Match, mulai: dt.date) -> dt.date | None:
    try:
        if m.group(1):
            return dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        if m.group(6):  # "30/10/2026"
            return dt.date(int(m.group(6)), int(m.group(5)), int(m.group(4)))
        t = dt.date(mulai.year, int(m.group(5)), int(m.group(4)))
        return t.replace(year=t.year + 1) if (mulai - t).days > 180 else t  # rencana akhir Desember berisi "02/01"
    except ValueError:
        return None


def tanggal_rencana(isi: str, mulai: dt.date) -> dt.date | None:
    """Isi sel kolom Tanggal ("30/10", "2026-10-30") → tanggal; `mulai` = tanggal_berkas() untuk tahun format DD/MM."""
    m = _TGL_SEL.search(isi or "")
    return _jadi_tanggal(m, mulai) if m else None


def tanggal_di_tabel(teks: str, mulai: dt.date) -> list[dt.date]:
    """Semua tanggal di kolom Tanggal tabel-tabel markdown rencana (kolom lain seperti hook/topik tidak dibaca)."""
    hasil, kolom = [], None
    for baris in teks.splitlines():
        if not baris.lstrip().startswith("|"):
            kolom = None  # tabel berakhir → baris tabel berikutnya dianggap kepala baru
            continue
        sel = [c.strip() for c in baris.strip().strip("|").split("|")]
        if all(set(c) <= set("-: ") for c in sel):
            continue
        if kolom is None:
            kolom = next((i for i, c in enumerate(sel) if c.lower().startswith("tanggal")), -1)
            continue
        if 0 <= kolom < len(sel) and (t := tanggal_rencana(sel[kolom], mulai)):
            hasil.append(t)
    return hasil


def _baca() -> dict:
    try:
        return json.loads(FILE.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _tulis(data: dict) -> None:
    FILE.parent.mkdir(parents=True, exist_ok=True)
    tmp = FILE.with_suffix(".baru")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(FILE)


def _jurnal(teks: str) -> None:
    try:
        import importlib
        import sys
        sys.path.insert(0, str(konf.KODE_CHAT))
        importlib.import_module("kantor_chat").jurnal("Raka", teks)
    except Exception:
        pass


def ambil(kid: str, tgl: str | dt.date) -> dict | None:
    """Perubahan untuk channel & tanggal itu (None bila tidak ada)."""
    return _baca().get(kid, {}).get(str(tgl))


def semua() -> dict:
    return _baca()


def ubah(kid: str, tgl: str, aksi: str, oleh: str, judul: str = "", topik: str = "", catatan: str = "",
         nama_kanal: str = "") -> dict:
    if aksi not in ("ganti", "lewati"):
        raise ValueError("aksi harus 'ganti' atau 'lewati'")
    d = dt.date.fromisoformat(tgl)
    if d < dt.date.today():
        raise ValueError("tanggal sudah lewat")
    if aksi == "ganti" and not (judul.strip() or topik.strip()):
        raise ValueError("isi judul atau topik pengganti")
    data = _baca()
    isi = {"aksi": aksi, "judul": judul.strip()[:120], "topik": topik.strip()[:300], "catatan": catatan.strip()[:500],
           "oleh": oleh, "waktu": dt.datetime.now().isoformat(timespec="seconds")}
    data.setdefault(kid, {})[tgl] = isi
    _tulis(data)
    _jurnal(f"Jadwal {nama_kanal or kid} {tgl} diubah oleh {oleh}: "
            + ("DILEWATI (tidak ada produksi)" if aksi == "lewati" else f"topik diganti → {judul or topik}")
            + (f" — {catatan}" if catatan else ""))
    return isi


def tukar(kid: str, tgl_a: str, tgl_b: str, rencana_a: dict, rencana_b: dict, oleh: str, nama_kanal: str = "") -> None:
    """Tukar isi dua tanggal (rencana_x = {"judul","topik"} hasil rencana/perubahan saat ini)."""
    for tgl, isi in ((tgl_a, rencana_b), (tgl_b, rencana_a)):
        if isi.get("judul") or isi.get("topik"):
            ubah(kid, tgl, "ganti", oleh, isi.get("judul", ""), isi.get("topik", ""), f"ditukar dari {tgl_b if tgl == tgl_a else tgl_a}",
                 nama_kanal)
        else:
            ubah(kid, tgl, "lewati", oleh, catatan="ditukar (tanggal kosong)", nama_kanal=nama_kanal)


def batal(kid: str, tgl: str, oleh: str, nama_kanal: str = "") -> bool:
    data = _baca()
    if data.get(kid, {}).pop(tgl, None) is None:
        return False
    _tulis(data)
    _jurnal(f"Perubahan jadwal {nama_kanal or kid} {tgl} dibatalkan oleh {oleh} — kembali ke rencana tim")
    return True
