"""sistem.py — lapisan sistem lintas-OS (Linux VPS & Windows PC) untuk semua modul kantor.

Pengganti langsung pemanggilan khusus Linux (ps/pgrep, os.kill(pid, 0), killpg, start_new_session, systemctl, du,
pembungkus Chrome .sh). Modul lain cukup memanggil fungsi di sini — tidak ada lagi `if windows` yang tersebar.

PENTING di Windows: os.kill(pid, 0) BUKAN cek hidup — itu MEMATIKAN proses. Selalu pakai sistem.hidup(pid).

Layanan & timer: mode "server" = systemd; mode "lokal" = supervisor kantor (Fase 3) yang menulis statusnya ke
<output>/.supervisor.json → {"layanan": {nama: "active"|"inactive"}, "timer": {nama: {"berikut": ms, "terakhir": ms, "jadwal": "05:00"}  (epoch milidetik)}}.
"""
from __future__ import annotations

import json
import os
import shutil
import signal
import subprocess
import sys
from pathlib import Path

import konfigurasi as konf

WINDOWS = os.name == "nt"
SYSTEMD = not WINDOWS and konf.MODE == "server" and shutil.which("systemctl") is not None
SUPERVISOR = konf.OUTPUT / ".supervisor.json"
_LATAR_WIN = 0x00000008 | 0x00000200 | 0x08000000  # DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP | CREATE_NO_WINDOW


# ------------------------------------------------------------------ proses
def hidup(pid: int) -> bool:
    """Apakah proses pid masih berjalan (aman di Windows: tidak mengirim sinyal apa pun)."""
    if pid <= 0:
        return False
    if WINDOWS:
        import ctypes
        k32 = ctypes.windll.kernel32
        h = k32.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
        if not h:
            return ctypes.GetLastError() == 5  # akses ditolak = proses ada (milik pengguna lain)
        try:
            kode = ctypes.c_ulong()
            return bool(k32.GetExitCodeProcess(h, ctypes.byref(kode))) and kode.value == 259  # STILL_ACTIVE
        finally:
            k32.CloseHandle(h)
    if Path("/proc").is_dir():
        return Path(f"/proc/{pid}").exists()
    try:
        os.kill(pid, 0)
        return True
    except PermissionError:
        return True
    except OSError:
        return False


def daftar_proses() -> list[tuple[int, str]]:
    """(pid, baris perintah) semua proses yang terlihat."""
    try:
        import psutil
        return [(p.info["pid"], " ".join(p.info["cmdline"] or [])) for p in psutil.process_iter(["pid", "cmdline"])]
    except ImportError:
        pass
    if WINDOWS:
        out = subprocess.run(["powershell", "-NoProfile", "-Command",
                              "Get-CimInstance Win32_Process | ForEach-Object { \"$($_.ProcessId) $($_.CommandLine)\" }"],
                             capture_output=True, text=True, timeout=30, creationflags=0x08000000).stdout
    else:
        out = subprocess.run(["ps", "-eo", "pid=,args="], capture_output=True, text=True).stdout
    hasil = []
    for baris in out.splitlines():
        pid, _, args = baris.strip().partition(" ")
        if pid.isdigit():
            hasil.append((int(pid), args))
    return hasil


def cari_proses(*pola: str) -> list[tuple[int, str]]:
    """Proses yang baris perintahnya memuat salah satu pola (tidak termasuk proses ini sendiri & alat pencarinya)."""
    saya = os.getpid()
    return [(pid, a) for pid, a in daftar_proses()
            if pid != saya and any(x in a for x in pola) and not any(y in a for y in ("ps -eo", "Win32_Process", "kantor_cli"))]


def hentikan_proses(pid: int) -> bool:
    """Hentikan proses beserta anak-anaknya (render, Chrome, ffmpeg)."""
    try:
        if WINDOWS:
            return subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], capture_output=True,
                                  creationflags=0x08000000).returncode == 0
        try:
            os.killpg(os.getpgid(pid), signal.SIGTERM)
        except Exception:
            os.kill(pid, signal.SIGTERM)
        return True
    except Exception:
        return False


def jalankan_latar(args: list[str], cwd: Path | str, log: Path | None = None, env: dict | None = None) -> subprocess.Popen:
    """Jalankan proses yang tetap hidup walau pemanggilnya (panel/CLI) selesai; keluaran ke log (atau dibuang)."""
    lf = log.open("a", encoding="utf-8") if log else subprocess.DEVNULL
    try:
        opsi = {"creationflags": _LATAR_WIN} if WINDOWS else {"start_new_session": True}
        return subprocess.Popen(args, cwd=cwd, stdout=lf, stderr=subprocess.STDOUT if log else subprocess.DEVNULL,
                                stdin=subprocess.DEVNULL, env=env, **opsi)
    finally:
        if log:
            lf.close()


def python(skrip: str) -> list[str]:
    """Awal perintah untuk menjalankan skrip pipeline: [python, -u, <kode>/skrip]."""
    return [konf.PYTHON, "-u", str(konf.KODE / skrip)]


def kantor_cli() -> list[str]:
    """Perintah `kantor` (operasional) sebagai daftar argumen — kantor (sh) di Linux, lewat Python di Windows."""
    return [konf.PYTHON, str(konf.KODE / "kantor_cli.py")] if WINDOWS else [str(konf.KANTOR_CLI)]


# ------------------------------------------------------------------ kunci produksi (satu produksi dalam satu waktu)
def kunci_dipegang(lock: Path) -> int | None:
    """pid pemegang kunci bila masih hidup, None bila bebas (kunci basi dibiarkan; ditimpa saat diambil)."""
    try:
        pid = int(lock.read_text().strip())
    except (OSError, ValueError):
        return None
    return pid if hidup(pid) else None


# ------------------------------------------------------------------ layanan & timer
def _supervisor() -> dict:
    """Status terakhir supervisor PC — kosong bila supervisor tidak berjalan (status basi tidak dipercaya)."""
    try:
        d = json.loads(SUPERVISOR.read_text(encoding="utf-8"))
    except Exception:
        return {}
    return d if hidup(int(d.get("pid") or 0)) else {}


def _nama(unit: str) -> str:
    return unit.removesuffix(".service").removesuffix(".timer")


def status_layanan(unit: str) -> str:
    """'active' / 'inactive' / 'unknown' — systemd di VPS, supervisor kantor di PC."""
    if SYSTEMD:
        return subprocess.run(["systemctl", "is-active", unit], capture_output=True, text=True).stdout.strip() or "unknown"
    s = _supervisor()
    kelompok = s.get("timer" if unit.endswith(".timer") else "layanan", {})
    v = kelompok.get(_nama(unit))
    if isinstance(v, dict):  # timer supervisor: tidak aktif selama jadwal dijeda
        return "inactive" if s.get("jeda") else "active"
    return v or "unknown"


def hentikan_layanan(unit: str) -> bool:
    if SYSTEMD:
        return subprocess.run(["sudo", "-n", "systemctl", "stop", unit], capture_output=True).returncode == 0
    return False  # lokal: pekerjaan timer adalah proses biasa → dihentikan lewat hentikan_proses


def mulai_ulang_layanan(unit: str) -> bool:
    if SYSTEMD:
        return subprocess.run(["sudo", "-n", "systemctl", "restart", unit], capture_output=True, timeout=30).returncode == 0
    try:  # lokal: minta supervisor (dibaca tiap beberapa detik)
        (konf.OUTPUT / ".supervisor-perintah").write_text(json.dumps({"mulai_ulang": _nama(unit)}), encoding="utf-8")
        return True
    except OSError:
        return False


TIMER_PRODUKSI = ["kantor-harian.timer", "kantor-slot.timer", "kantor-rencana.timer"]  # sinkron YouTube tetap jalan


def jadwal_dijeda() -> bool:
    """Bos menekan "Jeda semua" (jadwal produksi tidak memulai pekerjaan baru)."""
    if SYSTEMD:
        return status_layanan("kantor-harian.timer") != "active"
    return bool(_supervisor().get("jeda_bos"))


def atur_jeda(jeda: bool) -> bool:
    if SYSTEMD:
        return subprocess.run(["sudo", "-n", "systemctl", "stop" if jeda else "start", *TIMER_PRODUKSI],
                              capture_output=True, timeout=30).returncode == 0
    try:
        (konf.OUTPUT / ".supervisor-perintah").write_text(json.dumps({"jeda": jeda}), encoding="utf-8")
        return True
    except OSError:
        return False


def mulai_ulang_semua() -> bool:
    """Nyalakan ulang semua layanan kantor (termasuk API ini — dilakukan sesaat setelah balasan terkirim)."""
    if SYSTEMD:
        units = "kantor-chat office-server office-ui kantor-gateway discord-bot kantor-api"
        subprocess.Popen(["sh", "-c", f"sleep 2; sudo -n systemctl restart {units}"], start_new_session=True,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return True
    try:
        (konf.OUTPUT / ".supervisor-perintah").write_text(json.dumps({"mulai_ulang_semua": True}), encoding="utf-8")
        return True
    except OSError:
        return False


def buka_jendela(args: list[str], judul: str = "Kantor AI") -> None:
    """Buka jendela konsol yang TERLIHAT di desktop pemakai (mis. login Claude Code). Hanya Windows."""
    if not WINDOWS:
        raise RuntimeError("hanya tersedia di Windows")
    subprocess.Popen(["cmd", "/c", "start", judul, *args], creationflags=0x08000000, close_fds=True)


def jam_timer(unit: str, bawaan: str = "05:00") -> str:
    """Jam mulai timer harian (OnCalendar=*-*-* 05:00:00 di systemd)."""
    if SYSTEMD:
        import re
        out = subprocess.run(["systemctl", "show", unit, "-p", "TimersCalendar"], capture_output=True, text=True).stdout
        m = re.search(r"OnCalendar=\S+ (\d{2}):(\d{2})", out)
        return f"{m.group(1)}:{m.group(2)}" if m else bawaan
    v = _supervisor().get("timer", {}).get(_nama(unit))
    return v.get("jadwal", bawaan) if isinstance(v, dict) else bawaan


def daftar_timer(units: list[str]) -> list[dict]:
    """[{unit, berikut, terakhir}] dalam epoch milidetik (seperti yang dibaca panel)."""
    if SYSTEMD:
        t = subprocess.run(["systemctl", "list-timers", *units, "--no-pager", "--output=json"], capture_output=True, text=True).stdout
        try:
            return [{"unit": x.get("unit"), "berikut": (x.get("next") or 0) // 1000, "terakhir": (x.get("last") or 0) // 1000}
                    for x in json.loads(t)]
        except Exception:
            return []
    sv = _supervisor().get("timer", {})
    return [{"unit": u, "berikut": int(sv[_nama(u)].get("berikut") or 0), "terakhir": int(sv[_nama(u)].get("terakhir") or 0)}
            for u in units if isinstance(sv.get(_nama(u)), dict)]


# ------------------------------------------------------------------ berkas & program
def ukuran_folder(path: Path) -> int:
    if not path.exists():
        return 0
    if not WINDOWS and shutil.which("du"):
        r = subprocess.run(["du", "-sb", str(path)], capture_output=True, text=True)
        if r.returncode == 0 and r.stdout:
            return int(r.stdout.split()[0])
    total = 0
    for akar, _, berkas in os.walk(path):
        for b in berkas:
            try:
                total += os.lstat(os.path.join(akar, b)).st_size
            except OSError:
                pass
    return total


def chrome_render(chrome: str | None, folder: Path) -> str:
    """Chrome untuk render studio. Ubuntu 24.04 memblokir sandbox Chrome (AppArmor userns) → pembungkus --no-sandbox
    (aman: hanya membuka halaman lokal berisi kode film yang sudah lolos periksa). Windows: Chrome dipakai langsung."""
    if not chrome or WINDOWS or not sys.platform.startswith("linux"):
        return chrome or ""
    f = folder / ".chrome-studio.sh"
    isi = f'#!/bin/sh\nexec "{chrome}" --no-sandbox "$@"\n'
    if not f.is_file() or f.read_text() != isi:
        f.write_text(isi)
        f.chmod(0o755)
    return str(f)


if __name__ == "__main__":
    print(json.dumps({"windows": WINDOWS, "systemd": SYSTEMD, "proses_kantor": cari_proses("harian.py", "slot.py", "produksi.py"),
                      "harian": status_layanan("kantor-harian.timer"), "jam": jam_timer("kantor-harian.timer")},
                     ensure_ascii=False, indent=1))
