"""lisensi.py — pemeriksaan lisensi Kantor AI di komputer pemakai.

Alur: Bos memasukkan kunci lisensi di panel (Lisensi) → aktivasi(kunci) mengirim kunci + SIDIK JARI komputer ke server
lisensi → server membalas token bertanda tangan Ed25519 (kunci publiknya tertanam di bawah). status() memeriksa token
OFFLINE: tanda tangan sah, sidik jari = komputer ini, belum lewat masa tenggang & masa lisensi. Token disegarkan otomatis
tiap 24 jam; tanpa internet tetap jalan sampai 3 hari. Lisensi habis/dicabut → produksi & jadwal berhenti, data aman,
panel menampilkan "Perpanjang lisensi". Disalin ke komputer lain → sidik jari beda → tidak aktif.

Pemeriksaan dipanggil di beberapa tempat (produksi, tugas tim, supervisor, kantor_api, chat) — bukan satu titik saja.
Server kita sendiri (pemegang kunci privat yang cocok dengan kunci publik ini) selalu aktif.
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import platform
import subprocess
import threading
import time
import urllib.error
import urllib.request

import konfigurasi as konf

KUNCI_PUBLIK = "ZR13t5t8bMH20wo34XmGNzDgq8Up6tqjq5Sck6qXkPk="
SERVER = str(konf.nilai("lisensi.server", "https://office.sharealles.web.id/lisensi")).rstrip("/")  # izin-edisi: server lisensi
BERKAS = konf.rahasia("lisensi") / "lisensi.json"
SEGARKAN_SETIAP = 24 * 3600
try:
    VERSI = (konf.KODE.parent / "VERSI").read_text(encoding="utf-8").strip()
except OSError:
    VERSI = "0.0.0"
_cache: dict = {}
_kunci = threading.Lock()


class TidakAktif(RuntimeError):
    """Lisensi tidak aktif — pekerjaan dihentikan (data tidak disentuh)."""


# ------------------------------------------------------------------ sidik jari komputer
def _jalan(*cmd: str) -> str:
    try:
        return subprocess.run(list(cmd), capture_output=True, text=True, timeout=20,
                              creationflags=0x08000000 if os.name == "nt" else 0).stdout.strip()
    except Exception:
        return ""


def sidik_jari() -> str:
    """Hash dari ciri tetap komputer ini (Windows: MachineGuid + papan induk + CPU; Linux: machine-id + UUID produk)."""
    if "sidik" in _cache:
        return _cache["sidik"]
    bagian = []
    if os.name == "nt":
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Cryptography", 0,
                                winreg.KEY_READ | winreg.KEY_WOW64_64KEY) as k:
                bagian.append(winreg.QueryValueEx(k, "MachineGuid")[0])
        except OSError:
            pass
        bagian.append(_jalan("powershell", "-NoProfile", "-Command",
                             "(Get-CimInstance Win32_BaseBoard).SerialNumber; (Get-CimInstance Win32_Processor | Select -First 1).ProcessorId"))
    else:
        for f in ("/etc/machine-id", "/sys/class/dmi/id/product_uuid"):
            try:
                bagian.append(open(f).read().strip())
            except OSError:
                pass
    if not any(bagian):
        bagian.append(platform.node())
    _cache["sidik"] = hashlib.sha256("|".join(bagian).encode()).hexdigest()[:40]
    return _cache["sidik"]


# ------------------------------------------------------------------ token
def _b64d(s: str) -> bytes:
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


def _verifikasi(token: str) -> dict | None:
    from cryptography.exceptions import InvalidSignature
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    try:
        data, sig = token.split(".")
        Ed25519PublicKey.from_public_bytes(base64.b64decode(KUNCI_PUBLIK)).verify(_b64d(sig), _b64d(data))
        return json.loads(_b64d(data))
    except (ValueError, InvalidSignature):
        return None


def _pemilik_server() -> bool:
    """Server kita: memegang kunci privat pasangan KUNCI_PUBLIK (tidak bisa dipalsukan tanpa kunci privatnya)."""
    if "pemilik" in _cache:
        return _cache["pemilik"]
    hasil = False
    try:
        from cryptography.hazmat.primitives import serialization
        p = konf.RUMAH / ".kantor-lisensi" / "kunci-privat.pem"
        if p.is_file():
            pub = serialization.load_pem_private_key(p.read_bytes(), None).public_key()
            hasil = base64.b64encode(pub.public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)).decode() == KUNCI_PUBLIK
    except Exception:
        hasil = False
    _cache["pemilik"] = hasil
    return hasil


def _baca() -> dict:
    try:
        return json.loads(BERKAS.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _simpan(d: dict) -> None:
    BERKAS.parent.mkdir(parents=True, exist_ok=True)
    tmp = BERKAS.with_suffix(".baru")
    tmp.write_text(json.dumps(d), encoding="utf-8")
    tmp.replace(BERKAS)


def _minta_token(kunci: str) -> dict:
    isi = json.dumps({"kunci": kunci, "sidik": sidik_jari(), "komputer": platform.node(), "versi": VERSI}).encode()
    req = urllib.request.Request(SERVER + "/token", data=isi, headers={"Content-Type": "application/json", "User-Agent": f"KantorAI/{VERSI}"})
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        try:
            pesan = json.loads(e.read()).get("galat")
        except Exception:
            pesan = None
        raise TidakAktif(pesan or f"server lisensi menolak ({e.code})") from e
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        raise ConnectionError(f"server lisensi tidak bisa dihubungi: {e}") from e


def aktivasi(kunci: str) -> dict:
    """Aktifkan kunci di komputer ini (dipanggil dari panel). Gagal → TidakAktif/ConnectionError berisi alasan."""
    kunci = kunci.strip().upper()
    if not kunci.startswith("KAI-"):
        raise TidakAktif("format kunci tidak dikenal (diawali KAI-)")
    with _kunci:
        hasil = _minta_token(kunci)
        if not _verifikasi(hasil.get("token", "")):
            raise TidakAktif("token dari server tidak sah")
        _simpan({"kunci": kunci, "token": hasil["token"], "disegarkan": int(time.time())})
        _cache.pop("status", None)
    return status(segarkan=False)


def lepas() -> None:
    BERKAS.unlink(missing_ok=True)
    _cache.pop("status", None)


def status(segarkan: bool = True) -> dict:
    """{aktif, alasan, label, berlaku_sampai, segar_sampai, kunci_akhir, jenis}. Disimpan 60 dtk di memori."""
    c = _cache.get("status")
    if c and time.time() - c[0] < 60:
        return c[1]
    if _pemilik_server():
        st = {"aktif": True, "jenis": "pemilik", "alasan": "server pemilik (kunci tanda tangan lisensi ada di sini)"}
        _cache["status"] = (time.time(), st)
        return st
    d = _baca()
    if segarkan and d.get("kunci") and time.time() - d.get("disegarkan", 0) > SEGARKAN_SETIAP \
            and time.time() - _cache.get("gagal_segar", 0) > 3600:
        try:
            with _kunci:
                hasil = _minta_token(d["kunci"])
            if _verifikasi(hasil.get("token", "")):
                d.update(token=hasil["token"], disegarkan=int(time.time()), galat=None)
                _simpan(d)
        except TidakAktif as e:  # dicabut / habis / pindah komputer → token lama tidak dipakai lagi
            d.update(token=None, galat=str(e))
            _simpan(d)
        except ConnectionError:
            _cache["gagal_segar"] = time.time()  # offline: pakai token lama selama masa tenggang
    st = _nilai(d)
    _cache["status"] = (time.time(), st)
    return st


def _nilai(d: dict) -> dict:
    dasar = {"aktif": False, "jenis": "lisensi", "kunci_akhir": (d.get("kunci") or "")[-5:] or None}
    if not d.get("kunci"):
        return dasar | {"alasan": "belum ada lisensi — masukkan kunci lisensi di panel (menu Lisensi)"}
    if not d.get("token"):
        return dasar | {"alasan": d.get("galat") or "lisensi belum aktif di komputer ini"}
    isi = _verifikasi(d["token"])
    if not isi:
        return dasar | {"alasan": "token lisensi rusak atau diubah"}
    if isi.get("sidik") != sidik_jari():
        return dasar | {"alasan": "lisensi ini terdaftar untuk komputer lain"}
    now = time.time()
    info = dasar | {"label": isi.get("label"), "berlaku_sampai": isi.get("berlaku_sampai"), "segar_sampai": isi.get("segar_sampai")}
    if now > isi.get("berlaku_sampai", 0):
        return info | {"alasan": "masa lisensi habis — perpanjang lisensi"}
    if now > isi.get("segar_sampai", 0):
        return info | {"alasan": "lisensi perlu diperiksa ulang ke server (lebih dari 3 hari tanpa internet) — sambungkan internet"}
    return info | {"aktif": True, "alasan": "aktif"}


def wajib(untuk: str = "pekerjaan ini") -> None:
    """Hentikan bila lisensi tidak aktif (dipanggil di awal produksi, tugas tim, dll.)."""
    st = status()
    if not st["aktif"]:
        raise TidakAktif(f"Lisensi Kantor AI tidak aktif ({st['alasan']}) — {untuk} tidak dijalankan.")


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 2 and sys.argv[1] == "aktivasi":
        print(json.dumps(aktivasi(sys.argv[2]), ensure_ascii=False, indent=1))
    else:
        print(json.dumps(status() | {"sidik": sidik_jari()}, ensure_ascii=False, indent=1))
