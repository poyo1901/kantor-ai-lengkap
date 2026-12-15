"""pembaruan.py — pembaruan otomatis Kantor AI (edisi PC).

1. periksa(): tanya server lisensi "versi terbaru?" (dengan token lisensi — pembaruan hanya untuk lisensi aktif).
   Manifest {versi, berkas, sha256, ukuran, catatan} DITANDATANGANI Ed25519 dengan kunci yang sama dengan lisensi →
   manifest palsu/diubah ditolak.
2. unduh(): unduh paket aplikasi, cocokkan sha256 dengan manifest, ekstrak ke <instalasi>/pembaruan/<versi>/ lalu tulis
   penanda pembaruan/SIAP. Data pemakai (folder data, kunci, video) tidak pernah disentuh.
3. Penerapan dilakukan PELUNCUR (mulai.pyw, di luar folder app) saat kantor dinyalakan ulang: app → app.lama,
   pembaruan → app. Bila versi baru tidak sempat sehat (supervisor menulis app/.sehat setelah 2 menit), peluncur
   mengembalikan app.lama otomatis.

Supervisor memanggil pemeriksaan sekali sehari dan menerapkan pembaruan saat tidak ada produksi berjalan.
"""
from __future__ import annotations

import base64
import hashlib
import json
import shutil
import time
import urllib.request
import zipfile
from pathlib import Path

import konfigurasi as konf
import lisensi

APP = konf.KODE.parent                       # <instalasi>/app
INSTALASI = APP.parent
FOLDER = INSTALASI / "pembaruan"
SIAP = FOLDER / "SIAP"                        # isi: versi yang siap diterapkan
SEHAT = APP / ".sehat"


def versi_sekarang() -> str:
    try:
        return (APP / "VERSI").read_text(encoding="utf-8").strip()
    except OSError:
        return "0.0.0"


def _angka(v: str) -> tuple:
    return tuple(int(x) if x.isdigit() else 0 for x in str(v).split("."))


def _token() -> str:
    d = lisensi._baca()
    return d.get("token") or ""


def _verifikasi_manifest(m: dict) -> bool:
    from cryptography.exceptions import InvalidSignature
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    isi = {k: m[k] for k in ("versi", "berkas", "sha256", "ukuran", "catatan") if k in m}
    data = json.dumps(isi, separators=(",", ":"), sort_keys=True).encode()
    try:
        Ed25519PublicKey.from_public_bytes(base64.b64decode(lisensi.KUNCI_PUBLIK)).verify(lisensi._b64d(m.get("tanda", "")), data)
        return True
    except (InvalidSignature, ValueError):
        return False


def _minta(jalur: str, timeout: int = 20):
    req = urllib.request.Request(lisensi.SERVER + jalur, headers={"X-Kantor-Token": _token(), "User-Agent": f"KantorAI/{versi_sekarang()}"})
    return urllib.request.urlopen(req, timeout=timeout)


def periksa() -> dict:
    """{ada: bool, versi, catatan, ukuran} — ada=True bila versi server lebih baru & manifest sah."""
    if not lisensi.status()["aktif"]:
        return {"ada": False, "alasan": "lisensi tidak aktif"}
    with _minta("/versi") as r:
        m = json.loads(r.read())
    if not _verifikasi_manifest(m):
        return {"ada": False, "alasan": "manifest pembaruan tidak sah — diabaikan"}
    baru = _angka(m["versi"]) > _angka(versi_sekarang())
    return {"ada": baru, "versi": m["versi"], "catatan": m.get("catatan", ""), "ukuran": m.get("ukuran"), "_m": m}


def unduh(info: dict | None = None, log=print) -> str | None:
    """Unduh & siapkan pembaruan. Kembalikan versi yang siap, atau None bila tidak ada."""
    info = info or periksa()
    if not info.get("ada"):
        return None
    m = info["_m"]
    if SIAP.is_file() and SIAP.read_text().strip() == m["versi"]:
        return m["versi"]
    FOLDER.mkdir(parents=True, exist_ok=True)
    zip_path = FOLDER / f"app-{m['versi']}.zip"
    h = hashlib.sha256()
    with _minta(f"/unduh/{m['berkas']}", timeout=120) as r, zip_path.open("wb") as f:
        while blok := r.read(1 << 20):
            h.update(blok)
            f.write(blok)
    if h.hexdigest() != m["sha256"]:
        zip_path.unlink(missing_ok=True)
        raise RuntimeError("paket pembaruan rusak (sha256 tidak cocok) — dibuang")
    tujuan = FOLDER / m["versi"]
    shutil.rmtree(tujuan, ignore_errors=True)
    with zipfile.ZipFile(zip_path) as z:
        for n in z.namelist():  # cegah zip-slip
            if n.startswith(("/", "\\")) or ".." in Path(n).parts:
                raise RuntimeError(f"paket pembaruan berisi jalur tidak aman: {n}")
        z.extractall(tujuan)
    zip_path.unlink(missing_ok=True)
    if not (tujuan / "pipeline" / "supervisor.py").is_file() and not any(tujuan.glob("pipeline/supervisor*")):
        raise RuntimeError("paket pembaruan tidak lengkap")
    (tujuan / "VERSI").write_text(m["versi"], encoding="utf-8")
    SIAP.write_text(m["versi"], encoding="utf-8")
    log(f"pembaruan {m['versi']} siap diterapkan saat kantor dinyalakan ulang")
    return m["versi"]


def tandai_sehat() -> None:
    SEHAT.write_text(str(int(time.time())), encoding="utf-8")


if __name__ == "__main__":
    i = periksa()
    print(json.dumps({k: v for k, v in i.items() if k != "_m"} | {"versi_sekarang": versi_sekarang()}, ensure_ascii=False, indent=1))
