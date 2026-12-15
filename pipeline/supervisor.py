"""supervisor.py — runtime Kantor AI di PC Windows (pengganti systemd + Caddy di VPS).

Satu proses yang:
  1. menyalakan & menjaga layanan: panel (gateway mode lokal + panel build), kantor-api, kantor-chat, office-server,
     bot Discord (bila diatur) — mati → dinyalakan ulang otomatis (jeda bertambah bila terus gagal);
  2. menjalankan PENJADWAL bawaan (sama dengan timer VPS): produksi harian, slot tiap jam, rencana Kamis, sinkron YouTube
     30 menit — jadwal yang terlewat karena PC mati/tidur DISUSUL saat menyala (dalam batas wajar);
  3. mencegah Windows tidur selama produksi berjalan, lalu mengizinkan tidur lagi setelah selesai;
  4. menulis status ke <output>/.supervisor.json (dibaca panel lewat sistem.py) & membaca perintah dari
     <output>/.supervisor-perintah (mulai ulang layanan, jeda/lanjut jadwal, keluar);
  5. (opsional) ikon di system tray: Buka Kantor · Jeda jadwal · Status · Keluar  (butuh paket pystray + pillow).

  python supervisor.py                 jalan di jendela ini (Ctrl+C = berhenti)
  python supervisor.py --tray          jalan dengan ikon tray (dipakai saat mulai otomatis)
  python supervisor.py --status        tampilkan status
  python supervisor.py --berhenti      minta supervisor yang berjalan untuk berhenti
  python supervisor.py --pasang-otomatis / --lepas-otomatis   mulai otomatis saat login Windows (pintasan folder Startup)
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys
import threading
import time
from pathlib import Path

import konfigurasi as konf
import sistem

AKAR = konf.KODE.parent
OFFICE = AKAR / "office" / "app"
GATEWAY = AKAR / "gateway"
DISCORD = AKAR / "discord"
LOG = konf.OUTPUT / "logs"
STATUS = sistem.SUPERVISOR
PERINTAH = konf.OUTPUT / ".supervisor-perintah"
KEADAAN = konf.OUTPUT / ".supervisor-keadaan.json"   # waktu terakhir tiap jadwal (untuk menyusul)
PIDFILE = konf.OUTPUT / ".supervisor.pid"
HARI = {"sen": 0, "sel": 1, "rab": 2, "kam": 3, "jum": 4, "sab": 5, "min": 6}


def _jam(v: str) -> tuple[int, int]:
    h, m = str(v).split(":")
    return int(h), int(m)


# ------------------------------------------------------------------ jadwal (pengganti timer systemd)
class Jadwal:
    """Satu jadwal: harian HH:MM, tiap jam (:MM), mingguan (hari HH:MM), atau tiap N menit."""

    def __init__(self, nama: str, skrip: str, jenis: str, nilai: str = "", hari: int = 0, susul: int = 0):
        self.nama, self.skrip, self.jenis, self.nilai, self.hari, self.susul = nama, skrip, jenis, nilai, hari, susul
        self.proses = None

    def sebelumnya(self, t: dt.datetime) -> dt.datetime:
        t = t.replace(second=0, microsecond=0)
        if self.jenis == "harian":
            h, m = _jam(self.nilai)
            x = t.replace(hour=h, minute=m)
            return x if x <= t else x - dt.timedelta(days=1)
        if self.jenis == "tiap_jam":
            x = t.replace(minute=int(self.nilai or 0))
            return x if x <= t else x - dt.timedelta(hours=1)
        if self.jenis == "mingguan":
            h, m = _jam(self.nilai)
            x = (t - dt.timedelta(days=(t.weekday() - self.hari) % 7)).replace(hour=h, minute=m)
            return x if x <= t else x - dt.timedelta(days=7)
        if self.jenis == "tiap_n_jam":  # nilai = "2" → 00.15, 02.15, 04.15, … (menit di self.hari)
            x = t.replace(minute=self.hari) - dt.timedelta(hours=t.hour % int(self.nilai))
            return x if x <= t else x - dt.timedelta(hours=int(self.nilai))
        n = int(self.nilai)  # tiap_menit
        return t - dt.timedelta(minutes=t.minute % n)

    def berikut(self, t: dt.datetime) -> dt.datetime:
        langkah = {"harian": dt.timedelta(days=1), "tiap_jam": dt.timedelta(hours=1), "mingguan": dt.timedelta(days=7)}
        if self.jenis == "tiap_n_jam":
            return self.sebelumnya(t) + dt.timedelta(hours=int(self.nilai))
        return self.sebelumnya(t) + (langkah[self.jenis] if self.jenis in langkah else dt.timedelta(minutes=int(self.nilai)))

    def label(self) -> str:
        return {"harian": self.nilai, "tiap_jam": "tiap jam", "mingguan": f"Kamis {self.nilai}" if self.hari == 3 else self.nilai,
                "tiap_menit": f"tiap {self.nilai} menit", "tiap_n_jam": f"tiap {self.nilai} jam"}[self.jenis]

    def berjalan(self) -> bool:
        return self.proses is not None and self.proses.poll() is None


def daftar_jadwal() -> list[Jadwal]:
    j = lambda k, b: str(konf.nilai(f"jadwal.{k}", b))  # noqa: E731  (bisa diubah di [jadwal] kantor.toml)
    return [
        Jadwal("kantor-harian", "harian.py", "harian", j("harian", "05:00"), susul=10 * 3600),
        Jadwal("kantor-slot", "slot.py", "tiap_menit", "5", susul=4 * 60),  # jam produksi channel boleh mis. 16:05
        Jadwal("kantor-rencana", "rencana.py", "mingguan", j("rencana", "20:00"), hari=HARI.get(j("rencana_hari", "kam"), 3), susul=3 * 86400),
        Jadwal("kantor-sync-youtube", "sync_youtube.py", "tiap_n_jam", "2", hari=15, susul=0),  # hemat kuota YouTube API
        # perubahan pemilik 2026-12-15: brief Google Sheet → riset, hook, caption (keluar cepat bila belum diatur)
        Jadwal("kantor-konten-sheet", "konten_sheet.py", "harian", j("konten_sheet", "07:00"), susul=6 * 3600),
    ]


# ------------------------------------------------------------------ layanan
class Layanan:
    def __init__(self, nama: str, args: list[str], cwd: Path, env: dict | None = None):
        self.nama, self.args, self.cwd, self.env = nama, args, cwd, env
        self.proses, self.mulai, self.gagal, self.tunggu_sampai = None, 0.0, 0, 0.0

    def hidup(self) -> bool:
        return self.proses is not None and self.proses.poll() is None

    def nyalakan(self) -> None:
        _putar_log(LOG / f"{self.nama}.log")
        self.proses = sistem.jalankan_latar(self.args, self.cwd, LOG / f"{self.nama}.log",
                                            env=dict(os.environ, **(self.env or {}), PYTHONIOENCODING="utf-8"))
        self.mulai = time.time()
        catat(f"layanan {self.nama} menyala (pid {self.proses.pid})")

    def matikan(self) -> None:
        if self.hidup():
            sistem.hentikan_proses(self.proses.pid)
            catat(f"layanan {self.nama} dimatikan")
        self.proses = None

    def jaga(self) -> None:
        if self.hidup():
            if time.time() - self.mulai > 300:
                self.gagal = 0  # sudah stabil 5 menit
            return
        if self.proses is not None:  # baru saja mati
            self.gagal += 1
            jeda = min(60, 2 ** self.gagal)
            self.tunggu_sampai = time.time() + jeda
            catat(f"layanan {self.nama} berhenti (kode {self.proses.returncode}) — dinyalakan ulang {jeda} dtk lagi")
            self.proses = None
        if time.time() >= self.tunggu_sampai:
            self.nyalakan()


def daftar_layanan() -> list[Layanan]:
    py = konf.PYTHON
    hasil = [
        Layanan("kantor-api", [py, "-u", str(konf.KODE_WEB / "kantor_api.py")], konf.KODE_WEB),
        Layanan("kantor-chat", [py, "-u", str(konf.KODE_CHAT / "kantor_chat.py")], konf.KODE_CHAT),
        Layanan("office-server", ["node", str(OFFICE / "server" / "index.js")], OFFICE),
        Layanan("panel", ["node", str(GATEWAY / "server.js")], GATEWAY, env={
            "KANTOR_GW_MODE": "lokal", "KANTOR_GW_PORT": str(konf.PORT_PANEL), "KANTOR_GW_HOME": str(konf.rahasia("gateway")),
            "KANTOR_GW_STATIK": str(OFFICE / "dist"), "KANTOR_API_PORT": str(konf.PORT_API)}),
    ]
    if konf.DISCORD_PEMILIK and (DISCORD / "kantor_discord.py").is_file() and (konf.rahasia("discord") / "token").is_file():
        hasil.append(Layanan("discord-bot", [py, "-u", str(DISCORD / "kantor_discord.py")], DISCORD))
    return hasil


# ------------------------------------------------------------------ bantu
def catat(teks: str) -> None:
    baris = f"{konf.sekarang():%Y-%m-%d %H:%M:%S} {teks}"
    print(baris, flush=True)
    try:
        LOG.mkdir(parents=True, exist_ok=True)
        with (LOG / "supervisor.log").open("a", encoding="utf-8") as f:
            f.write(baris + "\n")
    except OSError:
        pass


def _putar_log(f: Path, batas: int = 5_000_000) -> None:
    try:
        if f.is_file() and f.stat().st_size > batas:
            f.replace(f.with_suffix(f.suffix + ".1"))
    except OSError:
        pass


def _ms(t: dt.datetime) -> int:
    return int(t.replace(tzinfo=konf.ZONA).timestamp() * 1000)


def _baca(f: Path, bawaan):
    try:
        return json.loads(f.read_text(encoding="utf-8"))
    except Exception:
        return bawaan


def _cegah_tidur(aktif: bool) -> None:
    """Windows: tahan tidur otomatis selama produksi (layar tetap boleh mati)."""
    if not sistem.WINDOWS:
        return
    import ctypes
    ES_CONTINUOUS, ES_SYSTEM_REQUIRED = 0x80000000, 0x00000001
    ctypes.windll.kernel32.SetThreadExecutionState(ES_CONTINUOUS | (ES_SYSTEM_REQUIRED if aktif else 0))


# ------------------------------------------------------------------ inti
class Supervisor:
    def __init__(self):
        self.layanan = daftar_layanan()
        self.jadwal = daftar_jadwal()
        self.keadaan = _baca(KEADAAN, {})  # {nama_jadwal: "iso waktu terakhir"}
        self.jeda = bool(self.keadaan.get("_jeda"))
        self.berhenti = threading.Event()
        self.tahan_tidur = False
        self.mulai = time.time()
        self.sehat_ditandai = False
        self.cek_pembaruan = 0.0

    # -- jadwal
    def _terakhir(self, nama: str) -> dt.datetime | None:
        v = self.keadaan.get(nama)
        return dt.datetime.fromisoformat(v) if v else None

    def _jalankan(self, j: Jadwal, sebab: str) -> None:
        log = LOG / f"{j.nama}.log"
        _putar_log(log)
        j.proses = sistem.jalankan_latar(sistem.python(j.skrip), konf.KODE, log, env=dict(os.environ, PYTHONIOENCODING="utf-8"))
        self.keadaan[j.nama] = konf.sekarang().isoformat(timespec="seconds")
        KEADAAN.write_text(json.dumps(self.keadaan), encoding="utf-8")
        catat(f"jadwal {j.nama} dijalankan ({sebab}, pid {j.proses.pid})")

    def periksa_jadwal(self) -> None:
        now = konf.sekarang()
        import lisensi
        self.lisensi = lisensi.status()
        if not self.lisensi["aktif"]:
            if not getattr(self, "_lisensi_dicatat", False):
                catat(f"lisensi tidak aktif — jadwal produksi berhenti ({self.lisensi['alasan']})")
                self._lisensi_dicatat = True
            return
        self._lisensi_dicatat = False
        for j in self.jadwal:
            if self.jeda or j.berjalan():
                continue
            jatuh = j.sebelumnya(now)
            terakhir = self._terakhir(j.nama)
            if terakhir is not None and terakhir >= jatuh:
                continue
            telat = (now - jatuh).total_seconds()
            if telat <= 90:
                self._jalankan(j, "tepat waktu")
            elif telat <= j.susul and terakhir is not None:
                self._jalankan(j, f"menyusul — terlewat {int(telat // 60)} menit")
            elif terakhir is None:  # pertama kali dipasang: jangan langsung produksi; mulai dari jadwal berikutnya
                self.keadaan[j.nama] = now.isoformat(timespec="seconds")
            else:
                self.keadaan[j.nama] = jatuh.isoformat(timespec="seconds")  # terlalu lama terlewat → lewati
                catat(f"jadwal {j.nama} {jatuh:%d/%m %H.%M} terlewat terlalu lama — dilewati")

    # -- perintah & status
    def baca_perintah(self) -> None:
        if not PERINTAH.is_file():
            return
        p = _baca(PERINTAH, {})
        PERINTAH.unlink(missing_ok=True)
        if p.get("keluar"):
            self.berhenti.set()
        if "jeda" in p:
            self.atur_jeda(bool(p["jeda"]))
        nama = p.get("mulai_ulang")
        for s in self.layanan:
            if s.nama == nama or p.get("mulai_ulang_semua"):
                s.matikan()
                s.tunggu_sampai = 0
                catat(f"layanan {s.nama} dimulai ulang atas permintaan")

    def atur_jeda(self, jeda: bool) -> None:
        self.jeda = jeda
        self.keadaan["_jeda"] = jeda
        KEADAAN.write_text(json.dumps(self.keadaan), encoding="utf-8")
        catat("jadwal DIJEDA (layanan tetap menyala)" if jeda else "jadwal dilanjutkan")

    def tulis_status(self) -> None:
        now = konf.sekarang()
        lis = getattr(self, "lisensi", {}) or {}
        st = {"pid": os.getpid(), "diperbarui": now.isoformat(timespec="seconds"), "jeda": self.jeda or not lis.get("aktif", True),
              "jeda_bos": self.jeda, "tahan_tidur": self.tahan_tidur, "lisensi": {"aktif": lis.get("aktif"), "alasan": lis.get("alasan")},
              "layanan": {s.nama: "active" if s.hidup() else "inactive" for s in self.layanan},
              "timer": {j.nama: {"berikut": 0 if self.jeda else _ms(j.berikut(now)),
                                 "terakhir": _ms(self._terakhir(j.nama)) if self._terakhir(j.nama) else 0,
                                 "jadwal": j.nilai if j.jenis == "harian" else j.label(), "berjalan": j.berjalan()}
                        for j in self.jadwal}}
        tmp = STATUS.with_suffix(".baru")
        tmp.write_text(json.dumps(st, ensure_ascii=False), encoding="utf-8")
        tmp.replace(STATUS)

    # -- pembaruan (edisi PC)
    def urus_pembaruan(self, produksi: bool) -> None:
        import pembaruan
        if not self.sehat_ditandai and time.time() - self.mulai > 120 and all(s.hidup() for s in self.layanan):
            pembaruan.tandai_sehat()  # peluncur tidak akan mengembalikan versi ini
            (pembaruan.APP / ".baru-diterapkan").unlink(missing_ok=True)
            self.sehat_ditandai = True
        peluncur = pembaruan.INSTALASI / "mulai.pyw"
        if not peluncur.is_file():
            return  # bukan instalasi (mis. salinan repo) → tidak memperbarui diri
        if time.time() - self.cek_pembaruan > 24 * 3600:
            self.cek_pembaruan = time.time()

            def unduh():
                try:
                    pembaruan.unduh(log=catat)
                except Exception as e:
                    catat(f"pemeriksaan pembaruan gagal: {e}")
            threading.Thread(target=unduh, daemon=True).start()
        if pembaruan.SIAP.is_file() and not produksi and not any(j.berjalan() for j in self.jadwal):
            catat(f"menerapkan pembaruan {pembaruan.SIAP.read_text().strip()} — kantor dinyalakan ulang sebentar")
            sistem.jalankan_latar([konf.PYTHON.replace("python.exe", "pythonw.exe"), str(peluncur), "--tunggu", str(os.getpid())],
                                  pembaruan.INSTALASI)
            self.berhenti.set()

    def lampu(self) -> str:
        """Warna ikon tray: hijau normal · kuning dijeda · merah ada layanan mati / lisensi tidak aktif."""
        if not all(s.hidup() for s in self.layanan) or not (getattr(self, "lisensi", None) or {}).get("aktif", True):
            return "merah"
        return "kuning" if self.jeda else "hijau"

    def putaran(self) -> None:
        for s in self.layanan:
            s.jaga()
        self.baca_perintah()
        self.periksa_jadwal()
        produksi = any(j.berjalan() for j in self.jadwal if j.nama != "kantor-sync-youtube") \
            or sistem.kunci_dipegang(konf.OUTPUT / ".produksi.lock") is not None
        if produksi != self.tahan_tidur:
            self.tahan_tidur = produksi
            _cegah_tidur(produksi)
            catat("produksi berjalan — komputer ditahan agar tidak tidur" if produksi else "produksi selesai — komputer boleh tidur lagi")
        self.tulis_status()
        self.urus_pembaruan(produksi)

    def jalan(self) -> None:
        konf.OUTPUT.mkdir(parents=True, exist_ok=True)
        lain = sistem.kunci_dipegang(PIDFILE)
        if lain and lain != os.getpid():
            raise SystemExit(f"Supervisor lain sudah berjalan (pid {lain}).")
        PIDFILE.write_text(str(os.getpid()))
        if not (OFFICE / "dist" / "index.html").is_file():
            catat(f"PERINGATAN: panel belum di-build ({OFFICE / 'dist'}) — jalankan `npm run build` di office/app")
        catat(f"Kantor AI menyala · panel http://localhost:{konf.PORT_PANEL} · data {konf.DATA}" + (" · jadwal DIJEDA" if self.jeda else ""))
        try:
            while not self.berhenti.is_set():
                try:
                    self.putaran()
                except Exception as e:  # supervisor tidak boleh mati karena satu kesalahan
                    catat(f"galat putaran: {e!r}")
                self.berhenti.wait(5)
        finally:
            for s in self.layanan:
                s.matikan()
            _cegah_tidur(False)
            jalan = [j.nama for j in self.jadwal if j.berjalan()]
            if jalan:
                catat(f"pekerjaan tetap dilanjutkan di latar sampai selesai: {', '.join(jalan)}")
            STATUS.unlink(missing_ok=True)
            PIDFILE.unlink(missing_ok=True)
            catat("Kantor AI berhenti")


# ------------------------------------------------------------------ tray
def jalan_tray(sv: Supervisor) -> None:
    try:
        import pystray
        from PIL import Image, ImageDraw
    except ImportError:
        catat("pystray/pillow belum terpasang — berjalan tanpa ikon tray")
        sv.jalan()
        return
    import webbrowser
    WARNA = {"hijau": (34, 197, 94, 255), "kuning": (245, 166, 35, 255), "merah": (239, 68, 68, 255)}
    LABEL = {"hijau": "berjalan normal", "kuning": "jadwal dijeda", "merah": "perlu dicek — buka panel"}

    def gambar(warna: str):
        g = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
        d = ImageDraw.Draw(g)
        d.rounded_rectangle((4, 4, 60, 60), 14, fill=WARNA[warna])
        try:
            d.text((21, 13), "K", fill=(20, 20, 20, 255), font_size=34)
        except TypeError:  # Pillow lama
            d.text((28, 24), "K", fill=(20, 20, 20, 255))
        return g
    url = f"http://localhost:{konf.PORT_PANEL}"
    ikon = pystray.Icon("KantorAI", gambar("kuning"), "Kantor AI — menyala…", menu=pystray.Menu(
        pystray.MenuItem("Buka Kantor", lambda: webbrowser.open(url), default=True),
        pystray.MenuItem(lambda _: "Lanjutkan jadwal" if sv.jeda else "Jeda jadwal", lambda: sv.atur_jeda(not sv.jeda)),
        pystray.MenuItem("Status & log", lambda: webbrowser.open(url + "/#/operasional")),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem("Keluar", lambda: (sv.berhenti.set(), ikon.stop())),
    ))
    t = threading.Thread(target=sv.jalan, daemon=False)
    t.start()

    def awasi():
        terakhir = None
        while not sv.berhenti.wait(10):
            w = sv.lampu()
            if w != terakhir:
                ikon.icon, ikon.title, terakhir = gambar(w), f"Kantor AI — {LABEL[w]}", w
        ikon.stop()
    threading.Thread(target=awasi, daemon=True).start()
    ikon.run()
    sv.berhenti.set()
    t.join(timeout=30)


# ------------------------------------------------------------------ mulai otomatis (Task Scheduler)
def _pythonw() -> str:
    w = Path(konf.PYTHON).with_name("pythonw.exe")
    return str(w) if w.is_file() else konf.PYTHON


def _pintasan_startup() -> Path:
    return Path(os.environ.get("APPDATA", str(Path.home()))) / "Microsoft/Windows/Start Menu/Programs/Startup/Kantor AI.lnk"


def pasang_otomatis() -> int:
    """Mulai otomatis saat login: pintasan di folder Startup pengguna (tanpa hak admin; Task Scheduler 'saat login' butuh admin)."""
    if not sistem.WINDOWS:
        raise SystemExit("hanya untuk Windows (di VPS pakai systemd)")
    import subprocess
    peluncur = konf.KODE.parent.parent / "mulai.pyw"
    target, argumen = (_pythonw(), f'"{peluncur}" --diam') if peluncur.is_file() else (_pythonw(), f'"{konf.KODE / "supervisor.py"}" --tray')
    lnk = _pintasan_startup()
    ps = ("$s = (New-Object -ComObject WScript.Shell).CreateShortcut($env:LNK); $s.TargetPath = $env:TGT; $s.Arguments = $env:ARG; "
          "$s.WorkingDirectory = $env:WD; $s.Description = 'Kantor AI'; $s.Save()")
    r = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True,
                       env=dict(os.environ, LNK=str(lnk), TGT=target, ARG=argumen, WD=str(peluncur.parent if peluncur.is_file() else konf.KODE)))
    print(f"mulai otomatis dipasang: {lnk}" if r.returncode == 0 and lnk.is_file() else f"gagal: {r.stderr.strip()[-300:]}")
    return r.returncode


def lepas_otomatis() -> int:
    _pintasan_startup().unlink(missing_ok=True)
    print("mulai otomatis dilepas")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Runtime Kantor AI di PC")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--tray", action="store_true")
    g.add_argument("--status", action="store_true")
    g.add_argument("--berhenti", action="store_true")
    g.add_argument("--jeda", choices=["ya", "tidak"])
    g.add_argument("--pasang-otomatis", action="store_true")
    g.add_argument("--lepas-otomatis", action="store_true")
    ap.add_argument("--paksa", action="store_true", help="izinkan berjalan walau systemd aktif (uji)")
    x = ap.parse_args()
    if x.status:
        print(json.dumps(_baca(STATUS, {"status": "supervisor tidak berjalan"}), ensure_ascii=False, indent=1))
        return 0
    if x.berhenti or x.jeda:
        PERINTAH.write_text(json.dumps({"keluar": True} if x.berhenti else {"jeda": x.jeda == "ya"}), encoding="utf-8")
        print("perintah dikirim")
        return 0
    if x.pasang_otomatis:
        return pasang_otomatis()
    if x.lepas_otomatis:
        return lepas_otomatis()
    if sistem.SYSTEMD and not x.paksa:
        raise SystemExit("Mode server (systemd) aktif — supervisor hanya untuk mode lokal. Pakai --paksa untuk uji.")
    sv = Supervisor()
    if x.tray:
        jalan_tray(sv)
    else:
        try:
            sv.jalan()
        except KeyboardInterrupt:
            pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
