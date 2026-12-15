# 23 — Dari 1 Jadi 6 Video Sehari: Banyak Channel dan Versi Bahasa Lain

> **Setelah bab ini kamu bisa:**
> - menjalankan beberapa channel dari satu kantor, masing-masing dengan topik dan jam produksinya sendiri;
> - membuat versi bahasa lain yang memakai ulang riset dan animasi channel induknya.
>
> **Kenapa penting:** Satu kantor, banyak channel, tanpa kerja dua kali.
>
> **Untuk AI yang memandu:** mulai dengan menambah **satu** channel dulu. Pastikan channel utama sudah berjalan lancar
> beberapa hari dan kuota Claude pemakai cukup.

## Bagaimana setup saya membuat beberapa video sehari

Ini susunan yang pernah saya jalankan. Sekarang saya fokus ke lebih sedikit channel, sekitar 4 video sehari. Mulailah dari
1 channel dulu.

| Channel | Jenis | Jam produksi |
|---|---|---|
| Asal-Usul Tak Terduga (Indonesia) | channel utama | 05.00 |
| Happy Accidents (Inggris) | turunan dari Asal-Usul | setelah induknya lolos QC |
| Konon Katanya (Indonesia) | channel baru | siang |
| Old Tales Retold (Inggris) | turunan dari Konon Katanya | setelah induknya lolos QC |
| Bumi Ajaib (Indonesia) | channel baru | sore |
| Benar Terjadi (Indonesia) | channel baru | malam |

Tiga hal yang membuatnya mungkin:

1. **Satu per satu, bukan bersamaan.** `jadwal.py` berjalan setiap 5 menit dan memulai **satu** produksi yang jam
   produksinya sudah tiba. Komputer kecil dan kuota Claude tidak kewalahan.
2. **Turunan itu murah.** Video bahasa Inggris tidak meriset ulang dan tidak merancang animasi ulang. Ia memakai riset
   dan rancangan adegan induknya, lalu agen penulis **mengadaptasi** naskahnya (bukan terjemahan kata per kata), dan
   agen pengisi suara memakai suara berbahasa Inggris.
3. **Batas YouTube.** Kuota gratis YouTube Data API adalah 10.000 unit per hari per **proyek Google Cloud**, dan satu
   unggahan memakai sekitar 1.600 unit. Hasilnya **±6 unggahan sehari per proyek**. Lebih dari itu butuh proyek Google
   Cloud kedua (caranya di langkah 6).

## Susunan folder

```
kantor-mini/
  config.json, topik.txt, hasil/        ← channel utama (seperti sekarang)
  kanal/
    bumi/      config.json · topik.txt · yt-token.json · hasil/     ← channel baru
    english/   config.json ·             yt-token.json · hasil/     ← channel turunan (tanpa topik.txt)
  tim/                                   ← satu tim untuk semua channel
```

Semua program menerima `--kanal <nama>`. Tanpa itu, program bekerja untuk channel utama, persis seperti sebelumnya.

## Langkah

### 1. Ganti `produksi.py` (versi akhir)

Tambahannya: dukungan channel turunan, dan `--ulang <tahap>` untuk mengulang produksi hari ini mulai tahap tertentu.

::: jalur windows
```powershell
cd $HOME\kantor-mini
```
:::

::: jalur mac
```mac
cd ~/kantor-mini
```
:::

::: jalur vps
```bash
cd ~/kantor-mini
```
:::

::: jalur windows
```powershell
notepad produksi.py
```
Notepad membuka file lama. Tekan **Ctrl + A** (pilih semua), klik **Salin semua** di kotak hijau di bawah, kembali ke Notepad, tekan **Ctrl + V**. Isi lama langsung terganti. Simpan dengan **Ctrl + S**.
:::

::: jalur mac vps
Hapus file lama dulu, lalu buat lagi dengan isi baru:

```laptop
rm produksi.py && nano produksi.py
```
:::

<!-- sisip: produksi.py -->
```buat produksi.py
"""produksi.py — satu video YouTube Short oleh tim 8 agen, dari topik sampai menunggu persetujuan. (Bagian 2, bab 24)

    python produksi.py                         channel utama: riset → naskah → suara → video → QC → publikasi → persetujuan
    python produksi.py --kanal english         channel lain (bab 23); channel turunan memakai riset & animasi induknya
    python produksi.py --tanpa-unggah          berhenti setelah paket publikasi (untuk uji)
    python produksi.py --revisi <folder> "<alasan>"   pemilik menolak: QC membaca alasannya, agen yang tepat memperbaiki
    python produksi.py --ulang <tahap>         ulang hari ini mulai dari tahap: naskah, suara, video, qc, publikasi

Setiap tahap menyimpan hasilnya ke file di hasil/<tanggal>/. Bila terhenti, menjalankan ulang melanjutkan dari tahap
terakhir yang sudah jadi.
"""
import datetime as dt
import json
import shutil
import sys
from pathlib import Path

from editor_video import rancang_video, render_cerita
from pengaturan import ARGUMEN, CONFIG, DIR, HASIL, KANAL, TOKEN, TOPIK
from penulis import tulis_naskah
from publisher import siapkan_publikasi
from qc import periksa
from riset import buat_paket, rencana
from suara import buat_suara

# urutan file hasil; "ulang dari X" = hapus file X dan semua sesudahnya
TAHAP = ["naskah.json", "pelafalan.json", "kata.json", "narasi.mp3", "visual.json", "props.json", "video.mp4",
         "qc.json", "publikasi.json", "menunggu.json", "keputusan.json"]
ULANG = {"naskah": "naskah.json", "suara": "pelafalan.json", "video": "visual.json", "qc": "qc.json", "publikasi": "publikasi.json"}


def log(teks: str) -> None:
    print(f"[{dt.datetime.now():%H:%M:%S}] {(KANAL + ' · ') if KANAL else ''}{teks}", flush=True)


def baca(f: Path, bawaan=None):
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else bawaan


def hapus_mulai(folder: Path, nama: str) -> None:
    for f in TAHAP[TAHAP.index(nama):]:
        (folder / f).unlink(missing_ok=True)
    for g in folder.glob("qc-*.jpg"):
        g.unlink()


def ambil_topik() -> str | None:
    """Baris teratas topik.txt yang belum bertanda [selesai …] / [ditolak …]."""
    if not TOPIK.exists():
        return None
    for baris in TOPIK.read_text(encoding="utf-8").splitlines():
        if baris.strip() and not baris.startswith(("#", "[")):
            return baris.strip()
    return None


def tandai(topik: str, status: str = "selesai") -> None:
    if not TOPIK.exists():
        return
    baris = TOPIK.read_text(encoding="utf-8").splitlines()
    baris = [f"[{status} {dt.date.today()}] {b}" if b.strip() == topik else b for b in baris]
    TOPIK.write_text("\n".join(baris) + "\n", encoding="utf-8")


def siapkan_riset(folder: Path) -> tuple[str, str]:
    """Topik + paket riset yang SIAP. Topik yang sumbernya kurang ditandai [ditolak] dan diganti (maks 3 kali)."""
    f_topik, f_riset = folder / "topik.txt", folder / "riset.md"
    topik = f_topik.read_text(encoding="utf-8").strip() if f_topik.exists() else ambil_topik()
    for coba in range(1, 4):
        if topik and f_riset.exists():
            return topik, f_riset.read_text(encoding="utf-8")
        if not topik:
            log("Topik habis — agen Riset menyusun rencana topik baru")
            rencana()
            topik = ambil_topik()
            if not topik:
                raise RuntimeError("agen Riset tidak menghasilkan topik baru")
        f_topik.write_text(topik, encoding="utf-8")
        log(f"Riset: {topik} (percobaan {coba})")
        if buat_paket(topik, folder):
            return topik, f_riset.read_text(encoding="utf-8")
        log("Riset: sumber belum cukup — topik ditolak, ganti topik berikutnya")
        f_riset.replace(folder / f"riset-ditolak-{coba}.md")
        tandai(topik, "ditolak")
        topik = ambil_topik()
    raise RuntimeError("3 topik berturut-turut ditolak agen Riset — lihat riset-ditolak-*.md")


def siapkan_turunan(folder: Path) -> tuple[str, str]:
    """Channel turunan (bab 23): pakai riset, topik, dan animasi video induk hari ini; naskah diadaptasi ke bahasanya."""
    induk = (DIR if CONFIG["induk"] == "utama" else DIR / "kanal" / CONFIG["induk"]) / "hasil" / folder.name
    if not (baca(induk / "qc.json", {}).get("hasil") == "LOLOS" and (induk / "visual.json").exists()):
        log(f"Video induk ({CONFIG['induk']}) hari ini belum lolos QC — dicoba lagi nanti")
        raise SystemExit(3)                                           # kode 3 = jadwal.py mencoba lagi 5 menit kemudian
    for f in ("topik.txt", "riset.md"):
        if not (folder / f).exists():
            shutil.copy(induk / f, folder / f)
    topik, riset = (folder / "topik.txt").read_text(encoding="utf-8").strip(), (folder / "riset.md").read_text(encoding="utf-8")
    if not (folder / "naskah.json").exists() or not (folder / "visual.json").exists():
        shutil.copy(induk / "naskah.json", folder / "naskah.json")      # naskah induk = bahan adaptasi
        n = len(baca(induk / "naskah.json")["adegan"])
        log(f"Adaptasi naskah induk ke bahasa {CONFIG['bahasa']}")
        naskah = tulis_naskah(topik, riset, folder, catatan=(
            f"ADAPTASI naskah di atas ke bahasa {CONFIG['bahasa']} untuk penonton {CONFIG['penonton']}. Bukan terjemahan "
            f"kata per kata: buat alami untuk penutur aslinya. Fakta sama persis. Jumlah dan urutan adegan HARUS sama ({n} adegan)."))
        if len(naskah["adegan"]) != n:
            raise RuntimeError(f"adaptasi punya {len(naskah['adegan'])} adegan, induk {n}")
        shutil.copy(induk / "visual.json", folder / "visual.json")
        rancang_video(folder, catatan=f"Ubah HANYA 'teks' dan 'sorot' ke bahasa {CONFIG['bahasa']} sesuai naskah baru. "
                                      "Semua yang lain (warna, tokoh, benda, gerak) sama persis.")
    return topik, riset


def buat_video(folder: Path, topik: str, riset: str, catatan_pemilik: str = "") -> dict:
    """Naskah → suara → video → QC. REVISI dikembalikan ke agen yang tepat, paling banyak 2 putaran perbaikan."""
    for putaran in range(1, 4):
        if not (folder / "naskah.json").exists():
            n = tulis_naskah(topik, riset, folder)
            log(f"Naskah: {n['judul']} ({sum(len(k.split()) for k in n['kalimat'])} kata, nilai {sum(n.get('nilai', {}).values())}/25)")
        if not (folder / "kata.json").exists():                       # suara.py memanggil agen pengisi suara dulu
            kata = buat_suara(folder, CONFIG)
            log(f"Suara: {len(kata)} kata, ±{kata[-1]['selesai'] / 1000:.0f} detik")
        if not (folder / "visual.json").exists():
            log(f"Visual: {len(rancang_video(folder)['adegan'])} adegan dirancang")
        if not (folder / "video.mp4").exists():
            render_cerita(folder)
            log("Video dirender")
        if not (folder / "qc.json").exists():
            q = periksa(folder, catatan_pemilik if putaran == 1 else "")
            riwayat = baca(folder / "qc-riwayat.json", [])
            (folder / "qc-riwayat.json").write_text(json.dumps(riwayat + [q], ensure_ascii=False, indent=1), encoding="utf-8")
        q = baca(folder / "qc.json")
        log(f"QC putaran {putaran}: {q['hasil']}" + "".join(f"\n    - [{m['bagian']}] {m['apa']}" for m in q.get("masalah", [])))
        if q["hasil"] == "LOLOS":
            return q
        if putaran == 3:
            raise RuntimeError("masih REVISI setelah 2 putaran perbaikan — periksa qc.json")
        naskah = "; ".join(m["perbaikan"] for m in q.get("masalah", []) if m["bagian"] == "naskah")
        visual = "; ".join(m["perbaikan"] for m in q.get("masalah", []) if m["bagian"] == "visual")
        if naskah:
            tulis_naskah(topik, riset, folder, catatan=naskah)
            hapus_mulai(folder, "pelafalan.json")                         # naskah berubah → suara & video dibuat ulang
        if visual:
            rancang_video(folder, catatan=visual)
            hapus_mulai(folder, "props.json")
        hapus_mulai(folder, "qc.json")


def minta_persetujuan(folder: Path) -> None:
    """Persetujuan 'manual' (bawaan): tunggu ✅ pemilik di Discord/panel. 'otomatis': langsung unggah."""
    if (folder / "youtube.json").exists() or (folder / "menunggu.json").exists():
        return
    if CONFIG.get("persetujuan", "manual") == "otomatis":
        if not TOKEN.exists():
            log("Belum terhubung ke YouTube (jalankan auth_youtube.py) — video tidak diunggah")
            return
        from unggah import unggah
        yt = unggah(folder)
        log(f"Terunggah (persetujuan otomatis): {yt['url']} tayang {yt['tayang']}")
        return
    from unggah import jam_tayang
    data = {"channel": CONFIG["channel"], "tayang": jam_tayang(CONFIG).isoformat(timespec="minutes"),
            "sejak": dt.datetime.now().isoformat(timespec="seconds")}
    (folder / "menunggu.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    log("Menunggu persetujuan pemilik (Discord / panel)")


def main() -> int:
    revisi = "--revisi" in ARGUMEN
    if revisi:
        i = ARGUMEN.index("--revisi")
        folder, alasan = Path(ARGUMEN[i + 1]).resolve(), ARGUMEN[i + 2]
        log(f"Revisi dari pemilik: {alasan}")
        (folder / "menunggu.json").unlink(missing_ok=True)
        (folder / "keputusan.json").unlink(missing_ok=True)
        hapus_mulai(folder, "qc.json")
    else:
        folder, alasan = HASIL / dt.date.today().isoformat(), ""
    folder.mkdir(parents=True, exist_ok=True)
    if "--ulang" in ARGUMEN:
        tahap = ARGUMEN[ARGUMEN.index("--ulang") + 1]
        hapus_mulai(folder, ULANG[tahap])
        log(f"Mengulang mulai tahap {tahap}")

    topik, riset = siapkan_turunan(folder) if CONFIG.get("induk") else siapkan_riset(folder)
    log(f"Topik: {topik}")
    buat_video(folder, topik, riset, alasan)
    if not (folder / "publikasi.json").exists():
        log(f"Publikasi: {siapkan_publikasi(folder)['judul']}")
    if not CONFIG.get("induk"):
        tandai(topik, "selesai")
    if "--tanpa-unggah" not in ARGUMEN:
        minta_persetujuan(folder)
    log(f"Selesai: {folder}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
```
<!-- /sisip -->

### 2. Penjadwal: `jadwal.py`

::: jalur windows
```powershell
notepad jadwal.py
```
:::

::: jalur mac vps
```laptop
nano jadwal.py
```
:::

<!-- sisip: jadwal.py -->
```buat jadwal.py
"""jadwal.py — penjadwal banyak channel. Dijalankan setiap 5 menit (bab 23); memulai produksi channel yang jam
produksinya sudah tiba hari ini, satu per satu.

Setiap channel (channel utama = config.json di kantor-mini, channel lain = kanal/<nama>/config.json) memakai:
    "jam_produksi": "05:00"           kapan produksi dimulai (kosong = channel ini tidak diatur jadwal.py)
    "hari": [0, 1, 2, 3, 4, 5, 6]     hari produksi, 0 = Senin (bawaan: setiap hari)

    python jadwal.py
"""
import datetime as dt
import json
import subprocess
import sys
import time
from pathlib import Path

DIR = Path(__file__).resolve().parent
KUNCI = DIR / "hasil" / ".produksi.lock"


def daftar_channel() -> list[tuple[str, Path]]:
    """[(nama, akar)] — '' = channel utama."""
    kanal = [("", DIR)] + [(p.name, p) for p in sorted((DIR / "kanal").glob("*")) if (p / "config.json").exists()]
    return [(n, a) for n, a in kanal if (a / "config.json").exists()]


def main() -> int:
    KUNCI.parent.mkdir(exist_ok=True)
    if KUNCI.exists() and time.time() - KUNCI.stat().st_mtime < 3 * 3600:
        return 0                                                  # produksi lain masih berjalan (kunci < 3 jam)
    sekarang = dt.datetime.now()
    for nama, akar in daftar_channel():
        cfg = json.loads((akar / "config.json").read_text(encoding="utf-8"))
        jam = cfg.get("jam_produksi")
        if not jam or sekarang.weekday() not in cfg.get("hari", range(7)) or sekarang.strftime("%H:%M") < jam:
            continue
        folder = akar / "hasil" / sekarang.date().isoformat()
        tanda = folder / ".dimulai"
        if tanda.exists():
            continue                                              # hari ini sudah pernah dimulai
        folder.mkdir(parents=True, exist_ok=True)
        tanda.write_text(sekarang.isoformat(timespec="seconds"), encoding="utf-8")
        KUNCI.write_text(nama or "utama", encoding="utf-8")
        try:
            with open(akar / "hasil" / "log.txt", "a", encoding="utf-8") as log:
                kode = subprocess.run([sys.executable, "produksi.py", *(["--kanal", nama] if nama else [])],
                                      cwd=DIR, stdout=log, stderr=subprocess.STDOUT, timeout=4 * 3600).returncode
            if kode == 3:
                tanda.unlink()                                    # menunggu channel induk: coba lagi 5 menit lagi
            elif kode == 0:
                for tugas in (["manajer.py", "laporan"], ["bersih.py"]):       # laporan harian + hemat disk
                    subprocess.run([sys.executable, *tugas, *(["--kanal", nama] if nama else [])], cwd=DIR,
                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=900)
        finally:
            KUNCI.unlink(missing_ok=True)
        return 0                                                  # satu produksi per putaran; sisanya 5 menit lagi
    return 0


if __name__ == "__main__":
    sys.exit(main())
```
<!-- /sisip -->

Pembungkusnya, yang menyiapkan Python dan daftar program sebelum menjalankan `jadwal.py`:

::: jalur windows
```powershell
notepad jadwal.cmd
```

<!-- sisip: jadwal.cmd -->
```buat jadwal.cmd
@echo off
rem jadwal.cmd — dijalankan setiap 5 menit oleh Task Scheduler (Windows). Bab 23.
cd /d "%~dp0"
if not exist hasil mkdir hasil
".venv\Scripts\python.exe" jadwal.py >> hasil\jadwal.log 2>&1
```
<!-- /sisip -->
:::

::: jalur mac vps
```laptop
nano jadwal.sh
```

<!-- sisip: jadwal.sh -->
```buat jadwal.sh
#!/usr/bin/env bash
# jadwal.sh — dijalankan setiap 5 menit oleh cron (Mac) / systemd (VPS). Bab 23–24.
cd "$(dirname "$0")" || exit 1
export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:$PATH"
mkdir -p hasil
.venv/bin/python jadwal.py >> hasil/jadwal.log 2>&1
```
<!-- /sisip -->

Izinkan file itu dijalankan:

```laptop
chmod +x jadwal.sh
```
:::

### 3. 🙋 Beri jam produksi pada channel utama

Buka `config.json` dan tambahkan baris ini (jangan lupa koma di akhir baris sebelumnya):

::: jalur windows
```powershell
notepad config.json
```
:::

::: jalur mac vps
```laptop
nano config.json
```
:::

```
  "jam_produksi": "05:00",
```

### 4. 🙋 Tambah channel baru

Contoh: channel kedua bernama **bumi**. Buat foldernya:

::: jalur windows
```powershell
mkdir kanal\bumi
```
:::

::: jalur mac
```mac
mkdir -p kanal/bumi
```
:::

::: jalur vps
```bash
mkdir -p kanal/bumi
```
:::

::: jalur windows
```powershell
notepad kanal\bumi\config.json
```
:::

::: jalur mac vps
```laptop
nano kanal/bumi/config.json
```
:::

Isi dengan pengaturan channel itu. Ubah nama, niche, warna, dan jamnya:

```
{
 "channel": "Bumi Ajaib",
 "niche": "fenomena alam yang menakjubkan dan jarang diketahui",
 "penonton": "umum, dewasa muda Indonesia",
 "bahasa": "Indonesia",
 "suara": "id-ID-GadisNeural",
 "suara_cadangan": "id-ID-ArdiNeural",
 "kecepatan_suara": "+8%",
 "warna": ["#052E16", "#14532D"],
 "aksen": "#4ADE80",
 "kategori": "24",
 "jam_produksi": "09:00",
 "jam_tayang": "19:00",
 "zona": "+07:00",
 "model": "sonnet",
 "persetujuan": "manual"
}
```

`topik.txt` boleh dikosongkan. Saat topiknya habis, agen riset menyusun 7 topik baru sesuai niche channel ini.

### 5. 🙋 Tambah channel turunan (bahasa lain)

Contoh: versi bahasa Inggris dari channel utama, bernama **english**.

::: jalur windows
```powershell
mkdir kanal\english
```
:::

::: jalur mac
```mac
mkdir -p kanal/english
```
:::

::: jalur vps
```bash
mkdir -p kanal/english
```
:::

::: jalur windows
```powershell
notepad kanal\english\config.json
```
:::

::: jalur mac vps
```laptop
nano kanal/english/config.json
```
:::

```
{
 "channel": "Happy Accidents",
 "niche": "inventions discovered by accident",
 "penonton": "general audience, English speakers",
 "bahasa": "English",
 "kode_bahasa": "en",
 "induk": "utama",
 "suara": "en-US-AndrewNeural",
 "suara_cadangan": "en-US-GuyNeural",
 "kecepatan_suara": "+5%",
 "aksen": "#FBBF24",
 "kategori": "24",
 "jam_produksi": "06:00",
 "jam_tayang": "20:00",
 "zona": "+07:00",
 "model": "sonnet",
 "persetujuan": "manual"
}
```

Kuncinya adalah `"induk"`: `"utama"` untuk channel utama, atau nama folder channel lain di `kanal/`. Bila induknya
belum lolos QC saat jam produksi tiba, turunan menunggu dan dicoba lagi 5 menit kemudian.

### 6. 🙋 Hubungkan YouTube setiap channel

Setiap channel punya izin YouTube sendiri. Saat Google meminta memilih akun atau channel, **pilih channel yang benar**.

::: jalur windows
```powershell
.venv\Scripts\python.exe auth_youtube.py --kanal bumi
```
:::

::: jalur mac
```mac
.venv/bin/python auth_youtube.py --kanal bumi
```
:::

::: jalur vps
```bash
.venv/bin/python auth_youtube.py --kanal bumi
```
:::

::: jalur windows
```powershell
.venv\Scripts\python.exe auth_youtube.py --kanal english
```
:::

::: jalur mac
```mac
.venv/bin/python auth_youtube.py --kanal english
```
:::

::: jalur vps
```bash
.venv/bin/python auth_youtube.py --kanal english
```
:::

Jalur VPS: jalankan perintah di atas di dalam sesi server yang dibuka dengan **terowongan** dari laptop, sama seperti di bab 11 langkah 6 (`ssh -i … -L 8080:localhost:8080 ubuntu@1.2.3.4`), lalu buka tautan yang muncul di browser laptop.

> **Lebih dari 6 unggahan sehari?** Buat proyek Google Cloud kedua (ulangi bab 11 langkah 1–5), lalu simpan
> `client_secret.json` milik proyek itu di folder channel yang ingin memakainya, misalnya `kanal/bumi/client_secret.json`.
> Hubungkan ulang channel itu. Unggahannya kini memakai kuota proyek kedua.

### 7. Uji channel baru dan turunan

::: jalur windows
```powershell
.venv\Scripts\python.exe produksi.py --kanal bumi --tanpa-unggah
```
:::

::: jalur mac
```mac
.venv/bin/python produksi.py --kanal bumi --tanpa-unggah
```
:::

::: jalur vps
```bash
.venv/bin/python produksi.py --kanal bumi --tanpa-unggah
```
:::

Turunan butuh video induk hari ini yang sudah lolos QC:

::: jalur windows
```powershell
.venv\Scripts\python.exe produksi.py --kanal english --tanpa-unggah
```
:::

::: jalur mac
```mac
.venv/bin/python produksi.py --kanal english --tanpa-unggah
```
:::

::: jalur vps
```bash
.venv/bin/python produksi.py --kanal english --tanpa-unggah
```
:::

```hasil
[06:00:02] english · Adaptasi naskah induk ke bahasa English
[06:01:40] english · Topik: Penisilin — jamur di cawan petri Alexander Fleming (1928)
[06:02:15] english · Suara: 112 kata, ±44 detik
[06:05:30] english · QC putaran 1: LOLOS
[06:06:02] english · Publikasi: The moldy mistake that saved millions 🦠
```

### 8. Ganti jadwal bab 12 dengan `jadwal.py`

Dari sekarang, `jadwal.py` yang memulai **semua** channel, termasuk channel utama. Jadwal lama dari bab 12 dihapus dan
diganti jadwal setiap 5 menit.

::: jalur windows
```powershell
Unregister-ScheduledTask -TaskName "Kantor AI Mini" -Confirm:$false
$aksi = New-ScheduledTaskAction -Execute "cmd.exe" -Argument "/c `"$HOME\kantor-mini\jadwal.cmd`""
$waktu = New-ScheduledTaskTrigger -Once -At 0:00 -RepetitionInterval (New-TimeSpan -Minutes 5)
$atur = New-ScheduledTaskSettingsSet -WakeToRun -StartWhenAvailable -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Hours 5)
Register-ScheduledTask -TaskName "Kantor AI Jadwal" -Action $aksi -Trigger $waktu -Settings $atur
```
:::

::: jalur mac
```mac
(crontab -l 2>/dev/null | grep -v kantor-mini; echo "*/5 * * * * $HOME/kantor-mini/jadwal.sh") | crontab -
crontab -l
```
:::

::: jalur vps
```bash
(crontab -l 2>/dev/null | grep -v kantor-mini; echo "*/5 * * * * $HOME/kantor-mini/jadwal.sh") | crontab -
crontab -l
```

Di bab 24, jadwal ini dipindah ke systemd supaya lebih tahan banting.
:::

> Baris bot Discord (bab 22, Mac) dan analis (bab 20) ikut terhapus oleh perintah di atas karena mengandung
> `kantor-mini`. Tambahkan lagi dengan perintah dari bab 20 langkah 8 dan bab 22 langkah 10.

## Cek berhasil

- `produksi.py --kanal bumi --tanpa-unggah` membuat video di `kanal/bumi/hasil/<tanggal>/`.
- `produksi.py --kanal english --tanpa-unggah` membuat versi bahasa Inggris dengan animasi yang sama dengan induknya.
- Besok, log `hasil/jadwal.log` tetap kosong (tanpa galat), dan setiap channel punya folder hasil hari itu.

## Kalau gagal

- **`Tidak ada …kanal/xxx/config.json`**: nama setelah `--kanal` harus sama persis dengan nama folder di `kanal/`.
- **`Video induk (utama) hari ini belum lolos QC`**: wajar bila induknya belum selesai. `jadwal.py` mencoba lagi
  otomatis.
- **`adaptasi punya 6 adegan, induk 7`**: agen penulis mengubah jumlah adegan. Jalankan ulang; ia diminta memperbaiki.
- **`quotaExceeded`** saat mengunggah: kuota YouTube proyek itu habis untuk hari ini. Unggahan bisa diulang besok dari
  panel (bab 24), atau pakai proyek Google Cloud kedua (langkah 6).
- **Satu channel tidak jalan hari ini**: lihat `kanal/<nama>/hasil/log.txt`. Untuk mengulang, hapus file
  `kanal/<nama>/hasil/<tanggal>/.dimulai`; `jadwal.py` memulainya lagi dalam 5 menit.

## Dari setup saya: versi tutorial vs versi lengkap

| | Versi tutorial | Setup pribadi saya |
|---|---|---|
| Pengaturan channel | File `config.json` per folder | Profil Channel di panel: niche, gaya, suara, jadwal per hari, aktif/jeda |
| Rencana | Topik saat habis | Kalender mingguan per channel yang bisa kamu geser, lewati, atau ganti topiknya |
| Mesin video | 1 template | 2 mesin (kartun dan film studio), dipilih per channel |

## Selanjutnya

Bab 24, bab terakhir: panel pemantauan di browser, layanan server yang menyala sendiri, dan cara pulih dari galat.
