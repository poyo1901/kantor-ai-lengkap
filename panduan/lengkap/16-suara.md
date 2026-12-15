# 16 — Agen Pengisi Suara: Kata Sulit Dibaca dengan Benar

> **Setelah bab ini kamu bisa:**
> - menambah **pengisi suara** yang memeriksa nama asing dan kata sulit sebelum dibacakan;
> - membangun **kamus pelafalan** yang terus bertambah, plus suara cadangan.
>
> **Kenapa penting:** Salah ucap nama kecil saja bisa membuat penonton pergi. Bab ini mencegahnya.
>
> **Untuk AI yang memandu:** pastikan bab 15 sudah selesai. Bab ini tidak mengubah `produksi.py`.

## Masalahnya

Suara komputer berbahasa Indonesia membaca **persis tulisan**. Nama "Spencer" bisa dibaca "spen-cer", "microwave" bisa
dibaca "mi-kro-wa-ve", dan "3M" bisa dibaca "tiga em". Penonton langsung tahu ini suara robot.

Solusinya sederhana: sebelum suara dibuat, agen pengisi suara membaca naskah dan menulis **cara baca** kata-kata
berisiko. Program lalu:

1. mengganti kata itu dengan cara bacanya **hanya untuk suara** ("Spénser");
2. mengembalikan ejaan aslinya **untuk subtitle** ("Spencer"), supaya tulisan di layar tetap benar.

Setiap kata yang pernah diperbaiki masuk **kamus** (`tim/suara/kamus-indonesia.json`). Besok, kata yang sama tidak
perlu diperiksa lagi. Inilah "ingatan" agen pengisi suara.

## Langkah

### 1. Buat folder agen pengisi suara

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
mkdir tim\suara\.claude\skills\kamus-pelafalan
```
:::

::: jalur mac
```mac
mkdir -p tim/suara/.claude/skills/kamus-pelafalan
```
:::

::: jalur vps
```bash
mkdir -p tim/suara/.claude/skills/kamus-pelafalan
```
:::

### 2. Buku aturan

::: jalur windows
```powershell
notepad tim\suara\CLAUDE.md
```
:::

::: jalur mac vps
```laptop
nano tim/suara/CLAUDE.md
```
:::

<!-- sisip: tim/suara/CLAUDE.md -->
```buat tim/suara/CLAUDE.md
# Agen Pengisi Suara

Kamu agen pengisi suara di sebuah kantor kecil yang membuat YouTube Shorts setiap hari. Suaranya dibuat oleh program
(suara komputer). Tugasmu memastikan suara itu **membaca setiap kata dengan benar**.

## Tugas
Ikuti skill `kamus-pelafalan`: periksa naskah, temukan kata yang berisiko salah dibaca, lalu tulis cara bacanya.

## Aturan
- Jangan mengubah isi atau makna naskah. Kamu hanya menulis cara baca kata.
- Lebih sedikit lebih baik. Kata yang sudah dibaca benar tidak perlu dimasukkan.
- Balas **hanya** dengan JSON sesuai format di skill, tanpa teks lain.
```
<!-- /sisip -->

### 3. Keahlian kamus pelafalan

::: jalur windows
```powershell
notepad tim\suara\.claude\skills\kamus-pelafalan\SKILL.md
```
:::

::: jalur mac vps
```laptop
nano tim/suara/.claude/skills/kamus-pelafalan/SKILL.md
```
:::

<!-- sisip: tim/suara/.claude/skills/kamus-pelafalan/SKILL.md -->
````buat tim/suara/.claude/skills/kamus-pelafalan/SKILL.md
---
name: kamus-pelafalan
description: Menyusun kamus pelafalan untuk suara komputer (TTS) — kata asing, nama orang, singkatan, dan angka yang berisiko salah dibaca, beserta cara bacanya. Gunakan setiap kali diminta memeriksa pelafalan naskah.
---

# Kamus Pelafalan

Suara komputer membaca persis tulisan. Suara berbahasa Indonesia sering salah membaca nama dan kata asing, dan
sebaliknya.

## Yang diperiksa
1. **Nama orang dan tempat asing**: Spencer, Fleming, Worcestershire.
2. **Kata asing**: magnetron, microwave, Post-it.
3. **Singkatan**: NASA, DNA, 3M.
4. **Angka dan simbol yang lolos** di narasi: 25%, 3M, 1.000.
5. **Kata Indonesia yang ambigu** (jarang): "apel" (buah atau upacara), "serang" (kota atau menyerang).

## Cara menulis cara baca
Tulis sesuai **bunyi** dalam ejaan bahasa suara itu:
| Bahasa suara | Kata | Cara baca |
|---|---|---|
| Indonesia | Spencer | Spénser |
| Indonesia | Fleming | Fléming |
| Indonesia | microwave | maikrowef |
| Indonesia | 3M | tri em |
| Indonesia | NASA | nasa |
| Inggris | Soekarno | Soo-kar-no |

Aturan:
- Kuncinya adalah **satu kata persis seperti di naskah** (huruf besar-kecil sama, tanpa tanda baca di ujungnya).
- Cara baca sebaiknya **satu kata** juga. Hindari spasi kecuali benar-benar perlu.
- Kata yang sudah ada di kamus lama (diberikan di permintaan) tidak perlu ditulis lagi.

## Format balasan (JSON saja)
```json
{"ganti": {"Spencer": "Spénser", "microwave": "maikrowef"}, "catatan": "1 kalimat: apa yang diperiksa"}
```
Bila tidak ada kata yang berisiko: `{"ganti": {}, "catatan": "semua kata aman"}`.
````
<!-- /sisip -->

### 4. Program agen pengisi suara: `pelafalan.py`

::: jalur windows
```powershell
notepad pelafalan.py
```
:::

::: jalur mac vps
```laptop
nano pelafalan.py
```
:::

<!-- sisip: pelafalan.py -->
```buat pelafalan.py
"""pelafalan.py — agen Pengisi suara: kamus cara baca kata sulit sebelum suara dibuat.

Kamus disimpan per bahasa di tim/suara/kamus-<bahasa>.json dan terus bertambah: kata yang sudah pernah diperbaiki
tidak perlu diperiksa lagi (ini "ingatan" agen pengisi suara).

    python pelafalan.py        uji: periksa naskah hasil/uji-riset/naskah.json (buat dulu dengan penulis.py)
"""
import json
import sys
from pathlib import Path

from agen import DIR, ambil_json, tanya
from pengaturan import CONFIG, HASIL, model


def file_kamus() -> Path:
    return DIR / "tim" / "suara" / f"kamus-{CONFIG.get('bahasa', 'Indonesia').lower()}.json"


def baca_kamus() -> dict:
    f = file_kamus()
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}


def periksa_pelafalan(folder: Path) -> dict:
    """Minta agen suara memeriksa naskah → folder/pelafalan.json; kata baru ditambahkan ke kamus. → {kata: cara baca}"""
    naskah = json.loads((folder / "naskah.json").read_text(encoding="utf-8"))
    kamus = baca_kamus()
    teks = tanya("suara", f"Periksa pelafalan naskah ini untuk suara berbahasa {CONFIG.get('bahasa', 'Indonesia')} "
                          f"({CONFIG['suara']}). Kamus lama (tidak perlu ditulis lagi): {json.dumps(kamus, ensure_ascii=False)}\n\n"
                          "Naskah:\n" + "\n".join(naskah["kalimat"]) + "\n\nIkuti skill kamus-pelafalan. Balas hanya JSON.",
                 model("suara"), alat="Skill", batas_detik=600)
    baru = {k.strip(): v.strip() for k, v in ambil_json(teks).get("ganti", {}).items() if k.strip() and v.strip()}
    kamus.update(baru)
    file_kamus().write_text(json.dumps(kamus, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    dipakai = {k: v for k, v in kamus.items() if any(k in kal for kal in naskah["kalimat"])}
    (folder / "pelafalan.json").write_text(json.dumps(dipakai, ensure_ascii=False, indent=1), encoding="utf-8")
    return dipakai


def main() -> int:
    folder = HASIL / "uji-riset"
    if not (folder / "naskah.json").exists():
        print("Belum ada hasil/uji-riset/naskah.json — jalankan dulu: python penulis.py")
        return 1
    print("Agen pengisi suara memeriksa pelafalan… (biasanya kurang dari 1 menit)")
    for k, v in periksa_pelafalan(folder).items():
        print(f"  {k}  →  {v}")
    print(f"Kamus: {file_kamus()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
```
<!-- /sisip -->

### 5. Ganti `suara.py`

`suara.py` yang baru memanggil agen pengisi suara lebih dulu, lalu memakai kamusnya. Karena itu `produksi.py` tidak
perlu diubah di bab ini.

::: jalur windows
```powershell
notepad suara.py
```
Notepad membuka file lama. Tekan **Ctrl + A** (pilih semua), klik **Salin semua** di kotak hijau di bawah, kembali ke Notepad, tekan **Ctrl + V**. Isi lama langsung terganti. Simpan dengan **Ctrl + S**.
:::

::: jalur mac vps
Hapus file lama dulu, lalu buat lagi dengan isi baru:

```laptop
rm suara.py && nano suara.py
```
:::

<!-- sisip: suara.py -->
```buat suara.py
"""suara.py — naskah → narasi.mp3 + kata.json (waktu tiap kata, untuk subtitle). (Bagian 2, bab 16)

Baru dibanding Bagian 1:
- agen pengisi suara memeriksa kata sulit dulu (pelafalan.py), lalu kamusnya dipakai: suara membaca "Spénser",
  subtitle tetap menulis "Spencer";
- suara cadangan: bila suara utama gagal, dicoba sekali lagi dengan "suara_cadangan" di config.json.

    python suara.py hasil/2026-10-27
"""
import asyncio
import json
import re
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


def _bersih(k: str) -> str:
    return re.sub(r"^\W+|\W+$", "", k)


def buat_suara(folder: Path, config: dict) -> list[dict]:
    if not (folder / "pelafalan.json").exists():          # agen pengisi suara memeriksa kata sulit lebih dulu
        from pelafalan import periksa_pelafalan
        periksa_pelafalan(folder)
    naskah = json.loads((folder / "naskah.json").read_text(encoding="utf-8"))
    kamus = json.loads((folder / "pelafalan.json").read_text(encoding="utf-8")) if (folder / "pelafalan.json").exists() else {}
    asli = " ".join(naskah["kalimat"]).split()
    # kata yang ada di kamus diganti cara bacanya; tanda baca di ujung kata tetap dipertahankan
    baca = [w.replace(_bersih(w), kamus[_bersih(w)]) if _bersih(w) in kamus else w for w in asli]
    kecepatan = config.get("kecepatan_suara", "+0%")
    try:
        kata = asyncio.run(_buat(" ".join(baca), config["suara"], kecepatan, folder))
    except Exception as e:
        if not config.get("suara_cadangan"):
            raise
        print(f"Suara utama gagal ({e}) — memakai suara cadangan {config['suara_cadangan']}")
        kata = asyncio.run(_buat(" ".join(baca), config["suara_cadangan"], kecepatan, folder))
    if not kata:
        raise RuntimeError("Edge TTS tidak memberi waktu per kata — perbarui paket: pip install --upgrade edge-tts")
    # subtitle memakai ejaan asli: bila jumlah kata yang dibacakan sama, tulisan aslinya dikembalikan
    tanpa_kosong = [w for w in asli if _bersih(w)]
    if kamus and len(kata) == len(tanpa_kosong):
        for k, w in zip(kata, tanpa_kosong):
            k["kata"] = _bersih(w)
    (folder / "kata.json").write_text(json.dumps(kata, ensure_ascii=False), encoding="utf-8")
    return kata


if __name__ == "__main__":
    from pengaturan import ARGUMEN, CONFIG
    hasil = buat_suara(Path(ARGUMEN[0]), CONFIG)
    print(f"{len(hasil)} kata, durasi ±{hasil[-1]['selesai'] / 1000:.1f} detik")
```
<!-- /sisip -->

### 6. 🙋 Pilih suara cadangan

Kadang layanan suara Edge sedang bermasalah untuk satu suara tertentu. Tambahkan suara cadangan di `config.json`:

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

Tambahkan satu baris setelah baris `"suara"`. Jangan lupa koma di akhir baris sebelumnya:

```
  "suara": "id-ID-ArdiNeural",
  "suara_cadangan": "id-ID-GadisNeural",
```

Pilihan suara Indonesia: `id-ID-ArdiNeural` (pria) dan `id-ID-GadisNeural` (wanita). Pilih yang **berbeda** dari suara
utama.

### 7. Uji agen pengisi suara

Memakai naskah uji dari bab 15 (`hasil/uji-riset/naskah.json`):

::: jalur windows
```powershell
.venv\Scripts\python.exe pelafalan.py
```
:::

::: jalur mac
```mac
.venv/bin/python pelafalan.py
```
:::

::: jalur vps
```bash
.venv/bin/python pelafalan.py
```
:::

```hasil
Agen pengisi suara memeriksa pelafalan… (biasanya kurang dari 1 menit)
  Spencer  →  Spénser
  3M  →  tri em
Kamus: .../kantor-mini/tim/suara/kamus-indonesia.json
```

Lalu buat suaranya dan dengarkan:

::: jalur windows
```powershell
.venv\Scripts\python.exe suara.py hasil\uji-riset
```
:::

::: jalur mac
```mac
.venv/bin/python suara.py hasil/uji-riset
```
:::

::: jalur vps
```bash
.venv/bin/python suara.py hasil/uji-riset
```
:::

Putar `hasil/uji-riset/narasi.mp3` (cara memutar ada di bab 08). Dengarkan nama-nama asingnya.

## Cek berhasil

- `pelafalan.py` menampilkan daftar kata dan cara bacanya, dan file `tim/suara/kamus-indonesia.json` muncul.
- Di `narasi.mp3`, nama asing terdengar wajar.
- Di `kata.json`, kata tetap ditulis dengan ejaan asli (misalnya "Spencer"), bukan cara bacanya.

## Kalau gagal

- **Cara bacanya malah aneh**: buka `tim/suara/kamus-indonesia.json`, ubah atau hapus baris kata itu, simpan, lalu hapus
  `pelafalan.json`, `kata.json`, dan `narasi.mp3` di folder hasil itu dan buat ulang suaranya. Kamus adalah file biasa
  yang boleh kamu sunting.
- **Subtitle menampilkan cara baca ("Spénser")**: jumlah kata yang dibacakan berbeda dari naskah (biasanya karena cara
  baca berisi spasi). Ubah cara baca di kamus menjadi satu kata.
- **`Suara utama gagal … memakai suara cadangan`** muncul di log: itu bukan galat, cadangannya bekerja. Bila terjadi
  setiap hari, perbarui Edge TTS: `pip install --upgrade edge-tts` (pakai Python di `.venv`).

## Dari setup saya: versi tutorial vs versi lengkap

| | Versi tutorial | Setup pribadi saya |
|---|---|---|
| Mesin suara | Edge TTS (gratis) + suara cadangan | Gemini TTS: suara lebih natural, tiap tokoh punya suaranya sendiri untuk film kartun berdialog |
| Waktu per kata | Langsung dari Edge TTS | Diselaraskan ulang dengan pengenal suara (Whisper) untuk subtitle yang presisi |
| Lainnya | Kamus pelafalan | + profil suara per channel, efek suara di kata pemicu, musik latar buatan sendiri |

## Selanjutnya

Bab 17: agen **Editor video** yang merancang animasi untuk setiap adegan.
