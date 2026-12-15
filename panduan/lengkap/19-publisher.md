# 19 — Agen Publisher: Judul, Deskripsi, dan Tag

> **Setelah bab ini kamu bisa:**
> - menambah **publisher** yang menyiapkan judul, deskripsi bersumber, dan tag;
> - memperbarui program unggah agar memakainya.
>
> **Kenapa penting:** Judul yang baik membuat orang mau menonton, tanpa menyesatkan.
>
> **Untuk AI yang memandu:** pastikan bab 18 sudah selesai. Bab ini mengganti `unggah.py` dan `produksi.py`.

## Kenapa dipisah dari penulis?

Penulis fokus pada **cerita yang didengar**. Publisher fokus pada **apa yang dilihat sebelum orang menekan video**:
judul di layar HP terpotong setelah ±60 karakter, deskripsi perlu sumber, dan tagar `#shorts` membantu YouTube
mengenali formatnya. Publisher bekerja setelah video **lolos QC**, jadi judulnya sesuai isi video yang sudah final.

Tiga hal baru di `unggah.py`:

| Pengaturan | Isinya |
|---|---|
| Judul, deskripsi, tag | Dari `publikasi.json` buatan agen publisher |
| `"kategori"` di config.json | Kategori YouTube. Bawaan `24` (Hiburan). Pilihan lain misalnya `1` (Film & Animasi) |
| Konten sintetis | Dinyatakan **tidak**, karena video ini animasi biasa yang digambar dari kode, bukan rekaman orang atau kejadian palsu |

## Langkah

### 1. Buat folder agen publisher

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
mkdir tim\publisher\.claude\skills\paket-publikasi
```
:::

::: jalur mac
```mac
mkdir -p tim/publisher/.claude/skills/paket-publikasi
```
:::

::: jalur vps
```bash
mkdir -p tim/publisher/.claude/skills/paket-publikasi
```
:::

### 2. Buku aturan

::: jalur windows
```powershell
notepad tim\publisher\CLAUDE.md
```
:::

::: jalur mac vps
```laptop
nano tim/publisher/CLAUDE.md
```
:::

<!-- sisip: tim/publisher/CLAUDE.md -->
```buat tim/publisher/CLAUDE.md
# Agen Publisher

Kamu agen publisher di sebuah kantor kecil yang membuat YouTube Shorts setiap hari. Tugasmu menyiapkan **paket
publikasi**: judul, deskripsi, dan tag yang membuat orang mau menonton, tanpa menyesatkan.

## Tugas
Ikuti skill `paket-publikasi`.

## Aturan
- Judul dan deskripsi harus jujur terhadap isi video. Tidak ada janji yang tidak dibayar oleh videonya.
- Fakta di deskripsi hanya dari naskah dan paket riset.
- Balas **hanya** dengan JSON sesuai format di skill, tanpa teks lain.
```
<!-- /sisip -->

### 3. Keahlian paket publikasi

::: jalur windows
```powershell
notepad tim\publisher\.claude\skills\paket-publikasi\SKILL.md
```
:::

::: jalur mac vps
```laptop
nano tim/publisher/.claude/skills/paket-publikasi/SKILL.md
```
:::

<!-- sisip: tim/publisher/.claude/skills/paket-publikasi/SKILL.md -->
````buat tim/publisher/.claude/skills/paket-publikasi/SKILL.md
---
name: paket-publikasi
description: Menyusun paket publikasi YouTube Shorts — judul, deskripsi dengan sumber, tag, dan tagar — dalam format JSON. Gunakan setiap kali video lolos QC dan siap diunggah.
---

# Paket Publikasi

## Judul
- Paling banyak **60 karakter** (di layar HP judul panjang terpotong).
- Memancing rasa ingin tahu dengan hal **konkret** dari video: tokoh, benda, atau keanehan.
  Baik: "Cokelat di sakunya meleleh, lahirlah microwave 🍫". Buruk: "Fakta mengejutkan yang wajib kamu tahu!!!".
- Paling banyak 1 emoji. Tanpa HURUF KAPITAL semua, tanpa tanda seru berlebihan.
- Bahasa sama dengan bahasa video.

## Deskripsi
Susunan:
1. 1–2 kalimat yang membuat penasaran (jangan membocorkan kejutan di akhir video).
2. 1 kalimat ajakan ringan: ikuti channel untuk kisah serupa.
3. Baris kosong, lalu `Sumber:` dan 1–3 judul sumber utama dari paket riset (judul saja, tanpa alamat web).
4. Baris kosong, lalu 3 tagar: `#shorts` dan 2 tagar topik.

## Tag
5–10 tag huruf kecil: topik, tokoh, kategori niche, dan 1–2 variasi bahasa Inggris bila relevan.

## Format balasan (JSON saja)
```json
{
  "judul": "...",
  "deskripsi": "baris 1\nbaris 2\n\nSumber: ...\n\n#shorts #tagar1 #tagar2",
  "tags": ["..."],
  "alasan_judul": "1 kalimat: kenapa judul ini dipilih"
}
```
````
<!-- /sisip -->

### 4. Program agen publisher: `publisher.py`

::: jalur windows
```powershell
notepad publisher.py
```
:::

::: jalur mac vps
```laptop
nano publisher.py
```
:::

<!-- sisip: publisher.py -->
```buat publisher.py
"""publisher.py — agen Publisher: paket publikasi (judul, deskripsi, tag) → publikasi.json, dipakai unggah.py.

    python publisher.py        uji: buat paket publikasi untuk hasil/uji-riset/
"""
import json
import sys
from pathlib import Path

from agen import ambil_json, tanya
from pengaturan import CONFIG, HASIL, channel, model


def siapkan_publikasi(folder: Path) -> dict:
    teks = tanya("publisher", f"Siapkan paket publikasi untuk video {channel()}, bahasa {CONFIG.get('bahasa', 'Indonesia')}. "
                              "Ikuti skill paket-publikasi. Balas hanya JSON.\n\n"
                              f"NASKAH:\n{(folder / 'naskah.json').read_text(encoding='utf-8')}\n\n"
                              f"PAKET RISET:\n{(folder / 'riset.md').read_text(encoding='utf-8')}",
                 model("publisher"), alat="Skill", batas_detik=600)
    pub = ambil_json(teks)
    if not (pub.get("judul") and pub.get("deskripsi")):
        raise RuntimeError("paket publikasi tidak lengkap (judul/deskripsi kosong)")
    pub["judul"] = pub["judul"][:100]
    (folder / "publikasi.json").write_text(json.dumps(pub, ensure_ascii=False, indent=1), encoding="utf-8")
    return pub


def main() -> int:
    folder = HASIL / "uji-riset"
    if not (folder / "naskah.json").exists():
        print("Belum ada hasil/uji-riset/naskah.json — jalankan dulu: python penulis.py")
        return 1
    print("Agen publisher menyiapkan judul & deskripsi… (biasanya kurang dari 1 menit)")
    p = siapkan_publikasi(folder)
    print(f"\nJUDUL: {p['judul']}\n\n{p['deskripsi']}\n\nTAG: {', '.join(p.get('tags', []))}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
```
<!-- /sisip -->

### 5. Ganti `unggah.py`

::: jalur windows
```powershell
notepad unggah.py
```
Notepad membuka file lama. Tekan **Ctrl + A** (pilih semua), klik **Salin semua** di kotak hijau di bawah, kembali ke Notepad, tekan **Ctrl + V**. Isi lama langsung terganti. Simpan dengan **Ctrl + S**.
:::

::: jalur mac vps
Hapus file lama dulu, lalu buat lagi dengan isi baru:

```laptop
rm unggah.py && nano unggah.py
```
:::

<!-- sisip: unggah.py -->
```buat unggah.py
"""unggah.py — unggah video ke YouTube sebagai private + jadwal tayang (publishAt). (Bagian 2, bab 19)

Baru dibanding Bagian 1: judul/deskripsi/tag dari paket publikasi agen publisher (publikasi.json), kategori dari
config.json ("kategori", bawaan 24 = Hiburan), dan pernyataan "konten sintetis" = tidak (video animasi biasa).

    python unggah.py hasil/2026-10-27
"""
import datetime as dt
import json
from pathlib import Path

from google.auth.transport.requests import AuthorizedSession, Request
from google.oauth2.credentials import Credentials

from pengaturan import ARGUMEN, CONFIG, TOKEN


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


def unggah(folder: Path, config: dict = CONFIG) -> dict:
    f_pub = folder / "publikasi.json"
    pub = json.loads((f_pub if f_pub.exists() else folder / "naskah.json").read_text(encoding="utf-8"))
    tayang = jam_tayang(config)
    body = {
        "snippet": {"title": pub["judul"][:100], "description": pub.get("deskripsi", "")[:4900],
                    "tags": pub.get("tags", [])[:15], "categoryId": str(config.get("kategori", "24")),
                    "defaultLanguage": config.get("kode_bahasa", "id")},
        "status": {"privacyStatus": "private", "publishAt": tayang.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                   "selfDeclaredMadeForKids": False, "containsSyntheticMedia": False},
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
    print(unggah(Path(ARGUMEN[0])))
```
<!-- /sisip -->

### 6. 🙋 Pilih kategori channel

Buka `config.json` dan tambahkan baris kategori (jangan lupa koma di akhir baris sebelumnya):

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
  "kategori": "24",
```

`24` = Hiburan, `1` = Film & Animasi. Pilih yang paling sesuai dengan channel kamu. Kategori bisa diubah kapan saja.

### 7. Uji agen publisher

::: jalur windows
```powershell
.venv\Scripts\python.exe publisher.py
```
:::

::: jalur mac
```mac
.venv/bin/python publisher.py
```
:::

::: jalur vps
```bash
.venv/bin/python publisher.py
```
:::

```hasil
Agen publisher menyiapkan judul & deskripsi… (biasanya kurang dari 1 menit)

JUDUL: Lem gagal ini sekarang ada di semua meja 📝

Ilmuwan ini ingin membuat lem terkuat di dunia. Yang ia dapat justru sebaliknya.
Ikuti channel ini untuk kisah penemuan tak terduga lainnya.

Sumber: Art Fry & Spencer Silver (Lemelson-MIT); Post-it Notes (Design Museum)

#shorts #penemuan #sejarah

TAG: post-it, spencer silver, 3m, penemuan, sejarah, invention
```

### 8. Ganti `produksi.py`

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

<!-- sisip: bab19/produksi.py -->
```buat produksi.py
"""produksi.py — satu video YouTube Short oleh tim agen. (Bagian 2, bab 19)

    python produksi.py                 … → QC → agen Publisher (judul, deskripsi, tag) → unggah
    python produksi.py --tanpa-unggah

Setiap tahap menyimpan hasilnya ke file di hasil/<tanggal>/. Bila terhenti, menjalankan ulang melanjutkan dari tahap
terakhir yang sudah jadi.
"""
import datetime as dt
import json
import sys
from pathlib import Path

from editor_video import rancang_video, render_cerita
from pengaturan import CONFIG, HASIL, TOKEN, TOPIK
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


def buat_video(folder: Path, topik: str, riset: str) -> dict:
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
            q = periksa(folder)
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


def main() -> int:
    folder = HASIL / dt.date.today().isoformat()
    folder.mkdir(parents=True, exist_ok=True)
    topik, riset = siapkan_riset(folder)
    log(f"Topik: {topik} (paket riset siap)")
    buat_video(folder, topik, riset)
    tandai(topik, "selesai")
    if not (folder / "publikasi.json").exists():
        log(f"Publikasi: {siapkan_publikasi(folder)['judul']}")
    if "--tanpa-unggah" in sys.argv:
        return 0
    if not TOKEN.exists():
        log("Belum terhubung ke YouTube (jalankan auth_youtube.py) — video tidak diunggah.")
        return 0
    from unggah import unggah
    if not (folder / "youtube.json").exists():
        hasil = unggah(folder)
        log(f"Terunggah: {hasil['url']} (tayang {hasil['tayang']})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
```
<!-- /sisip -->

### 9. Uji produksi penuh, termasuk unggah

Kali ini **tanpa** `--tanpa-unggah`. Video diunggah sebagai *private* dan dijadwalkan tayang di jam tayang kamu, sama
seperti kantor mini.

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
[05:15:30] QC putaran 2: LOLOS
[05:16:10] Publikasi: Jamur nakal yang menyelamatkan jutaan nyawa 🦠
[05:16:55] Terunggah: https://youtu.be/xxxxxxxxxxx (tayang 2026-11-10T17:00+07:00)
```

Buka YouTube Studio. Judul, deskripsi dengan sumber, dan tag sudah terisi dari agen publisher.

> **Sudah ada video hari ini?** Produksi melanjutkan dari folder hari ini. Bila video hari ini sudah pernah diunggah
> (ada `youtube.json`), tidak ada yang diunggah lagi.

## Cek berhasil

- `publisher.py` menampilkan judul, deskripsi dengan sumber, dan tag.
- Folder hasil berisi `publikasi.json`.
- Di YouTube Studio, video terjadwal memakai judul dan deskripsi dari agen publisher, dengan kategori pilihan kamu.

## Kalau gagal

- **`YouTube menolak: HTTP 400 … invalidCategoryId`**: nomor kategori tidak dikenal. Pakai `"24"` atau `"1"`.
- **`YouTube menolak: HTTP 401`**: izin YouTube kedaluwarsa. Jalankan ulang `auth_youtube.py` (bab 11).
- **Judul terpotong di HP**: aturan panjang judul ada di `paket-publikasi/SKILL.md` (paling banyak 60 karakter).
- **`paket publikasi tidak lengkap`**: jalankan ulang `produksi.py`. Program melanjutkan dari tahap publikasi.

## Dari setup saya: versi tutorial vs versi lengkap

| | Versi tutorial | Setup pribadi saya |
|---|---|---|
| Jam tayang | Satu jam tetap per channel | Jam tayang per channel dari riset agen analis, dan rencana mingguan |
| Platform | YouTube | YouTube + Instagram Reels dengan satu persetujuan |
| Keahlian | 1 | 5: + pola caption viral, jadwal tayang, pemeriksaan status unggahan, sinkron status YouTube tiap 2 jam |

## Selanjutnya

Bab 20: agen **Analis** yang membaca statistik video dan mencari tahu apa yang disukai penonton.
