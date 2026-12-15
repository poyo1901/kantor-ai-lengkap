"""bukti.py — "bukti asli" untuk konsep video v3 (keputusan Bos 2026-11-21): foto/arsip nyata berlisensi aman yang tampil
saat narasi menyebut fakta, tempat, benda, atau orang nyata.

Sumber: Wikimedia Commons (memuat juga unggahan Library of Congress, NASA, museum, arsip pemerintah). HANYA lisensi yang
aman dipakai komersial di YouTube: domain publik, CC0, CC BY, CC BY-SA (BY/BY-SA → kredit otomatis di deskripsi).
NC (non-komersial), ND (tanpa turunan), "fair use", dan lisensi tak jelas DITOLAK.

Alur: Sekar menandai baris `"visual": "bukti"` + kata kunci `"cari"` → `kandidat()` mengunduh ≤ 4 kandidat per baris →
Dimas memilih yang PALING cocok (melihat gambarnya) → `bukti.json` di folder produksi. Baris tanpa bukti layak → Nadia
menggambarnya sebagai adegan tokoh (tidak ada video yang gagal karena foto tidak ketemu).

  python bukti.py cari "3M factory 1950s"          uji pencarian (tanpa unduh)
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

API = "https://commons.wikimedia.org/w/api.php"
# Kebijakan User-Agent Wikimedia: sertakan kontak → batas unduhan lebih longgar (izin Bos 2026-11-22 memakai alamat situs)
UA = "KantorAI-bukti/1.1 (https://sharealles.web.id; pengumpul foto berlisensi bebas untuk video edukasi) curl"
LISENSI_AMAN = re.compile(r"^(public domain|pd\b|pd-|cc0|cc[- ]by(-sa)?[- ]?\d|cc[- ]by(-sa)?$|no restrictions|attribution$)", re.I)
LISENSI_TOLAK = re.compile(r"\b(nc|nd|non-?commercial|no ?deriv|fair ?use|all rights reserved)\b", re.I)
EKSTENSI = (".jpg", ".jpeg", ".png", ".webp", ".tif", ".tiff")
MIN_SISI = 640


def _buka(url: str, timeout: int = 30) -> bytes:
    """GET lewat curl (Wikimedia menolak sidik TLS urllib Python dengan 403 "Too Many Reqs" dari VPS; curl diterima),
    dengan jeda sopan & coba ulang saat dibatasi."""
    galat = ""
    tunggu = [1.0, 10, 20, 40, 60]   # Wikimedia membatasi (HTTP 429) setelah beberapa unduhan beruntun → sabar
    for coba in range(len(tunggu)):
        time.sleep(tunggu[coba])
        r = subprocess.run(["curl", "-sS", "-L", "--max-time", str(timeout), "-A", UA, "-w", "\n%{http_code}", url],
                           capture_output=True, timeout=timeout + 10)
        isi, _, kode = r.stdout.rpartition(b"\n")
        if r.returncode == 0 and kode.strip() == b"200":
            return isi
        galat = f"HTTP {kode.decode(errors='ignore').strip()} {r.stderr.decode(errors='ignore')[:120]}"
        if kode.strip() not in (b"403", b"429", b"503", b"000"):
            break
    raise RuntimeError(galat)


def _get(params: dict) -> dict:
    url = API + "?" + urllib.parse.urlencode({**params, "format": "json", "formatversion": "2"})
    return json.loads(_buka(url).decode())


def _bersih(html: str | None) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", html or "")).strip()


def lisensi_aman(nama: str) -> bool:
    nama = (nama or "").strip()
    return bool(nama) and not LISENSI_TOLAK.search(nama) and bool(LISENSI_AMAN.search(nama))


def perlu_kredit(nama: str) -> bool:
    return bool(re.search(r"cc[- ]by", nama or "", re.I))


def cari(kueri: str, batas: int = 8) -> list[dict]:
    """Cari foto di Commons; kembalikan hanya yang lisensinya aman & cukup besar."""
    d = _get({"action": "query", "generator": "search", "gsrsearch": f"{kueri} filetype:bitmap", "gsrnamespace": 6,
              "gsrlimit": batas * 3, "prop": "imageinfo", "iiprop": "url|size|mime|extmetadata", "iiurlwidth": 1280})
    hasil = []
    for pg in (d.get("query") or {}).get("pages", []):
        ii = (pg.get("imageinfo") or [{}])[0]
        meta = ii.get("extmetadata") or {}
        lis = _bersih((meta.get("LicenseShortName") or {}).get("value"))
        judul = pg.get("title", "")
        if not judul.lower().endswith(EKSTENSI) or not lisensi_aman(lis):
            continue
        if min(ii.get("width", 0), ii.get("height", 0)) < MIN_SISI:
            continue
        hasil.append({
            "judul": judul, "url": ii.get("thumburl") or ii.get("url"), "halaman": ii.get("descriptionurl"),
            "lisensi": lis, "pembuat": _bersih((meta.get("Artist") or {}).get("value"))[:120] or "tidak diketahui",
            "keterangan": _bersih((meta.get("ImageDescription") or {}).get("value"))[:300],
            "tanggal": _bersih((meta.get("DateTimeOriginal") or {}).get("value"))[:40],
            "lebar": ii.get("width"), "tinggi": ii.get("height"),
        })
        if len(hasil) >= batas:
            break
    return hasil


_unduh_terakhir = 0.0
_tolak_beruntun = 0          # penolakan 429 beruntun → berhenti mengunduh sementara (produksi tidak tersendat)
_rehat_sampai = 0.0


def unduh(url: str, keluar: Path, log=None) -> bool:
    global _unduh_terakhir, _tolak_beruntun, _rehat_sampai
    keluar.parent.mkdir(parents=True, exist_ok=True)
    if keluar.is_file():
        return True
    if time.time() < _rehat_sampai:
        return False
    jeda = 3.0 - (time.time() - _unduh_terakhir)   # minimal 3 dtk antarunduhan (sopan, menghindari 429)
    if jeda > 0:
        time.sleep(jeda)
    _unduh_terakhir = time.time()
    try:
        mentah = keluar.with_suffix(".unduh")
        mentah.write_bytes(_buka(url, 60))
        # normalisasi: JPG, sisi panjang ≤ 1920 (cukup untuk 1080p + gerak zoom)
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(mentah), "-vf",
                        "scale='min(1920,iw)':-2", "-q:v", "3", str(keluar)], check=True, timeout=60)
        mentah.unlink(missing_ok=True)
        _tolak_beruntun = 0
        return keluar.is_file() and keluar.stat().st_size > 10_000
    except Exception as e:
        if log:
            log(f"   bukti: unduh gagal {keluar.name} ({str(e)[:80]})")
        if "429" in str(e):
            _tolak_beruntun += 1
            if _tolak_beruntun >= 3:
                _rehat_sampai = time.time() + 600
                _tolak_beruntun = 0
                if log:
                    log("   bukti: Wikimedia menolak 3× beruntun — unduhan dihentikan 10 menit, pakai foto yang sudah didapat")
        return False


def _kueri_bertingkat(daftar: list[str]) -> list[str]:
    """Kata kunci asli, lalu versi lebih pendek (Commons mencari SEMUA kata: kueri panjang sering kosong)."""
    hasil: list[str] = []
    for q in daftar:
        kata = q.split()
        for v in (q, " ".join(kata[:2]), " ".join(kata[:1]) if len(kata[0]) > 4 else ""):
            if v and v not in hasil:
                hasil.append(v)
    return hasil


def kandidat(n: dict, folder: Path, per_baris: int = 5, log=print) -> dict:
    """Unduh kandidat untuk tiap baris bukti (short & panjang, kunci = '<bagian>-<no baris>').
    Disimpan di folder/kandidat/<kunci>-<k>.jpg + folder/kandidat.json. Dipakai ulang bila sudah ada."""
    f = folder / "kandidat.json"
    if f.is_file():
        return json.loads(f.read_text(encoding="utf-8"))
    semua: dict[str, list[dict]] = {}
    sudah: dict[str, list[dict]] = {}  # kueri yang sama → hasil sama (Short & panjang sering menyebut hal yang sama)
    for bag in ("short", "panjang"):
        for i, x in enumerate((n.get(bag) or {}).get("baris") or []):
            if x.get("visual") != "bukti":
                continue
            kunci = f"{bag}-{i + 1:02d}"
            daftar = []
            for kueri in _kueri_bertingkat([q for q in (x.get("cari") or []) if isinstance(q, str) and q.strip()][:4])[:7]:
                try:
                    daftar += sudah[kueri] if kueri in sudah else sudah.setdefault(kueri, cari(kueri, per_baris))
                except Exception as e:
                    log(f"   bukti: cari '{kueri}' gagal ({e})")
                if len(daftar) >= per_baris:
                    break
            pilih = []
            for k, c in enumerate({c["judul"]: c for c in daftar}.values()):
                if len(pilih) >= per_baris:
                    break
                file = folder / "kandidat" / f"{kunci}-{k + 1}.jpg"
                if file.is_file() or unduh(c["url"], file, log):
                    pilih.append({**c, "file": str(file.relative_to(folder))})
            semua[kunci] = pilih
    # baris yang tetap kosong → pinjam kandidat baris lain (foto topik yang sama, ditandai cadangan → Dimas memilih "ilustrasi")
    cadangan = [dict(c, cadangan=True) for v in semua.values() for c in v]
    for kunci, v in semua.items():
        if not v and cadangan:
            semua[kunci] = cadangan[:per_baris]
            log(f"   bukti: {kunci} tanpa hasil — memakai {len(semua[kunci])} foto topik yang sama sebagai cadangan")
    folder.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(semua, ensure_ascii=False, indent=1), encoding="utf-8")
    return semua


def kredit(bukti: dict, bahasa: str = "id") -> str:
    """Baris kredit untuk deskripsi YouTube (wajib untuk CC BY / BY-SA; domain publik disebut sebagai sopan santun)."""
    baris = []
    for b in {v["judul"]: v for v in bukti.values() if v}.values():
        nama = b["judul"].removeprefix("File:").rsplit(".", 1)[0][:70]
        baris.append(f"• {nama} — {b['pembuat']} ({b['lisensi']}), {b['halaman']}")
    if not baris:
        return ""
    return ("\n\nImage credits (Wikimedia Commons):\n" if bahasa == "en" else "\n\nSumber foto (Wikimedia Commons):\n") + "\n".join(baris)


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "cari":
        for c in cari(" ".join(sys.argv[2:])):
            print(f"{c['lisensi']:<14} {c['lebar']}x{c['tinggi']}  {c['judul']}\n    {c['halaman']}")
    else:
        print(__doc__)
