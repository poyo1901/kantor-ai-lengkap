# 22 — Persetujuan dari HP: Tonton, Lalu Setujui atau Tolak

> **Setelah bab ini kamu bisa:**
> - menerima video di **Discord di HP** dengan tombol ✅ Setujui dan ❌ Tolak;
> - membuat tim memperbaiki video sendiri dari alasan tolak yang kamu tulis.
>
> **Kenapa penting:** Kamu bisa mengurus kantor dari mana saja, cukup dari HP.
>
> **Untuk AI yang memandu:** token bot adalah rahasia. Pemakai mengisinya sendiri di file `discord.json`. Jangan
> meminta pemakai menempelkan token di chat.

## Cara kerjanya

```
 produksi.py ── lolos QC + publikasi ──▶ menunggu.json ("menunggu persetujuan")
                                              │
 bot_discord.py (menyala terus, cek tiap 30 detik)
      └──▶ kirim video + tombol ke channel Discord kamu
              ├── [Setujui] ──▶ keputusan.json ──▶ unggah.py ──▶ "Terunggah: https://youtu.be/… tayang 17:00"
              └── [Tolak]   ──▶ isi alasan ──▶ produksi.py --revisi ──▶ QC membaca alasan kamu ──▶ agen yang
                                                tepat memperbaiki ──▶ video baru dikirim lagi
```

Hanya kamu yang bisa menekan tombol: bot menolak orang lain (dicek dari ID pengguna Discord kamu).

## Langkah

### 1. 🙋 Buat server Discord pribadi

1. Pasang Discord di HP dan laptop (gratis), lalu masuk.
2. Tekan **+** (Add a Server) → **Create My Own** → **For me and my friends**. Beri nama, misalnya *Kantor AI*.
3. Di server itu, buat channel teks baru bernama **persetujuan**.

### 2. 🙋 Buat bot

1. Buka [discord.com/developers/applications](https://discord.com/developers/applications) di browser laptop, masuk
   dengan akun Discord yang sama.
2. **New Application** → nama *Kantor AI* → **Create**.
3. Menu **Bot** → **Reset Token** → **Copy**. Simpan sementara di Notepad. **Token ini rahasia**, setara kata sandi bot.
   Jangan dibagikan ke siapa pun.

![Ilustrasi: menu Bot, tombol Reset Token](/aset/layar-b22-token.png)

4. Menu **OAuth2** → **URL Generator**: centang **bot**. Di *Bot Permissions* centang **Send Messages**, **Attach Files**,
   **Read Message History**, dan **View Channels**.
5. Salin URL di bagian bawah, buka di browser, pilih server *Kantor AI* → **Authorize**. Bot muncul di daftar anggota.

![Ilustrasi: OAuth2 URL Generator dengan centang bot dan empat izin](/aset/layar-b22-url.png)

### 3. 🙋 Ambil ID channel dan ID kamu

1. Di Discord: **Settings (⚙️) → Advanced → Developer Mode**: nyalakan.
2. Klik kanan channel **persetujuan** → **Copy Channel ID**. Ini `kanal_id`.
3. Klik kanan nama kamu di daftar anggota → **Copy User ID**. Ini `pemilik_id`.

![Ilustrasi: klik kanan channel persetujuan lalu Copy Channel ID](/aset/layar-b22-id.png)

### 4. 🙋 Simpan rahasia di `discord.json`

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
notepad discord.json
```
:::

::: jalur mac vps
```laptop
nano discord.json
```
:::

Ketik isinya seperti ini, dengan token dan ID kamu sendiri (ID ditulis tanpa tanda kutip):

```
{"token": "TEMPEL-TOKEN-BOT-DI-SINI", "kanal_id": 123456789012345678, "pemilik_id": 123456789012345678}
```

::: jalur mac vps
Setelah disimpan, kunci file itu supaya hanya kamu yang bisa membacanya:

```laptop
chmod 600 discord.json
```
:::

### 5. Pasang paket Discord

::: jalur windows
```powershell
notepad requirements.txt
```
Notepad membuka file lama. Tekan **Ctrl + A** (pilih semua), klik **Salin semua** di kotak hijau di bawah, kembali ke Notepad, tekan **Ctrl + V**. Isi lama langsung terganti. Simpan dengan **Ctrl + S**.
:::

::: jalur mac vps
Hapus file lama dulu, lalu buat lagi dengan isi baru:

```laptop
rm requirements.txt && nano requirements.txt
```
:::

<!-- sisip: requirements.txt -->
```buat requirements.txt
edge-tts==7.3.1
google-auth-oauthlib==1.5.0
requests
discord.py==2.5.2
```
<!-- /sisip -->

::: jalur windows
```powershell
.venv\Scripts\python.exe -m pip install -r requirements.txt
```
:::

::: jalur mac
```mac
.venv/bin/python -m pip install -r requirements.txt
```
:::

::: jalur vps
```bash
.venv/bin/python -m pip install -r requirements.txt
```
:::

### 6. Keputusan pemilik: `persetujuan.py`

Dipakai bersama oleh bot Discord dan panel web (bab 24), supaya satu video tidak bisa diputuskan dua kali.

::: jalur windows
```powershell
notepad persetujuan.py
```
:::

::: jalur mac vps
```laptop
nano persetujuan.py
```
:::

<!-- sisip: persetujuan.py -->
```buat persetujuan.py
"""persetujuan.py — keputusan pemilik atas video yang menunggu: setujui (diunggah) atau tolak (diperbaiki tim).

Dipakai bot Discord (bab 22) dan panel web (bab 24) — keduanya menulis ke file yang sama, jadi satu video tidak
bisa diputuskan dua kali.
"""
import datetime as dt
import json
import subprocess
import sys
from pathlib import Path

from agen import DIR


def semua_folder() -> list[Path]:
    """Folder hasil semua channel: hasil/<tanggal> dan kanal/<nama>/hasil/<tanggal>."""
    akar = [DIR / "hasil"] + sorted(p / "hasil" for p in (DIR / "kanal").glob("*") if (p / "config.json").exists())
    return sorted((f for a in akar if a.exists() for f in a.iterdir() if f.is_dir() and f.name[:2] == "20"),
                  key=lambda f: f.name)


def opsi_kanal(folder: Path) -> list[str]:
    """['--kanal', nama] untuk folder milik kanal/<nama>/, [] untuk channel utama."""
    bagian = folder.resolve().relative_to(DIR).parts
    return ["--kanal", bagian[1]] if bagian[0] == "kanal" else []


def status(folder: Path) -> str:
    if (folder / "youtube.json").exists():
        return "terunggah"
    if (folder / "keputusan.json").exists():
        return json.loads((folder / "keputusan.json").read_text(encoding="utf-8"))["keputusan"]
    if (folder / "menunggu.json").exists():
        return "menunggu"
    return "diproduksi"


def _catat(folder: Path, keputusan: str, oleh: str, alasan: str = "") -> None:
    data = {"keputusan": keputusan, "oleh": oleh, "alasan": alasan, "waktu": dt.datetime.now().isoformat(timespec="seconds")}
    (folder / "keputusan.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    with (folder / "keputusan-riwayat.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps(data, ensure_ascii=False) + "\n")


def setujui(folder: Path, oleh: str) -> str:
    """Catat persetujuan, lalu unggah ke YouTube. → pesan hasil."""
    if status(folder) != "menunggu":
        return f"Video ini sudah {status(folder)}."
    _catat(folder, "setuju", oleh)
    r = subprocess.run([sys.executable, "unggah.py", str(folder), *opsi_kanal(folder)], cwd=DIR, capture_output=True,
                       text=True, encoding="utf-8", errors="replace", timeout=1800)
    if r.returncode != 0:
        (folder / "keputusan.json").unlink()                # gagal unggah → kembali menunggu, bisa dicoba lagi
        return f"Gagal mengunggah: {(r.stderr or r.stdout).strip()[-300:]}"
    yt = json.loads((folder / "youtube.json").read_text(encoding="utf-8"))
    return f"Terunggah: {yt['url']} · tayang {yt['tayang']}"


def tolak(folder: Path, oleh: str, alasan: str) -> str:
    """Catat penolakan, lalu jalankan perbaikan di latar: QC membaca alasan Anda, agen yang tepat memperbaiki."""
    if status(folder) != "menunggu":
        return f"Video ini sudah {status(folder)}."
    _catat(folder, "tolak", oleh, alasan)
    with open(folder.parent / "log.txt", "a", encoding="utf-8") as log:
        subprocess.Popen([sys.executable, "produksi.py", "--revisi", str(folder), alasan, *opsi_kanal(folder)],
                         cwd=DIR, stdout=log, stderr=subprocess.STDOUT)
    return "Ditolak. Tim sedang memperbaiki, video baru akan dikirim lagi untuk Anda periksa."
```
<!-- /sisip -->

### 7. Bot Discord: `bot_discord.py`

::: jalur windows
```powershell
notepad bot_discord.py
```
:::

::: jalur mac vps
```laptop
nano bot_discord.py
```
:::

<!-- sisip: bot_discord.py -->
```buat bot_discord.py
"""bot_discord.py — persetujuan dari HP: kirim video yang lolos QC ke Discord dengan tombol ✅ Setujui / ❌ Tolak,
dan kirim laporan harian manajer. Harus terus menyala (bab 22: cara menjalankannya di laptop & VPS).

Butuh file discord.json di folder kantor-mini (jangan dibagikan ke siapa pun):
    {"token": "<token bot>", "kanal_id": 123456789012345678, "pemilik_id": 123456789012345678}

    python bot_discord.py
"""
import asyncio
import json
import subprocess
import sys
from pathlib import Path

import discord
from discord.ext import tasks

from agen import DIR
from persetujuan import semua_folder, setujui, status, tolak

RAHASIA = json.loads((DIR / "discord.json").read_text(encoding="utf-8"))
PEMILIK = int(RAHASIA.get("pemilik_id") or 0)
F_TERKIRIM = DIR / "hasil" / ".laporan-terkirim.json"
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

bot = discord.Client(intents=discord.Intents.default())


def rel(folder: Path) -> str:
    return folder.resolve().relative_to(DIR).as_posix()


def tombol(folder: Path) -> discord.ui.View:
    v = discord.ui.View(timeout=None)
    v.add_item(discord.ui.Button(label="Setujui", emoji="✅", style=discord.ButtonStyle.success, custom_id=f"setuju|{rel(folder)}"))
    v.add_item(discord.ui.Button(label="Tolak", emoji="❌", style=discord.ButtonStyle.danger, custom_id=f"tolak|{rel(folder)}"))
    return v


def kartu(folder: Path) -> str:
    baca = lambda n: json.loads((folder / n).read_text(encoding="utf-8")) if (folder / n).exists() else {}
    pub, qc, m = baca("publikasi.json"), baca("qc.json"), baca("menunggu.json")
    nilai = " · ".join(f"{k} {v}" for k, v in (qc.get("nilai") or {}).items())
    return (f"🎬 **{pub.get('judul', folder.name)}**\n{m.get('channel', '')} · {folder.name} · rencana tayang {m.get('tayang', '?')}\n"
            f"QC: {qc.get('hasil', '?')} ({nilai})" + (f"\nSaran QC: {qc['saran']}" if qc.get("saran") else ""))


def pratinjau(folder: Path) -> Path:
    """Video untuk ditonton di HP. Bila lebih dari 9 MB, dibuat versi 720p yang lebih kecil (pratinjau.mp4);
    video asli 1080p untuk YouTube tidak diubah."""
    asli = folder / "video.mp4"
    if asli.stat().st_size < 9 * 1024 * 1024:
        return asli
    kecil = folder / "pratinjau.mp4"
    if not kecil.exists():
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(asli), "-vf", "scale=720:-2", "-c:v", "libx264", "-crf", "30",
                        "-preset", "veryfast", "-c:a", "aac", "-b:a", "96k", "-movflags", "+faststart", str(kecil)], check=True)
    return kecil


@tasks.loop(seconds=30)
async def periksa():
    """Setiap 30 detik: kirim video baru yang menunggu persetujuan, dan laporan harian yang belum terkirim."""
    kanal = bot.get_channel(int(RAHASIA["kanal_id"])) or await bot.fetch_channel(int(RAHASIA["kanal_id"]))
    for folder in semua_folder():
        f = folder / "menunggu.json"
        if status(folder) != "menunggu" or json.loads(f.read_text(encoding="utf-8")).get("pesan"):
            continue
        video = await asyncio.to_thread(pratinjau, folder)
        berkas = [discord.File(video)] if video.stat().st_size < 10 * 1024 * 1024 else []   # batas lampiran Discord 10 MB
        pesan = await kanal.send(kartu(folder) + ("" if berkas else "\n(video terlalu besar, tonton di panel)"),
                                 files=berkas, view=tombol(folder))
        data = json.loads(f.read_text(encoding="utf-8"))
        f.write_text(json.dumps(dict(data, pesan=pesan.id), ensure_ascii=False, indent=1), encoding="utf-8")
    terkirim = set(json.loads(F_TERKIRIM.read_text(encoding="utf-8"))) if F_TERKIRIM.exists() else set()
    for lap in sorted(set(DIR.glob("hasil/laporan/harian-*.md")) | set(DIR.glob("kanal/*/hasil/laporan/harian-*.md"))):
        if rel(lap) not in terkirim:
            await kanal.send(lap.read_text(encoding="utf-8")[:1900])
            terkirim.add(rel(lap))
            F_TERKIRIM.write_text(json.dumps(sorted(terkirim)), encoding="utf-8")


class Alasan(discord.ui.Modal, title="Kenapa ditolak?"):
    alasan = discord.ui.TextInput(label="Apa yang harus diperbaiki?", style=discord.TextStyle.paragraph, max_length=500,
                                  placeholder="Contoh: hook kurang jelas; tokoh di adegan 3 salah, harusnya ilmuwan")

    def __init__(self, folder: Path):
        super().__init__()
        self.folder = folder

    async def on_submit(self, i: discord.Interaction):
        hasil = await asyncio.to_thread(tolak, self.folder, str(i.user), str(self.alasan))
        await i.response.edit_message(content=f"{i.message.content}\n\n❌ **{hasil}**\nAlasan: {self.alasan}", view=None)


@bot.event
async def on_interaction(i: discord.Interaction):
    if i.type != discord.InteractionType.component or "|" not in i.data.get("custom_id", ""):
        return
    if PEMILIK and i.user.id != PEMILIK:
        return await i.response.send_message("Hanya pemilik kantor yang boleh memutuskan.", ephemeral=True)
    aksi, r = i.data["custom_id"].split("|", 1)
    folder = (DIR / r).resolve()
    if DIR not in folder.parents or not (folder / "menunggu.json").exists():
        return await i.response.send_message("Video ini tidak ditemukan.", ephemeral=True)
    if aksi == "tolak":
        return await i.response.send_modal(Alasan(folder))
    await i.response.edit_message(content=f"{i.message.content}\n\n⏳ Disetujui {i.user} — mengunggah…", view=None)
    hasil = await asyncio.to_thread(setujui, folder, str(i.user))
    await i.edit_original_response(content=f"{i.message.content}\n\n✅ **{hasil}**")


@bot.event
async def on_ready():
    print(f"Bot Discord aktif sebagai {bot.user}. Menunggu video untuk disetujui…", flush=True)
    if not periksa.is_running():
        periksa.start()


if __name__ == "__main__":
    bot.run(RAHASIA["token"])
```
<!-- /sisip -->

### 8. Ganti `produksi.py`

Video yang lolos QC sekarang **menunggu persetujuan**, tidak langsung diunggah.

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

<!-- sisip: bab22/produksi.py -->
```buat produksi.py
"""produksi.py — satu video YouTube Short oleh tim agen. (Bagian 2, bab 22)

    python produksi.py                 … → publikasi → menunggu ✅ pemilik di Discord (atau langsung unggah bila
                                       "persetujuan": "otomatis" di config.json)
    python produksi.py --tanpa-unggah
    python produksi.py --revisi <folder> "<alasan>"   pemilik menolak: QC membaca alasannya, agen yang tepat memperbaiki

Setiap tahap menyimpan hasilnya ke file di hasil/<tanggal>/. Bila terhenti, menjalankan ulang melanjutkan dari tahap
terakhir yang sudah jadi.
"""
import datetime as dt
import json
import sys
from pathlib import Path

from editor_video import rancang_video, render_cerita
from pengaturan import ARGUMEN, CONFIG, HASIL, TOKEN, TOPIK
from penulis import tulis_naskah
from publisher import siapkan_publikasi
from qc import periksa
from riset import buat_paket, rencana
from suara import buat_suara

# urutan file hasil; "ulang dari X" = hapus file X dan semua sesudahnya
TAHAP = ["naskah.json", "pelafalan.json", "kata.json", "narasi.mp3", "visual.json", "props.json", "video.mp4",
         "qc.json", "publikasi.json", "menunggu.json", "keputusan.json"]


def log(teks: str) -> None:
    print(f"[{dt.datetime.now():%H:%M:%S}] {teks}", flush=True)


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
    if "--revisi" in ARGUMEN:
        i = ARGUMEN.index("--revisi")
        folder, alasan = Path(ARGUMEN[i + 1]).resolve(), ARGUMEN[i + 2]
        log(f"Revisi dari pemilik: {alasan}")
        (folder / "menunggu.json").unlink(missing_ok=True)
        (folder / "keputusan.json").unlink(missing_ok=True)
        hapus_mulai(folder, "qc.json")
    else:
        folder, alasan = HASIL / dt.date.today().isoformat(), ""
    folder.mkdir(parents=True, exist_ok=True)
    topik, riset = siapkan_riset(folder)
    log(f"Topik: {topik}")
    buat_video(folder, topik, riset, alasan)
    if not (folder / "publikasi.json").exists():
        log(f"Publikasi: {siapkan_publikasi(folder)['judul']}")
    tandai(topik, "selesai")
    if "--tanpa-unggah" not in ARGUMEN:
        minta_persetujuan(folder)
    log(f"Selesai: {folder}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
```
<!-- /sisip -->

Ingin tetap langsung unggah tanpa menunggu kamu? Tambahkan `"persetujuan": "otomatis",` di `config.json`. Bawaannya
`manual`.

### 9. Nyalakan bot dan uji

Jalankan bot di satu jendela terminal (biarkan terbuka):

::: jalur windows
```powershell
.venv\Scripts\python.exe bot_discord.py
```
:::

::: jalur mac
```mac
.venv/bin/python bot_discord.py
```
:::

::: jalur vps
```bash
.venv/bin/python bot_discord.py
```
:::

```hasil
Bot Discord aktif sebagai Kantor AI#1234. Menunggu video untuk disetujui…
```

Di jendela terminal **kedua**, jalankan produksi:

::: jalur windows
```powershell
.venv\Scripts\python.exe produksi.py
```
:::

::: jalur mac
```mac
.venv/bin/python produksi.py
```
:::

::: jalur vps
```bash
.venv/bin/python produksi.py
```
:::

```hasil
[05:16:10] Publikasi: Jamur nakal yang menyelamatkan jutaan nyawa 🦠
[05:16:11] Menunggu persetujuan pemilik (Discord / panel)
```

Dalam 30 detik, video muncul di channel **persetujuan** di HP kamu. Tonton, lalu tekan **✅ Setujui**. Pesannya
berubah menjadi "Terunggah: https://youtu.be/… · tayang …".

Coba juga **❌ Tolak** di produksi berikutnya: tulis alasan seperti "hook kurang jelas". Tim memperbaiki (5–15 menit),
lalu video baru dikirim untuk kamu periksa lagi.

### 10. Biarkan bot menyala terus

Bot harus menyala supaya tombol bekerja. Tutup jendela terminal bot dari langkah 9 (**Ctrl + C**), lalu:

::: jalur windows
Bot dijalankan otomatis setiap kali kamu masuk ke Windows:

```powershell
$aksi = New-ScheduledTaskAction -Execute "$HOME\kantor-mini\.venv\Scripts\pythonw.exe" -Argument "bot_discord.py" -WorkingDirectory "$HOME\kantor-mini"
$waktu = New-ScheduledTaskTrigger -AtLogOn
$atur = New-ScheduledTaskSettingsSet -RestartCount 99 -RestartInterval (New-TimeSpan -Minutes 1) -ExecutionTimeLimit 0
Register-ScheduledTask -TaskName "Kantor AI Bot" -Action $aksi -Trigger $waktu -Settings $atur
Start-ScheduledTask -TaskName "Kantor AI Bot"
```

`pythonw.exe` menjalankan bot tanpa jendela.
:::

::: jalur mac
Bot dijalankan otomatis setiap kali Mac menyala:

```mac
(crontab -l 2>/dev/null | grep -v bot_discord; echo "@reboot cd $HOME/kantor-mini && .venv/bin/python bot_discord.py >> hasil/bot.log 2>&1") | crontab -
cd ~/kantor-mini && nohup .venv/bin/python bot_discord.py >> hasil/bot.log 2>&1 &
```
:::

::: jalur vps
Pasang bot sebagai layanan systemd, yang menyala lagi sendiri bila berhenti atau server dinyalakan ulang:

```bash
mkdir -p layanan && nano layanan/kantor-bot.service
```

<!-- sisip: layanan/kantor-bot.service -->
```buat layanan/kantor-bot.service
# Bot Discord persetujuan (bab 22). Dipasang dengan: sed "s/BOS/$USER/g" layanan/kantor-bot.service | sudo tee /etc/systemd/system/kantor-bot.service
[Unit]
Description=Kantor AI - bot Discord persetujuan
After=network-online.target
Wants=network-online.target

[Service]
User=BOS
WorkingDirectory=/home/BOS/kantor-mini
Environment=PATH=/home/BOS/.local/bin:/usr/local/bin:/usr/bin:/bin
ExecStart=/home/BOS/kantor-mini/.venv/bin/python bot_discord.py
Restart=always
RestartSec=20

[Install]
WantedBy=multi-user.target
```
<!-- /sisip -->

```bash
sed "s/BOS/$USER/g" layanan/kantor-bot.service | sudo tee /etc/systemd/system/kantor-bot.service >/dev/null
sudo systemctl daemon-reload && sudo systemctl enable --now kantor-bot
systemctl status kantor-bot --no-pager
```
:::

## Cek berhasil

- Bot tampil **online** di daftar anggota server Discord.
- Video yang lolos QC muncul di channel persetujuan dengan tombol ✅ dan ❌.
- ✅ mengunggah video, ❌ meminta alasan lalu tim mengirim video perbaikan.
- Laporan harian manajer (bab 21) muncul di channel yang sama.

## Kalau gagal

- **`discord.errors.LoginFailure: Improper token`**: token salah atau sudah di-reset. Ulangi langkah 2 nomor 3, lalu
  perbarui `discord.json`.
- **`403 Forbidden … Missing Access`**: bot belum diundang ke server atau tidak boleh melihat channel itu. Ulangi
  langkah 2 nomor 4–5.
- **Video tidak muncul**: periksa bahwa bot menyala dan `kanal_id` benar. Video di atas 10 MB dikirim tanpa file
  (tonton di panel, bab 24).
- **"Hanya pemilik kantor yang boleh memutuskan"** saat kamu sendiri menekan: `pemilik_id` salah. Ulangi langkah 3
  nomor 3.
- **Laptop: tombol tidak bekerja saat laptop tidur**: bot ikut tidur. Untuk persetujuan kapan saja, pakai VPS.

## Dari setup saya: versi tutorial vs versi lengkap

| | Versi tutorial | Setup pribadi saya |
|---|---|---|
| Discord | Tombol ✅/❌ + laporan | + mengobrol dengan setiap agen, percakapan tim di channel #aktivitas, kartu hasil setiap tahap |
| Tolak | QC membaca alasan kamu | Manajer menentukan siapa yang memperbaiki dan melapor kembali |

## Selanjutnya

Bab 23: dari 1 menjadi beberapa video sehari, dengan banyak channel dan versi bahasa lain.
