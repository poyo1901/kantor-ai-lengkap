# 11 — Hubungkan YouTube

> **Setelah bab ini kamu bisa:**
> - menghubungkan kantor ke channel YouTube-mu;
> - mengunggah video sebagai **tersembunyi dengan jadwal tayang**, sehingga kamu bisa menontonnya dulu.
>
> **Kenapa penting:** Video yang belum kamu periksa tidak akan tayang sebelum jamnya. Kamu tetap pegang kendali.
>
> **Untuk AI yang memandu:** langkah 1–3 dilakukan pemakai di browser (Google Cloud). Pandu satu langkah per giliran
> dan minta tangkapan layar bila pemakai bingung. Jangan pernah meminta isi `client_secret.json` atau `yt-token.json`.

## Kenapa butuh Google Cloud?

Untuk mengunggah video lewat program (bukan lewat browser), YouTube meminta program kita **didaftarkan** di Google Cloud,
layanan Google untuk pengembang. Pendaftaran ini **gratis**, cukup dilakukan sekali, dan semuanya memakai akun Google
kamu sendiri. Hasil akhirnya adalah sebuah file kunci (`client_secret.json`) yang membuat program boleh meminta izin
unggah ke channel kamu.

## Langkah

### 1. 🙋 Buat proyek & nyalakan YouTube Data API

1. Buka **https://console.cloud.google.com** dan masuk dengan **akun Google pemilik channel**.
2. Bila diminta, centang persetujuan syarat layanan, lalu klik **Agree and continue**.
3. Di bagian atas, klik kotak **Select a project** (Pilih proyek) → **New project**.
   - **Project name:** `kantor-mini` → klik **Create**.
   - Tunggu beberapa detik, lalu pastikan nama proyek di atas sudah `kantor-mini`.

![Ilustrasi: membuat proyek baru bernama kantor-mini di Google Cloud](/aset/layar-b11-proyek.png)

4. Di kolom pencarian atas, ketik **YouTube Data API v3**, klik hasilnya, lalu klik **Enable** (Aktifkan).

![Ilustrasi: menyalakan YouTube Data API v3](/aset/layar-b11-api.png)

### 2. 🙋 Atur layar izin (Google Auth Platform)

1. Di kolom pencarian atas, ketik **Google Auth Platform**, lalu klik hasilnya → **Get started**.
2. Isi:
   - **App name:** `Kantor Mini`
   - **User support email:** email kamu → **Next**
   - **Audience:** pilih **External** → **Next**
   - **Contact information:** email kamu → **Next**
   - Centang persetujuan → **Continue** → **Create**
3. Klik menu **Branding** di kiri, lalu lengkapi (Google kini mewajibkannya sebelum app bisa di-*publish*):
   - **App logo:** **kosongkan** (logo membuat Google meminta verifikasi)
   - **Application home page:** `https://sharealles.web.id`
   - **Application privacy policy link:** `https://sharealles.web.id/privasi`
   - **Application terms of service link:** `https://sharealles.web.id/syarat`
   - **Authorized domains** → **Add domain:** `sharealles.web.id`
   - **Developer contact information:** email kamu
   - Klik **Save**, lalu muat ulang halaman (F5).
4. Klik menu **Audience** di kiri → **Publish app** → **Confirm**. Statusnya berubah menjadi **In production**.
   Tombolnya masih abu-abu dengan tulisan *"complete your configuration on the Branding page"*? Berarti ada isian
   Branding yang belum terisi atau belum di-**Save**.

![Ilustrasi: menu Audience, tombol Publish app](/aset/layar-b11-publish.png)

Langkah 3 dan 4 penting. Tanpa itu, izin unggah otomatis **kedaluwarsa setiap 7 hari**.

### 3. 🙋 Buat kunci untuk program (client)

1. Klik menu **Clients** di kiri → **Create client**.
2. **Application type:** pilih **Desktop app**. **Name:** `kantor-mini`. Klik **Create**.
3. Muncul jendela berisi kunci. Klik **Download JSON**. File bernama seperti
   `client_secret_1234-abcd.apps.googleusercontent.com.json` tersimpan di folder **Downloads**.

![Ilustrasi: membuat client Desktop app lalu mengunduh file JSON](/aset/layar-b11-client.png)

File ini rahasia. Jangan dibagikan atau ditempel di chat.

### 4. 🙋 Pindahkan file kunci ke folder kantor

::: jalur windows
```powershell
Move-Item "$HOME\Downloads\client_secret_*.json" "$HOME\kantor-mini\client_secret.json"
```
:::

::: jalur mac
```mac
mv ~/Downloads/client_secret_*.json ~/kantor-mini/client_secret.json
```
:::

::: jalur vps
Kirim file dari **laptop** ke server. Buka terminal baru **di laptop**, lalu jalankan sesuai laptop kamu (ganti
`ubuntu@1.2.3.4`):

```powershell
scp -i "$HOME\.ssh\kantor_mini" "$HOME\Downloads\client_secret_*.json" ubuntu@1.2.3.4:kantor-mini/client_secret.json
```

```mac
scp -i ~/.ssh/kantor_mini ~/Downloads/client_secret_*.json ubuntu@1.2.3.4:kantor-mini/client_secret.json
```

Bila PowerShell menolak tanda `*`, ketik nama file lengkapnya (lihat di folder Downloads).
:::

### 5. 🙋 Hubungkan channel kamu (sekali saja)

Program `auth_youtube.py` membuka halaman izin Google. Setelah kamu mengizinkan, program menyimpan **token** (izin
unggah) di `yt-token.json`.

Buat programnya dulu:

::: jalur windows
```powershell
notepad auth_youtube.py
```
:::

::: jalur mac
```mac
nano auth_youtube.py
```
:::

::: jalur vps
```bash
nano auth_youtube.py
```
:::

<!-- sisip: auth_youtube.py -->
```buat auth_youtube.py
"""auth_youtube.py — hubungkan channel YouTube sekali saja (menyimpan yt-token.json).

Butuh client_secret.json (Google Cloud → Credentials → OAuth client ID → Desktop app) di folder ini.
Di laptop: browser terbuka sendiri. Di VPS: buka terowongan dulu dari laptop
    ssh -L 8080:localhost:8080 <user>@<ip-vps>
lalu jalankan  python auth_youtube.py  dan buka tautan yang muncul di browser laptop.
"""
import os
from pathlib import Path

from google_auth_oauthlib.flow import InstalledAppFlow

DIR = Path(__file__).resolve().parent
IZIN = ["https://www.googleapis.com/auth/youtube.upload"]

flow = InstalledAppFlow.from_client_secrets_file(str(DIR / "client_secret.json"), scopes=IZIN)
DI_SERVER = bool(os.environ.get("SSH_CONNECTION"))   # lewat SSH = di VPS → tidak ada browser di mesin ini
cred = flow.run_local_server(host="localhost", port=8080, open_browser=not DI_SERVER, prompt="consent",
                             authorization_prompt_message="Buka tautan ini di browser laptop Anda:\n{url}\n",
                             success_message="Berhasil! Tab ini boleh ditutup.")
token = DIR / "yt-token.json"
token.write_text(cred.to_json(), encoding="utf-8")
os.chmod(token, 0o600)
print(f"Tersimpan: {token}")
```
<!-- /sisip -->

Lalu jalankan:

::: jalur windows
```powershell
.venv\Scripts\python.exe auth_youtube.py
```
:::

::: jalur mac
```mac
.venv/bin/python auth_youtube.py
```
:::

::: jalur vps
Google mengirim hasil izin ke alamat `localhost:8080` di **server**. Agar browser laptop bisa mencapainya, kita buka
"terowongan" dari laptop ke server. Di terminal **laptop**, masuk ke server dengan perintah khusus ini:

```powershell
ssh -i "$HOME\.ssh\kantor_mini" -L 8080:localhost:8080 ubuntu@1.2.3.4
```

```mac
ssh -i ~/.ssh/kantor_mini -L 8080:localhost:8080 ubuntu@1.2.3.4
```

Lalu, di dalam sesi server itu:

```bash
cd ~/kantor-mini && .venv/bin/python auth_youtube.py
```

Terminal menampilkan sebuah tautan. Salin dan buka di browser laptop.
:::

Di halaman Google:
1. Pilih **akun Google pemilik channel**.
2. Muncul peringatan *"Google hasn't verified this app"*. Ini normal, karena aplikasinya buatan kamu sendiri. Klik
   **Advanced** (Lanjutan) → **Go to Kantor Mini (unsafe)**.

![Ilustrasi: peringatan aplikasi belum diverifikasi, klik Advanced lalu Go to Kantor Mini](/aset/layar-b11-izin.png)
3. Centang izin **mengelola video YouTube** → **Continue**.
4. Muncul tulisan **"Berhasil! Tab ini boleh ditutup."**

```hasil
Tersimpan: ...\kantor-mini\yt-token.json
```


### 6. Unggah video buatan bab 10

Buat program unggahnya:

::: jalur windows
```powershell
notepad unggah.py
```
:::

::: jalur mac
```mac
nano unggah.py
```
:::

::: jalur vps
```bash
nano unggah.py
```
:::

<!-- sisip: unggah.py -->
```buat unggah.py
"""unggah.py — unggah video ke YouTube sebagai private + jadwal tayang (publishAt) di jam tayang berikutnya.

Selama belum tayang, video bisa ditonton di YouTube Studio. Bila tidak layak, ubah tanggalnya atau hapus.
Dipanggil oleh produksi.py, atau manual:  python unggah.py hasil/2026-10-27
"""
import datetime as dt
import json
import sys
from pathlib import Path

from google.auth.transport.requests import AuthorizedSession, Request
from google.oauth2.credentials import Credentials

DIR = Path(__file__).resolve().parent
TOKEN = DIR / "yt-token.json"


def sesi() -> AuthorizedSession:
    cred = Credentials.from_authorized_user_file(str(TOKEN))
    if not cred.valid:
        cred.refresh(Request())  # token akses berlaku 1 jam; refresh token dipakai untuk memperbarui
        TOKEN.write_text(cred.to_json(), encoding="utf-8")
    return AuthorizedSession(cred)


def jam_tayang(config: dict) -> dt.datetime:
    """Jam tayang berikutnya yang masih ≥ 30 menit dari sekarang (zona channel)."""
    zona = dt.timezone(dt.timedelta(hours=int(config["zona"][:3]), minutes=int(config["zona"][4:6])))
    sekarang = dt.datetime.now(zona)
    jam, menit = map(int, config["jam_tayang"].split(":"))
    t = sekarang.replace(hour=jam, minute=menit, second=0, microsecond=0)
    return t if t > sekarang + dt.timedelta(minutes=30) else t + dt.timedelta(days=1)


def unggah(folder: Path, naskah: dict, config: dict) -> dict:
    tayang = jam_tayang(config)
    body = {
        "snippet": {"title": naskah["judul"][:100], "description": naskah.get("deskripsi", "")[:4900],
                    "tags": naskah.get("tags", [])[:15], "categoryId": "27", "defaultLanguage": "id"},
        "status": {"privacyStatus": "private", "publishAt": tayang.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                   "selfDeclaredMadeForKids": False},
    }
    video = folder / "video.mp4"
    s = sesi()
    awal = s.post("https://www.googleapis.com/upload/youtube/v3/videos", params={"uploadType": "resumable", "part": "snippet,status"},
                  json=body, headers={"X-Upload-Content-Type": "video/mp4", "X-Upload-Content-Length": str(video.stat().st_size)})
    if awal.status_code >= 300:
        raise RuntimeError(f"YouTube menolak: HTTP {awal.status_code} {awal.text[:300]}")
    hasil = s.put(awal.headers["Location"], data=video.read_bytes(), headers={"Content-Type": "video/mp4"})
    if hasil.status_code not in (200, 201):
        raise RuntimeError(f"Unggah gagal: HTTP {hasil.status_code} {hasil.text[:300]}")
    vid = hasil.json()["id"]
    info = {"id": vid, "url": f"https://youtu.be/{vid}", "tayang": tayang.isoformat(timespec="minutes")}
    (folder / "youtube.json").write_text(json.dumps(info, ensure_ascii=False, indent=1), encoding="utf-8")
    return info


if __name__ == "__main__":
    cfg = json.loads((DIR / "config.json").read_text(encoding="utf-8"))
    f = Path(sys.argv[1])
    print(unggah(f, json.loads((f / "naskah.json").read_text(encoding="utf-8")), cfg))
```
<!-- /sisip -->

::: jalur windows
```powershell
.venv\Scripts\python.exe unggah.py "hasil\$(Get-Date -Format yyyy-MM-dd)"
```
:::

::: jalur mac
```mac
.venv/bin/python unggah.py "hasil/$(date +%F)"
```
:::

::: jalur vps
```bash
.venv/bin/python unggah.py "hasil/$(date +%F)"
```
:::

```hasil
{'id': 'aBcD1234xyz', 'url': 'https://youtu.be/aBcD1234xyz', 'tayang': '2026-11-09T17:00:00+07:00'}
```

Buka **https://studio.youtube.com → Konten**. Video kamu berstatus **Terjadwal** (*Scheduled*) pada jam tayang. Sampai
jam itu, video hanya bisa dilihat oleh kamu.

Mulai sekarang, `produksi.py` (tanpa `--tanpa-unggah`) langsung mengunggah setiap video setelah selesai dibuat.

## Cek berhasil

Kamu berhasil bila unggahan menampilkan `url: https://youtu.be/…` dan video itu muncul berstatus **Terjadwal** di
YouTube Studio.

## Kalau gagal

- **`client_secret.json` tidak ditemukan**: file kunci belum dipindahkan ke folder `kantor-mini` dengan nama tepat
  `client_secret.json`. Ulangi langkah 4.
- **`redirect_uri_mismatch` / halaman tidak terbuka setelah izin**: client dibuat dengan tipe *Web application*,
  bukan *Desktop app*. Buat client baru (langkah 3). Di VPS, pastikan terowongan `-L 8080:localhost:8080` aktif.
- **`access_denied`**: aplikasi belum di-*publish*. Ulangi langkah 2.3–2.4 (**Branding** lalu **Publish app**).
- **`quotaExceeded`**: kuota unggah harian proyek Google Cloud habis (±6 unggahan per hari). Coba lagi besok.
- **Video berstatus "private" tanpa jadwal**: jam tayang hari ini sudah lewat saat diunggah, atau channel belum
  diverifikasi. Atur jadwalnya manual di YouTube Studio. Lihat juga [99 — Masalah umum](../99-masalah-umum.md).

**Berikutnya:** [12 — Otomatis setiap hari](12-otomatis.md)
