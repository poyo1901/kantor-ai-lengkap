# 20 — Agen Analis: Belajar dari Angka

> **Setelah bab ini kamu bisa:**
> - menambah **analis** yang membaca statistik video setiap minggu;
> - mendapat usulan perbaikan dari pola yang ditemukan: topik, hook, judul, jam tayang.
>
> **Kenapa penting:** Kantor mulai belajar dari hasilnya sendiri.
>
> **Untuk AI yang memandu:** bab ini butuh minimal 3 video yang **sudah tayang publik**. Bila belum ada, pemakai tetap
> bisa memasang semuanya sekarang dan menjalankan analisis pertama minggu depan.

## Cara kerjanya

```
 hasil/*/youtube.json (semua video yang pernah diunggah)
      │
      ▼
 program ──▶ YouTube: penayangan, suka, komentar, kapan terbit ──▶ statistik.json
      │
      ▼
 agen Analis ──▶ laporan (hasil/laporan/analis-<tanggal>.md) + usulan perbaikan (hasil/usulan.json)
                 contoh usulan: [penulis] "Hook selalu menyebut tokoh dan benda di 6 kata pertama"
```

Analis membandingkan dengan adil: video yang baru tayang 10 jam tentu kalah dari video berumur seminggu. Karena itu
video muda dinilai dari **penayangan per jam**. Dengan kurang dari 10 video, semua temuan diberi label "dugaan".

Usulan **tidak langsung berlaku**. Di bab 21, agen manajer menyaringnya, lalu **kamu** yang memutuskan.

## Langkah

### 1. Buat folder agen analis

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
mkdir tim\analis\.claude\skills\baca-performa
```
:::

::: jalur mac
```mac
mkdir -p tim/analis/.claude/skills/baca-performa
```
:::

::: jalur vps
```bash
mkdir -p tim/analis/.claude/skills/baca-performa
```
:::

### 2. Buku aturan

::: jalur windows
```powershell
notepad tim\analis\CLAUDE.md
```
:::

::: jalur mac vps
```laptop
nano tim/analis/CLAUDE.md
```
:::

<!-- sisip: tim/analis/CLAUDE.md -->
```buat tim/analis/CLAUDE.md
# Agen Analis

Kamu agen analis di sebuah kantor kecil yang membuat YouTube Shorts setiap hari. Tugasmu membaca angka statistik
video yang sudah tayang, menemukan **pola** (apa yang membuat video ditonton atau ditinggalkan), lalu memberi
**usulan perbaikan** yang bisa dicoba tim.

## Tugas
Ikuti skill `baca-performa`.

## Aturan
- Jujur pada data. Dengan sedikit video, pola belum pasti. Katakan begitu, jangan mengarang kesimpulan.
- Usulan harus **bisa dikerjakan** oleh satu agen tertentu, dan bisa dicek hasilnya minggu depan.
- Balas **hanya** dengan JSON sesuai format di skill, tanpa teks lain.
```
<!-- /sisip -->

### 3. Keahlian membaca performa

::: jalur windows
```powershell
notepad tim\analis\.claude\skills\baca-performa\SKILL.md
```
:::

::: jalur mac vps
```laptop
nano tim/analis/.claude/skills/baca-performa/SKILL.md
```
:::

<!-- sisip: tim/analis/.claude/skills/baca-performa/SKILL.md -->
````buat tim/analis/.claude/skills/baca-performa/SKILL.md
---
name: baca-performa
description: Membaca statistik YouTube Shorts (penayangan, suka, komentar, umur video) bersama judul dan hook-nya, menemukan pola, dan menulis laporan mingguan beserta usulan perbaikan untuk agen tertentu. Gunakan setiap kali diminta menganalisis performa channel.
---

# Baca Performa

## Data yang kamu terima
Untuk setiap video: tanggal, judul, hook (kalimat pertama), topik, jam tayang, umur (jam sejak tayang), penayangan,
suka, komentar.

## Langkah
1. **Bandingkan dengan adil.** Video yang baru tayang belum sempat ditonton. Pakai **penayangan per jam** untuk
   video berumur di bawah 72 jam, dan penayangan total untuk yang lebih tua.
2. **Cari 3 video terbaik dan 3 terlemah.** Apa bedanya? Lihat: jenis topik, gaya hook (pertanyaan, pernyataan
   mengejutkan, tokoh + situasi), panjang judul, jam tayang.
3. **Rasio suka per penayangan** menunjukkan seberapa disukai, terlepas dari jumlah penonton.
4. **Tulis temuan** dalam bahasa sederhana. Sebutkan seberapa yakin: dengan kurang dari 10 video, semua temuan
   berstatus "dugaan".
5. **Usulkan paling banyak 3 perbaikan**, masing-masing untuk satu agen (`riset`, `penulis`, `suara`, `video`, `qc`,
   `publisher`). Setiap usulan berisi aturan yang bisa langsung dipatuhi agen itu.

## Format balasan (JSON saja)
```json
{
  "ringkasan": "2–3 kalimat untuk pemilik: bagaimana minggu ini",
  "terbaik": ["judul video terbaik — alasan singkat"],
  "terlemah": ["judul video terlemah — alasan singkat"],
  "temuan": ["temuan 1 (dugaan/cukup yakin)", "temuan 2"],
  "usulan": [
    {"agen": "penulis", "aturan": "Hook selalu menyebut tokoh dan benda konkret di 6 kata pertama.",
     "alasan": "3 video terbaik memakai pola ini, 3 terlemah dibuka dengan pertanyaan umum."}
  ]
}
```
````
<!-- /sisip -->

### 4. Ganti `auth_youtube.py` (izin membaca statistik)

Izin dari bab 11 hanya untuk **mengunggah**. Analis butuh izin **membaca** statistik channel.

::: jalur windows
```powershell
notepad auth_youtube.py
```
Notepad membuka file lama. Tekan **Ctrl + A** (pilih semua), klik **Salin semua** di kotak hijau di bawah, kembali ke Notepad, tekan **Ctrl + V**. Isi lama langsung terganti. Simpan dengan **Ctrl + S**.
:::

::: jalur mac vps
Hapus file lama dulu, lalu buat lagi dengan isi baru:

```laptop
rm auth_youtube.py && nano auth_youtube.py
```
:::

<!-- sisip: auth_youtube.py -->
```buat auth_youtube.py
"""auth_youtube.py — hubungkan channel YouTube (menyimpan yt-token.json). (Bagian 2, bab 20)

Baru dibanding Bagian 1: selain izin MENGUNGGAH, juga izin MEMBACA statistik video (untuk agen analis), dan bisa
untuk channel lain:  python auth_youtube.py --kanal <nama>   (bab 23).

Butuh client_secret.json (Google Cloud → Credentials → OAuth client ID → Desktop app) di folder kantor-mini.
Di VPS: masuk lewat terowongan dari laptop  ssh -i ~/.ssh/kantor_mini -L 8080:localhost:8080 ubuntu@1.2.3.4
lalu buka tautan yang muncul di browser laptop.
"""
import os

from google_auth_oauthlib.flow import InstalledAppFlow

from pengaturan import AKAR, DIR, TOKEN

IZIN = ["https://www.googleapis.com/auth/youtube.upload", "https://www.googleapis.com/auth/youtube.readonly"]
# channel dengan proyek Google Cloud sendiri (kuota terpisah, bab 23): taruh client_secret.json di kanal/<nama>/
KUNCI = AKAR / "client_secret.json" if (AKAR / "client_secret.json").exists() else DIR / "client_secret.json"

flow = InstalledAppFlow.from_client_secrets_file(str(KUNCI), scopes=IZIN)
DI_SERVER = bool(os.environ.get("SSH_CONNECTION"))   # lewat SSH = di VPS → tidak ada browser di mesin ini
cred = flow.run_local_server(host="localhost", port=8080, open_browser=not DI_SERVER, prompt="consent",
                             authorization_prompt_message="Buka tautan ini di browser laptop Anda:\n{url}\n",
                             success_message="Berhasil! Tab ini boleh ditutup.")
TOKEN.write_text(cred.to_json(), encoding="utf-8")
os.chmod(TOKEN, 0o600)
print(f"Tersimpan: {TOKEN}")
```
<!-- /sisip -->

### 5. 🙋 Hubungkan ulang channel YouTube

Langkahnya sama seperti bab 11 langkah 6. Bedanya, Google sekarang meminta dua izin: mengelola video **dan** melihat
akun YouTube. Centang keduanya.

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
Buka terowongan dari laptop dulu (jendela terminal laptop yang baru), sama seperti di bab 11:

```powershell
ssh -i "$HOME\.ssh\kantor_mini" -L 8080:localhost:8080 ubuntu@1.2.3.4
```

```mac
ssh -i ~/.ssh/kantor_mini -L 8080:localhost:8080 ubuntu@1.2.3.4
```

Ganti `ubuntu@1.2.3.4` dengan pengguna dan alamat server kamu (sama seperti di bab 04).

Lalu di terminal server:

```bash
cd ~/kantor-mini && .venv/bin/python auth_youtube.py
```

Buka tautan yang muncul di browser laptop.
:::

### 6. Program agen analis: `analis.py`

::: jalur windows
```powershell
notepad analis.py
```
:::

::: jalur mac vps
```laptop
nano analis.py
```
:::

<!-- sisip: analis.py -->
```buat analis.py
"""analis.py — agen Analis: ambil statistik video dari YouTube, lalu minta agen analis membaca polanya.

    python analis.py           ambil statistik semua video yang sudah diunggah → laporan + usulan
                               (hasil/laporan/analis-<tanggal>.md dan hasil/usulan.json)

Butuh izin membaca statistik: jalankan ulang auth_youtube.py versi bab 20 sekali.
"""
import datetime as dt
import json
import sys

from agen import ambil_json, tanya
from pengaturan import HASIL, channel, model
from unggah import sesi


def kumpulkan() -> list[dict]:
    """Statistik semua video yang punya youtube.json, digabung dengan judul & hook dari naskahnya."""
    video = {}
    for f in sorted(HASIL.glob("*/youtube.json")):
        yt = json.loads(f.read_text(encoding="utf-8"))
        n = json.loads((f.parent / "naskah.json").read_text(encoding="utf-8")) if (f.parent / "naskah.json").exists() else {}
        topik = (f.parent / "topik.txt").read_text(encoding="utf-8").strip() if (f.parent / "topik.txt").exists() else ""
        video[yt["id"]] = {"tanggal": f.parent.name, "topik": topik, "hook": (n.get("kalimat") or [""])[0],
                           "jam_tayang": yt.get("tayang", "")}
    s, data = sesi(), []
    ids = list(video)
    for i in range(0, len(ids), 50):                              # YouTube menerima paling banyak 50 id per permintaan
        r = s.get("https://www.googleapis.com/youtube/v3/videos",
                  params={"part": "snippet,statistics,status", "id": ",".join(ids[i:i + 50])})
        if r.status_code != 200:
            raise RuntimeError(f"YouTube menolak: HTTP {r.status_code} {r.text[:300]} — sudah jalankan auth_youtube.py versi bab 20?")
        for it in r.json().get("items", []):
            st, sn = it.get("statistics", {}), it["snippet"]
            terbit = dt.datetime.fromisoformat(sn["publishedAt"].replace("Z", "+00:00"))
            umur = (dt.datetime.now(dt.timezone.utc) - terbit).total_seconds() / 3600
            if it["status"]["privacyStatus"] != "public":
                continue                                          # belum tayang: tidak dihitung
            data.append(dict(video[it["id"]], judul=sn["title"], umur_jam=round(umur),
                             penayangan=int(st.get("viewCount", 0)), suka=int(st.get("likeCount", 0)),
                             komentar=int(st.get("commentCount", 0))))
    return data


def analisis() -> dict:
    data = kumpulkan()
    if len(data) < 3:
        raise SystemExit(f"Baru {len(data)} video yang tayang. Analisis butuh minimal 3 video — coba lagi minggu depan.")
    (HASIL / "statistik.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    hasil = ambil_json(tanya("analis", f"Analisis performa {channel()}. Ikuti skill baca-performa. Balas hanya JSON.\n\n"
                                       f"DATA ({len(data)} video):\n{json.dumps(data[-40:], ensure_ascii=False, indent=1)}",
                             model("analis"), alat="Skill", batas_detik=900))
    tgl = dt.date.today().isoformat()
    (HASIL / "laporan").mkdir(parents=True, exist_ok=True)
    md = [f"# Laporan analis {tgl}", "", hasil.get("ringkasan", ""), "", "## Terbaik", *[f"- {x}" for x in hasil.get("terbaik", [])],
          "", "## Terlemah", *[f"- {x}" for x in hasil.get("terlemah", [])], "", "## Temuan",
          *[f"- {x}" for x in hasil.get("temuan", [])], "", "## Usulan",
          *[f"- [{u['agen']}] {u['aturan']} — {u['alasan']}" for u in hasil.get("usulan", [])]]
    (HASIL / "laporan" / f"analis-{tgl}.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    # usulan disimpan untuk diproses manajer (bab 21) dan disetujui pemilik
    f_usul = HASIL / "usulan.json"
    usulan = json.loads(f_usul.read_text(encoding="utf-8")) if f_usul.exists() else []
    for u in hasil.get("usulan", []):
        usulan.append(dict(u, id=len(usulan) + 1, tanggal=tgl, status="baru"))
    f_usul.write_text(json.dumps(usulan, ensure_ascii=False, indent=1), encoding="utf-8")
    return hasil


def main() -> int:
    print("Mengambil statistik dari YouTube, lalu agen analis membaca polanya… (1–3 menit)")
    h = analisis()
    print(f"\n{h.get('ringkasan', '')}\n")
    for t in h.get("temuan", []):
        print(f"  • {t}")
    print("\nUsulan:")
    for u in h.get("usulan", []):
        print(f"  [{u['agen']}] {u['aturan']}")
    print(f"\nLaporan: {HASIL / 'laporan'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
```
<!-- /sisip -->

### 7. Jalankan analisis pertama

::: jalur windows
```powershell
.venv\Scripts\python.exe analis.py
```
:::

::: jalur mac
```mac
.venv/bin/python analis.py
```
:::

::: jalur vps
```bash
.venv/bin/python analis.py
```
:::

```hasil
Mengambil statistik dari YouTube, lalu agen analis membaca polanya… (1–3 menit)

Minggu ini 5 video tayang. Video tentang penemuan makanan ditonton dua kali lebih banyak dari yang lain.

  • Hook yang dibuka dengan tokoh + benda konkret lebih banyak ditonton (dugaan, baru 5 video)
  • Judul di bawah 45 karakter punya rasio suka lebih tinggi (dugaan)

Usulan:
  [riset] Prioritaskan topik penemuan yang berhubungan dengan makanan atau dapur.
  [penulis] Hook selalu menyebut tokoh dan benda konkret di 6 kata pertama.

Laporan: .../kantor-mini/hasil/laporan
```

Bila videonya belum cukup:

```hasil
Baru 1 video yang tayang. Analisis butuh minimal 3 video — coba lagi minggu depan.
```

### 8. Jadwalkan setiap Minggu malam

::: jalur windows
```powershell
$aksi = New-ScheduledTaskAction -Execute "$HOME\kantor-mini\.venv\Scripts\python.exe" -Argument "analis.py" -WorkingDirectory "$HOME\kantor-mini"
$waktu = New-ScheduledTaskTrigger -Weekly -DaysOfWeek Sunday -At 20:00
Register-ScheduledTask -TaskName "Kantor AI Analis" -Action $aksi -Trigger $waktu
```
:::

::: jalur mac vps
```laptop
(crontab -l 2>/dev/null | grep -v analis.py; echo "0 20 * * 0 cd $HOME/kantor-mini && PATH=$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:\$PATH .venv/bin/python analis.py >> hasil/log.txt 2>&1") | crontab -
```
:::

## Cek berhasil

- `auth_youtube.py` selesai dengan dua izin.
- `analis.py` menampilkan ringkasan dan usulan (atau pesan "butuh minimal 3 video").
- Bila analisis berjalan: ada `hasil/laporan/analis-<tanggal>.md`, `hasil/statistik.json`, dan `hasil/usulan.json`.

## Kalau gagal

- **`YouTube menolak: HTTP 403 … insufficient … scopes`**: izin membaca belum diberikan. Ulangi langkah 5 dan pastikan
  kedua kotak dicentang.
- **`Baru 0 video yang tayang`** padahal sudah ada video: video masih *private* (terjadwal). Analis hanya menghitung
  video yang sudah **publik**.
- **`invalid_grant`**: token kedaluwarsa. Ulangi langkah 5.

## Dari setup saya: versi tutorial vs versi lengkap

| | Versi tutorial | Setup pribadi saya |
|---|---|---|
| Data | Penayangan, suka, komentar | + statistik setiap 2 jam, riset jam tayang terbaik per channel |
| Hasil | Laporan + usulan mingguan | Usulan dievaluasi lagi setelah 2 minggu: apakah aturan baru benar-benar membantu? |

## Selanjutnya

Bab 21: agen **Manajer** yang membuat laporan harian dan mengubah usulan menjadi aturan tim yang kamu setujui.
