# 08 — Suara: Naskah Menjadi Narasi

> **Setelah bab ini kamu bisa:**
> - mengubah naskah menjadi suara (`narasi.mp3`);
> - membuat catatan kapan setiap kata diucapkan, untuk subtitle yang menyala kata per kata.
>
> **Kenapa penting:** Video tanpa suara jarang ditonton. Bab ini tidak memakai kuota Claude sama sekali.
>
> **Untuk AI yang memandu:** jalankan uji suara dengan naskah contoh (tidak memakai kuota Claude), lalu minta pemakai
> mendengarkan hasilnya.

## Kenapa Edge TTS?

**TTS** (*text-to-speech*) adalah teknologi yang mengubah tulisan menjadi suara. Kita memakai **Edge TTS**, suara yang
sama dengan fitur "Baca dengan suara" di browser Microsoft Edge:

- **gratis** dan tidak perlu mendaftar atau membuat kunci;
- punya suara **bahasa Indonesia** pria (`id-ID-ArdiNeural`) dan wanita (`id-ID-GadisNeural`);
- memberi tahu **waktu setiap kata**, sehingga subtitle bisa pas dengan suara.

## Langkah

### 1. Buat program suaranya

Program `suara.py` membaca naskah, mengirimnya ke Edge TTS, lalu menyimpan suara dan waktu tiap kata:

::: jalur windows
```powershell
notepad suara.py
```
:::

::: jalur mac
```mac
nano suara.py
```
:::

::: jalur vps
```bash
nano suara.py
```
:::


<!-- sisip: suara.py -->
```buat suara.py
"""suara.py — naskah → narasi.mp3 + kata.json (waktu mulai/selesai tiap kata, untuk subtitle).

Memakai Edge TTS (gratis, tanpa kunci). Dipanggil oleh produksi.py, atau manual:
    python suara.py hasil/2026-10-27
"""
import asyncio
import json
import sys
from pathlib import Path

import edge_tts


async def _buat(teks: str, suara: str, kecepatan: str, folder: Path) -> list[dict]:
    kata = []
    tts = edge_tts.Communicate(teks, suara, rate=kecepatan, boundary="WordBoundary")
    with open(folder / "narasi.mp3", "wb") as f:
        async for bagian in tts.stream():
            if bagian["type"] == "audio":
                f.write(bagian["data"])
            elif bagian["type"] == "WordBoundary":
                mulai = bagian["offset"] / 10_000  # satuan 100 nanodetik → milidetik
                kata.append({"kata": bagian["text"], "mulai": round(mulai), "selesai": round(mulai + bagian["duration"] / 10_000)})
    return kata


def buat_suara(folder: Path, config: dict) -> list[dict]:
    naskah = json.loads((folder / "naskah.json").read_text(encoding="utf-8"))
    teks = " ".join(naskah["kalimat"])
    kata = asyncio.run(_buat(teks, config["suara"], config.get("kecepatan_suara", "+0%"), folder))
    if not kata:
        raise RuntimeError("Edge TTS tidak memberi waktu per kata — perbarui paket: pip install --upgrade edge-tts")
    (folder / "kata.json").write_text(json.dumps(kata, ensure_ascii=False), encoding="utf-8")
    return kata


if __name__ == "__main__":
    cfg = json.loads(Path("config.json").read_text(encoding="utf-8"))
    hasil = buat_suara(Path(sys.argv[1]), cfg)
    print(f"{len(hasil)} kata, durasi ±{hasil[-1]['selesai'] / 1000:.1f} detik")
```
<!-- /sisip -->

### 2. Uji dengan naskah contoh

Kita menguji dengan **naskah contoh** tentang penemuan microwave, jadi uji ini **tidak memakai kuota Claude**. Buat
foldernya dulu:

::: jalur windows
```powershell
mkdir contoh
```
:::

::: jalur mac
```mac
mkdir -p contoh
```
:::

::: jalur vps
```bash
mkdir -p contoh
```
:::

Lalu buat naskah contohnya:

::: jalur windows
```powershell
notepad contoh\naskah.json
```
:::

::: jalur mac
```mac
nano contoh/naskah.json
```
:::

::: jalur vps
```bash
nano contoh/naskah.json
```
:::


<!-- sisip: contoh/naskah.json -->
```buat contoh/naskah.json
{
  "judul": "Cokelat Meleleh, Lahirlah Microwave 🍫",
  "kalimat": [
    "Tahun 1945, cokelat di saku seorang insinyur tiba-tiba meleleh.",
    "Namanya Percy Spencer, dan ia sedang berdiri di dekat mesin radar.",
    "Ia penasaran, lalu menaruh biji jagung di depan mesin itu.",
    "Jagungnya meletup menjadi popcorn.",
    "Dari kejadian kecil itulah microwave lahir."
  ],
  "deskripsi": "Naskah contoh untuk menguji suara dan video. Sumber: Smithsonian Magazine.",
  "tags": ["microwave", "sejarah", "penemuan"]
}
```
<!-- /sisip -->

Terakhir, buat alat uji `uji.py`. Alat ini menguji suara (bab ini) dan video (bab 09) secara terpisah, dengan naskah
contoh tadi:

::: jalur windows
```powershell
notepad uji.py
```
:::

::: jalur mac
```mac
nano uji.py
```
:::

::: jalur vps
```bash
nano uji.py
```
:::

<!-- sisip: uji.py -->
```buat uji.py
"""uji.py — uji tiap bagian kantor secara terpisah, dengan naskah contoh (tidak memakai kuota Claude).

    python uji.py suara    contoh/naskah.json → hasil/uji/narasi.mp3 + kata.json
    python uji.py video    hasil/uji (hasil uji suara) → hasil/uji/video.mp4

Hasilnya di folder hasil/uji/. Tidak mengunggah apa pun dan tidak menandai topik.
"""
import json
import shutil
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):   # emoji & simbol tetap tampil di terminal Windows
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
DIR = Path(__file__).resolve().parent
UJI = DIR / "hasil" / "uji"


def uji_suara() -> None:
    from suara import buat_suara
    UJI.mkdir(parents=True, exist_ok=True)
    shutil.copy(DIR / "contoh" / "naskah.json", UJI / "naskah.json")
    config = json.loads((DIR / "config.json").read_text(encoding="utf-8"))
    kata = buat_suara(UJI, config)
    print(f"Suara jadi: {len(kata)} kata, ±{kata[-1]['selesai'] / 1000:.1f} detik")
    print(f"File: {UJI / 'narasi.mp3'}")


def uji_video() -> None:
    from produksi import render_video
    if not (UJI / "kata.json").exists():
        sys.exit("Belum ada hasil uji suara. Jalankan dulu:  uji.py suara")
    naskah = json.loads((UJI / "naskah.json").read_text(encoding="utf-8"))
    kata = json.loads((UJI / "kata.json").read_text(encoding="utf-8"))
    print("Membuat video… (pertama kali: mengunduh browser khusus render ±100 MB, tunggu beberapa menit)")
    video = render_video(UJI, naskah, kata)
    print(f"Video jadi: {video}")


if __name__ == "__main__":
    pilihan = sys.argv[1] if len(sys.argv) > 1 else ""
    if pilihan == "suara":
        uji_suara()
    elif pilihan == "video":
        uji_video()
    else:
        sys.exit(__doc__)
```
<!-- /sisip -->

Jalankan uji suara:

::: jalur windows
```powershell
.venv\Scripts\python.exe uji.py suara
```
:::

::: jalur mac
```mac
.venv/bin/python uji.py suara
```
:::

::: jalur vps
```bash
.venv/bin/python uji.py suara
```
:::

```hasil
Suara jadi: 52 kata, ±17.4 detik
File: ...\kantor-mini\hasil\uji\narasi.mp3
```

### 3. 🙋 Dengarkan hasilnya

::: jalur windows
```powershell
Invoke-Item hasil\uji\narasi.mp3
```
File terbuka di pemutar musik Windows.
:::

::: jalur mac
```mac
open hasil/uji/narasi.mp3
```
File terbuka di pemutar musik Mac.
:::

::: jalur vps
Server tidak punya speaker, jadi unduh dulu filenya ke laptop. Buka **terminal baru di laptop** (jangan di dalam
server), lalu jalankan sesuai laptop kamu. Ganti `ubuntu@1.2.3.4` dengan milik kamu.

```powershell
scp -i "$HOME\.ssh\kantor_mini" ubuntu@1.2.3.4:kantor-mini/hasil/uji/narasi.mp3 "$HOME\Downloads\"
```

```mac
scp -i ~/.ssh/kantor_mini ubuntu@1.2.3.4:kantor-mini/hasil/uji/narasi.mp3 ~/Downloads/
```

File `narasi.mp3` muncul di folder **Downloads** laptop kamu. Klik dua kali untuk mendengarkan.
:::

Kurang cocok dengan suaranya? Ganti `suara` di `config.json` (pria `id-ID-ArdiNeural`, wanita `id-ID-GadisNeural`)
atau atur `kecepatan_suara` (misalnya `"+0%"` lebih lambat, `"+15%"` lebih cepat), lalu ulangi langkah 2.

## Cek berhasil

Kamu berhasil bila uji suara menampilkan `Suara jadi: … kata`, dan file `narasi.mp3` terdengar membacakan naskah
contoh dengan jelas.

## Kalau gagal

- **`403` atau `WSServerHandshakeError` dari Edge TTS**: Microsoft mengubah cara kerjanya. Perbarui paketnya:
  `.venv/bin/python -m pip install --upgrade edge-tts` (Windows: `.venv\Scripts\python.exe -m pip install --upgrade edge-tts`),
  lalu ulangi.
- **`No module named edge_tts`**: perintah dijalankan dengan Python biasa, atau dari luar folder `kantor-mini`. Pastikan
  kamu berada di folder `kantor-mini` dan memakai `.venv\Scripts\python.exe` (Windows) atau `.venv/bin/python`.
- **`Cannot connect to host`**: koneksi internet terputus. Edge TTS butuh internet.

**Berikutnya:** [09 — Video](09-video.md)
