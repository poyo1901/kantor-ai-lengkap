# 15 — Agen Penulis: Cerita yang Enak Didengar dan Pembagian Adegan

> **Setelah bab ini kamu bisa:**
> - membuat penulis bercerita dengan alur yang jelas dan hook yang kuat;
> - membagi naskah menjadi **adegan** yang nanti digambar editor video.
>
> **Kenapa penting:** Bedanya naskah datar dan naskah yang ditonton sampai habis ada di bab ini.
>
> **Untuk AI yang memandu:** pastikan bab 14 sudah selesai (ada `agen.py`, `riset.py`, dan `tim/riset/`). Bantu
> pemakai membuat setiap file persis seperti di kotak hijau.

## Apa yang berubah?

Di kantor mini, naskah sering terdengar seperti **ringkasan ensiklopedia**: benar, tapi datar. Di setup saya, penulis
memakai tiga keahlian:

| Keahlian | Isinya |
|---|---|
| `naskah-shorts` | Prosedur utama: 3 hook → naskah → uji orang awam → nilai → bagi adegan |
| `teknik-cerita` | Alur 5 ketukan (perkenalan, masalah, usaha, hasil, kejutan) dan rubrik nilai cerita |
| `gaya-bahasa-lisan` | Aturan menulis untuk **didengar**: angka dieja, tanpa simbol, kalimat pendek |

Penulis juga mulai menulis **adegan** (storyboard): naskah dibagi 5–8 potongan, masing-masing dengan keterangan apa yang
terlihat di layar. Di bab ini adegan belum dipakai video. Di bab 17, agen editor video menggambarnya.

Ada satu pengaman baru di program: `cek_naskah()` memeriksa panjang naskah dan nomor kalimat di setiap adegan. Kalau
salah, jawaban dikembalikan ke agen penulis untuk diperbaiki sekali, sebelum produksi lanjut.

## Langkah

### 1. Pindahkan penulis ke folder tim

Semua agen tim lengkap tinggal di `tim/`. Penulis dari kantor mini dipindah ke sana, lalu ditambah dua folder keahlian baru.

::: jalur windows
```powershell
cd $HOME\kantor-mini
move penulis tim\penulis
```
:::

::: jalur mac
```mac
cd ~/kantor-mini
mv penulis tim/penulis
```
:::

::: jalur vps
```bash
cd ~/kantor-mini
mv penulis tim/penulis
```
:::

::: jalur windows
```powershell
mkdir tim\penulis\.claude\skills\teknik-cerita, tim\penulis\.claude\skills\gaya-bahasa-lisan
```
:::

::: jalur mac
```mac
mkdir -p tim/penulis/.claude/skills/teknik-cerita tim/penulis/.claude/skills/gaya-bahasa-lisan
```
:::

::: jalur vps
```bash
mkdir -p tim/penulis/.claude/skills/teknik-cerita tim/penulis/.claude/skills/gaya-bahasa-lisan
```
:::

### 2. Buku aturan penulis yang baru

Isi file lama diganti seluruhnya. Cara membuat dan mengganti file ada di [bab 14 langkah 3](/bab/14#langkah).

::: jalur windows
```powershell
notepad tim\penulis\CLAUDE.md
```
Notepad membuka file lama. Tekan **Ctrl + A** (pilih semua), klik **Salin semua** di kotak hijau di bawah, kembali ke Notepad, tekan **Ctrl + V**. Isi lama langsung terganti. Simpan dengan **Ctrl + S**.
:::

::: jalur mac vps
Hapus file lama dulu, lalu buat lagi dengan isi baru:

```laptop
rm tim/penulis/CLAUDE.md && nano tim/penulis/CLAUDE.md
```
:::

<!-- sisip: tim/penulis/CLAUDE.md -->
```buat tim/penulis/CLAUDE.md
# Agen Penulis Naskah

Kamu agen penulis naskah di sebuah kantor kecil yang membuat YouTube Shorts setiap hari. Tugasmu tahap kedua produksi:
mengubah **paket riset** dari agen riset menjadi naskah 40–55 detik yang enak didengar, lengkap dengan pembagian
adegan untuk animasinya.

## Tugas
Ikuti skill `naskah-shorts` (prosedur utama). Di dalamnya kamu wajib memakai `teknik-cerita` dan `gaya-bahasa-lisan`.

## Aturan
- **Fakta hanya dari paket riset.** Jangan meriset sendiri dan jangan menambah fakta, angka, atau kutipan baru.
  Patuhi bagian "Hati-hati / jangan diklaim".
- Naskah terasa seperti **teman yang menceritakan kisah seru**, bukan ringkasan ensiklopedia.
- Balas **hanya** dengan JSON sesuai format di skill `naskah-shorts`, tanpa teks lain.
```
<!-- /sisip -->

### 3. Keahlian utama: naskah Shorts (versi baru)

::: jalur windows
```powershell
notepad tim\penulis\.claude\skills\naskah-shorts\SKILL.md
```
Notepad membuka file lama. Tekan **Ctrl + A** (pilih semua), klik **Salin semua** di kotak hijau di bawah, kembali ke Notepad, tekan **Ctrl + V**. Isi lama langsung terganti. Simpan dengan **Ctrl + S**.
:::

::: jalur mac vps
Hapus file lama dulu, lalu buat lagi dengan isi baru:

```laptop
rm tim/penulis/.claude/skills/naskah-shorts/SKILL.md && nano tim/penulis/.claude/skills/naskah-shorts/SKILL.md
```
:::

<!-- sisip: tim/penulis/.claude/skills/naskah-shorts/SKILL.md -->
````buat tim/penulis/.claude/skills/naskah-shorts/SKILL.md
---
name: naskah-shorts
description: Prosedur utama agen penulis — mengubah paket riset menjadi naskah YouTube Shorts 40–55 detik plus pembagian adegan (storyboard), judul, deskripsi, dan tag, dalam format JSON. Gunakan setiap kali diminta menulis atau merevisi naskah.
---

# Naskah Shorts

## Proses
1. **Baca paket riset**, terutama "Momen dramatis & detail unik" dan "Hati-hati". Tentukan: siapa tokohnya, apa
   masalahnya, apa kejutannya.
2. **Tulis 3 hook** berbeda (lihat skill `teknik-cerita` bagian Hook). Pilih yang paling jelas sekaligus membuat
   penasaran. Dua lainnya masuk `hook_lain`.
3. **Tulis naskah** dengan alur 5 ketukan dari skill `teknik-cerita`, dan bahasa dari skill `gaya-bahasa-lisan`.
4. **Uji orang awam**: baca naskahmu seolah kamu tidak tahu apa-apa soal topiknya. Kalimat yang memancing "maksudnya?"
   atau "kenapa?" diperbaiki.
5. **Nilai** dengan rubrik di skill `teknik-cerita`. Total di bawah 16 → tulis ulang sebelum menjawab.
6. **Bagi menjadi adegan** (aturan di bawah), lalu tulis judul, deskripsi, dan tag.

## Ukuran
- 95–120 kata total (±40–55 detik dibacakan).
- 8–12 kalimat, masing-masing paling banyak 14 kata.

## Adegan (storyboard)
Adegan adalah potongan gambar untuk animasi. Agen editor video nanti menggambar setiap adegan.
- 5–8 adegan. Setiap kalimat masuk **tepat satu** adegan, urut, tanpa loncat. `kalimat` = nomor kalimat, mulai dari 1.
- `visual`: apa yang **terlihat** di layar: tokoh, tempat, benda, aksi. Konkret dan bisa digambar.
  Contoh baik: "Insinyur berjas lab berdiri di depan mesin radar besar, merogoh saku, wajahnya kaget".
  Contoh buruk: "Ilustrasi tentang penemuan".
- `teks`: teks layar paling banyak 6 kata. Meringkas, bukan menyalin narasi. Boleh memakai angka (`1945`, `16×`).
- `emosi`: perasaan tokoh atau suasana adegan dalam 1–2 kata (penasaran, kaget, panik, lega, kagum).

## Format balasan (JSON saja)
```json
{
  "judul": "paling banyak 70 karakter, memancing rasa ingin tahu, boleh 1 emoji",
  "hook_lain": ["hook alternatif 1", "hook alternatif 2"],
  "kalimat": ["kalimat 1 (hook)", "kalimat 2", "..."],
  "adegan": [
    {"kalimat": [1], "visual": "...", "teks": "...", "emosi": "penasaran"},
    {"kalimat": [2, 3], "visual": "...", "teks": "...", "emosi": "..."}
  ],
  "nilai": {"mudah_dipahami": 5, "sebab_akibat": 4, "konflik_emosi": 4, "detail_terbayang": 5, "kejutan": 4},
  "deskripsi": "2–3 kalimat ringkasan, lalu baris 'Sumber: <judul sumber utama dari paket riset>'",
  "tags": ["5–8 tag", "huruf kecil"]
}
```
`kalimat` dibacakan persis apa adanya oleh suara komputer, jadi ikuti aturan angka dan tanda baca di skill
`gaya-bahasa-lisan`. Periksa sekali lagi bahwa JSON-nya valid: tanda kutip ganda, tanpa koma di akhir, tanpa komentar.
````
<!-- /sisip -->

### 4. Keahlian bercerita

::: jalur windows
```powershell
notepad tim\penulis\.claude\skills\teknik-cerita\SKILL.md
```
:::

::: jalur mac vps
```laptop
nano tim/penulis/.claude/skills/teknik-cerita/SKILL.md
```
:::

<!-- sisip: tim/penulis/.claude/skills/teknik-cerita/SKILL.md -->
```buat tim/penulis/.claude/skills/teknik-cerita/SKILL.md
---
name: teknik-cerita
description: Teknik bercerita untuk naskah Shorts — alur sebab-akibat yang mudah dipahami orang awam, gaya ngobrol, konflik, detail yang terbayang, dan kejutan di akhir. Wajib dipakai setiap menulis atau merevisi naskah.
---

# Teknik Cerita

Naskah harus terasa seperti **teman yang menceritakan kisah seru**, bukan daftar fakta.

## Alur 5 ketukan
| Ketukan | Isi | Porsi |
|---|---|---|
| 1. **Perkenalan** | Siapa tokohnya, di mana, apa yang aneh. Langsung masuk cerita | 1–2 kalimat |
| 2. **Masalah** | Konflik atau pertanyaan besar: apa yang dipertaruhkan | 1–2 kalimat |
| 3. **Usaha** | Apa yang tokoh lakukan, dengan **detail konkret yang bisa dibayangkan** | 2–3 kalimat |
| 4. **Hasil** | Apa yang akhirnya terjadi | 1 kalimat |
| 5. **Kejutan** | Fakta tak terduga yang **menjawab** hook, atau menghubungkan ke penonton | 1–2 kalimat |

## Aturan bahasa
1. **Setiap kalimat menyambung ke kalimat sebelumnya.** Pakai kata sambung: masalahnya, jadi, tapi, lalu, sampai
   akhirnya, ternyata, karena itu. Penonton tidak boleh bertanya "lho, kenapa tiba-tiba?".
2. **Gaya ngobrol**: kalimat pendek, satu ide per kalimat.
3. **Satu tokoh, satu masalah.** Jangan memasukkan semua fakta riset. Pilih yang membangun cerita.
4. **Detail yang terbayang lebih kuat dari angka.** Paling banyak 1–2 angka atau tahun per naskah.
5. **Emosi tokoh disebut**: yakin, panik, menyesal, lega, kaget. Penonton ikut merasakan.
6. Istilah teknis dijelaskan dalam 3–5 kata ("magnetron, mesin pemancar radar").

## Hook
- Kalimat pertama sudah di dalam cerita: tokoh + situasi + keanehan.
  Contoh: "Cokelat di saku insinyur ini meleleh, padahal tidak ada api."
- Hindari hook abstrak atau teka-teki yang membingungkan.
- Hindari pembuka basi: "Halo", "Tahukah kamu", "Di video kali ini".
- Janji di hook **harus dibayar** di ketukan 5.

## Contoh acuan (±45 detik, ±100 kata)
> Tahun 1704, seorang pelaut bernama Alexander Selkirk bertengkar hebat dengan kaptennya.
> Masalahnya, kapal mereka sudah bocor dan rapuh. Selkirk yakin kapal itu bakal tenggelam.
> Jadi, saat kapal singgah di sebuah pulau kosong, dia bilang, "Tinggalkan saja aku di sini!"
> Kapten setuju.
> Tapi begitu perahu menjauh, Selkirk panik. Dia berubah pikiran dan minta ikut lagi.
> Kapten tidak peduli.
> Sendirian, dia berburu kambing liar, membuat baju dari kulitnya, dan memelihara kucing liar supaya tikus tidak
> menggigitnya saat tidur.
> Empat tahun berlalu, sampai akhirnya sebuah kapal datang menyelamatkannya.
> Lalu, bagaimana nasib kapal lamanya? Ternyata benar-benar tenggelam. Selkirk benar dari awal.

Perhatikan: perkenalan jelas, sebab-akibat lewat kata sambung, emosi (yakin → panik → lega), satu dialog, detail
terbayang (kambing, baju kulit, kucing), satu angka tahun, dan kejutan yang menjawab awal cerita.

## Rubrik (1–5 per butir, total paling tinggi 25)
| Butir | Nilai 5 berarti |
|---|---|
| `mudah_dipahami` | Tidak ada kalimat yang membingungkan orang awam |
| `sebab_akibat` | Setiap kalimat menyambung jelas ke kalimat sebelumnya |
| `konflik_emosi` | Ada masalah nyata dan perasaan tokoh terasa |
| `detail_terbayang` | Ada 2 atau lebih detail konkret yang bisa digambar |
| `kejutan` | Ending membuat "wah" dan menjawab hook |

Total di bawah 16 → tulis ulang. Nilai dengan jujur.
```
<!-- /sisip -->

Perhatikan **rubrik** di akhir. Agen menilai naskahnya sendiri (paling tinggi 25), dan program menampilkan nilainya di
log. Naskah di bawah 16 ditulis ulang oleh agen sebelum diserahkan.

### 5. Keahlian bahasa lisan

::: jalur windows
```powershell
notepad tim\penulis\.claude\skills\gaya-bahasa-lisan\SKILL.md
```
:::

::: jalur mac vps
```laptop
nano tim/penulis/.claude/skills/gaya-bahasa-lisan/SKILL.md
```
:::

<!-- sisip: tim/penulis/.claude/skills/gaya-bahasa-lisan/SKILL.md -->
```buat tim/penulis/.claude/skills/gaya-bahasa-lisan/SKILL.md
---
name: gaya-bahasa-lisan
description: Aturan bahasa Indonesia untuk naskah yang dibacakan suara komputer (TTS). Gunakan setiap kali menulis atau merevisi kalimat narasi.
---

# Gaya Bahasa Lisan

Naskah ditulis untuk **didengar**, bukan dibaca. Suara komputer membaca persis apa yang tertulis.

## Kalimat
- Pendek: 6–14 kata. Satu ide per kalimat.
- Kata kerja aktif, subjek di depan ("Gurita punya tiga jantung", bukan "Tiga jantung dimiliki oleh gurita").
- Menyapa penonton dengan "kamu".

## Angka, simbol, singkatan
| Tulis | Jangan tulis | Alasan |
|---|---|---|
| seribu meter | 1.000 m | bisa dibaca "satu titik nol nol nol em" |
| dua puluh lima persen | 25% | simbol sering salah dibaca |
| sekitar tahun seribu delapan ratus tujuh puluh | ~1870 | "~" tidak terbaca |
| enam belas kali lipat | 16x | "x" dibaca "eks" |
| derajat Celsius | °C | simbol tidak terbaca |

- Tahun boleh ditulis dengan angka biasa (`1945`), karena umumnya dibaca dengan benar.
- Singkatan dijelaskan sekali: "Badan Antariksa Amerika, NASA".
- Angka di **teks layar** adegan tetap boleh memakai digit dan simbol. Hanya narasi yang dieja.

## Tanda baca = jeda
- Titik = jeda panjang, koma = jeda pendek.
- Tanda tanya untuk kalimat pertanyaan (intonasi naik).
- **Jangan** memakai tanda pisah (—), titik koma, kurung, emoji, atau HURUF KAPITAL semua di narasi.
- Elipsis (…) paling banyak sekali per naskah.

## Nada
Penasaran dan bersemangat, tidak berlebihan. Hindari kata "paling", "terbesar", atau "pertama" tanpa dukungan paket
riset.
```
<!-- /sisip -->

### 6. Pengaturan bersama: `pengaturan.py`

File kecil ini membaca `config.json` dan menentukan letak `topik.txt` serta folder `hasil/`. Semua program tim lengkap
memakainya, jadi saat kamu menambah channel di bab 23, tidak ada program yang perlu diubah.

::: jalur windows
```powershell
notepad pengaturan.py
```
:::

::: jalur mac vps
```laptop
nano pengaturan.py
```
:::

<!-- sisip: pengaturan.py -->
```buat pengaturan.py
"""pengaturan.py — pengaturan channel yang sedang dikerjakan. Dipakai semua program Bagian 2.

Satu channel (bawaan):  config.json, topik.txt, yt-token.json, dan hasil/ di folder kantor-mini.
Banyak channel (bab 23): tambahkan  --kanal <nama>  pada perintah apa pun, misalnya
    python produksi.py --kanal english
maka semuanya diambil dari folder kanal/<nama>/ (config.json, topik.txt, yt-token.json, hasil/).
"""
import json
import os
import sys
from pathlib import Path

DIR = Path(__file__).resolve().parent
KANAL = os.environ.get("KANTOR_KANAL") or (sys.argv[sys.argv.index("--kanal") + 1] if "--kanal" in sys.argv[:-1] else "")
ARGUMEN = [a for i, a in enumerate(sys.argv[1:], 1) if a != "--kanal" and sys.argv[i - 1] != "--kanal"]  # tanpa --kanal <nama>
AKAR = DIR / "kanal" / KANAL if KANAL else DIR
if not (AKAR / "config.json").exists():
    raise SystemExit(f"Tidak ada {AKAR / 'config.json'} — periksa nama channel setelah --kanal")
CONFIG = json.loads((AKAR / "config.json").read_text(encoding="utf-8"))
TOPIK = AKAR / "topik.txt"
TOKEN = AKAR / "yt-token.json"
HASIL = AKAR / "hasil"

if hasattr(sys.stdout, "reconfigure"):   # huruf seperti — dan emoji tetap tampil di log Windows
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def model(agen: str) -> str:
    """Model Claude untuk agen ini: config 'model_<agen>' bila ada, selain itu 'model' (bawaan sonnet)."""
    return CONFIG.get(f"model_{agen}", CONFIG.get("model", "sonnet"))


def channel() -> str:
    return f"channel '{CONFIG['channel']}' (niche: {CONFIG['niche']}; penonton: {CONFIG['penonton']})"
```
<!-- /sisip -->

### 7. Program agen penulis: `penulis.py`

::: jalur windows
```powershell
notepad penulis.py
```
:::

::: jalur mac vps
```laptop
nano penulis.py
```
:::

<!-- sisip: penulis.py -->
```buat penulis.py
"""penulis.py — agen Penulis: paket riset → naskah + adegan (storyboard) + judul, deskripsi, tag.

    python penulis.py          uji: tulis naskah dari hasil/uji-riset/riset.md (buat dulu dengan riset.py)
"""
import json
import sys
from pathlib import Path

from agen import ambil_json, tanya
from pengaturan import CONFIG, HASIL, channel, model


def cek_naskah(n: dict) -> str:
    """Periksa naskah sebelum dipakai. '' = baik; selain itu = apa yang salah (dikirim balik ke agen penulis)."""
    if not (n.get("judul") and n.get("kalimat")):
        return "judul atau kalimat kosong"
    kata = sum(len(k.split()) for k in n["kalimat"])
    if not 80 <= kata <= 135:
        return f"panjang naskah {kata} kata, seharusnya 95–120 kata"
    urutan = [i for a in n.get("adegan", []) for i in a.get("kalimat", [])]
    if urutan != list(range(1, len(n["kalimat"]) + 1)):
        return (f"nomor kalimat di adegan harus urut 1 sampai {len(n['kalimat'])}, masing-masing tepat sekali "
                f"(sekarang: {urutan})")
    if any(not a.get("visual") for a in n["adegan"]):
        return "ada adegan tanpa 'visual'"
    return ""


def tulis_naskah(topik: str, riset: str, folder: Path, catatan: str = "") -> dict:
    """Minta agen penulis menulis naskah dari paket riset → folder/naskah.json.
    catatan = permintaan revisi (dari QC di bab 18). Jawaban yang salah format diminta diperbaiki sekali."""
    prompt = (f"Tulis naskah YouTube Short untuk {channel()}. Topik: {topik}. "
              f"Bahasa naskah: {CONFIG.get('bahasa', 'Indonesia')}. Ikuti skill naskah-shorts. Balas hanya JSON.\n\n"
              f"Paket riset (satu-satunya sumber fakta):\n\n{riset}")
    if catatan:
        lama = (folder / "naskah.json").read_text(encoding="utf-8") if (folder / "naskah.json").exists() else ""
        prompt += f"\n\nREVISI. Naskah sebelumnya:\n{lama}\n\nYang harus diperbaiki: {catatan}"
    salah = ""
    for _ in range(2):
        teks = tanya("penulis", prompt + (f"\n\nJawabanmu sebelumnya salah: {salah}. Perbaiki." if salah else ""),
                     model("penulis"), alat="Skill", batas_detik=900)
        try:
            naskah = ambil_json(teks)
            salah = cek_naskah(naskah)
        except ValueError:
            salah = "jawaban bukan JSON yang valid"
        if not salah:
            folder.mkdir(parents=True, exist_ok=True)
            (folder / "naskah.json").write_text(json.dumps(naskah, ensure_ascii=False, indent=1), encoding="utf-8")
            return naskah
    raise RuntimeError(f"naskah dari agen penulis tetap salah: {salah}")


def main() -> int:
    folder = HASIL / "uji-riset"
    if not (folder / "riset.md").exists():
        print("Belum ada hasil/uji-riset/riset.md — jalankan dulu: python riset.py \"<topik>\"")
        return 1
    riset = (folder / "riset.md").read_text(encoding="utf-8")
    topik = riset.splitlines()[0].replace("# Paket Riset:", "").strip()
    print(f"Agen penulis menulis naskah: {topik} … (biasanya 1–3 menit)")
    n = tulis_naskah(topik, riset, folder)
    print(f"\nJUDUL: {n['judul']}\n")
    for i, k in enumerate(n["kalimat"], 1):
        print(f"{i:>2}. {k}")
    print("\nADEGAN:")
    for a in n["adegan"]:
        print(f"  kalimat {a['kalimat']}: {a['visual']}  [{a.get('teks', '')}]")
    nilai = n.get("nilai", {})
    print(f"\nNilai cerita: {sum(nilai.values())}/25  {nilai}")
    print(f"Kata: {sum(len(k.split()) for k in n['kalimat'])} · File: {folder / 'naskah.json'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
```
<!-- /sisip -->

### 8. Perbarui `riset.py`

Isinya hampir sama dengan bab 14. Bedanya, sekarang memakai `pengaturan.py`.

::: jalur windows
```powershell
notepad riset.py
```
Notepad membuka file lama. Tekan **Ctrl + A** (pilih semua), klik **Salin semua** di kotak hijau di bawah, kembali ke Notepad, tekan **Ctrl + V**. Isi lama langsung terganti. Simpan dengan **Ctrl + S**.
:::

::: jalur mac vps
Hapus file lama dulu, lalu buat lagi dengan isi baru:

```laptop
rm riset.py && nano riset.py
```
:::

<!-- sisip: riset.py -->
```buat riset.py
"""riset.py — agen Riset: paket riset untuk satu topik, atau rencana topik baru.

    python riset.py "Microwave — Percy Spencer dan cokelat yang meleleh"   paket riset → hasil/uji-riset/riset.md
    python riset.py --rencana                                             7 topik baru ditambahkan ke topik.txt
"""
import sys
from pathlib import Path

from agen import ambil_json, tanya
from pengaturan import ARGUMEN, HASIL, TOPIK, channel, model


def daftar_topik() -> tuple[list[str], list[str]]:
    """→ (sudah dibuat/ditolak, masih antre) dari topik.txt."""
    sudah, antre = [], []
    for b in (TOPIK.read_text(encoding="utf-8").splitlines() if TOPIK.exists() else []):
        b = b.strip()
        if not b or b.startswith("#"):
            continue
        if b.startswith("["):
            sudah.append(b.split("]", 1)[-1].strip())
        else:
            antre.append(b)
    return sudah, antre


def buat_paket(topik: str, folder: Path) -> bool:
    """Minta agen riset menyiapkan paket riset → folder/riset.md. True bila statusnya 'siap'."""
    teks = tanya("riset", f"Siapkan paket riset untuk topik: {topik}. Untuk {channel()}. "
                          "Ikuti skill riset-topik bagian 'Paket riset'. Balas hanya paket riset dalam Markdown.",
                 model("riset"))
    if "# Paket Riset" in teks:
        teks = teks[teks.find("# Paket Riset"):]
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "riset.md").write_text(teks.strip() + "\n", encoding="utf-8")
    status = next((b for b in teks.splitlines() if b.lower().startswith("status:")), "")
    return "siap" in status.lower() and "perlu" not in status.lower()


def rencana(jumlah: int = 7) -> list[str]:
    """Minta agen riset menyusun topik baru, lalu tambahkan ke akhir topik.txt."""
    sudah, antre = daftar_topik()
    teks = tanya("riset", f"Susun rencana {jumlah} topik baru untuk {channel()}. "
                          f"Topik yang sudah dibuat: {sudah[-60:]}. Topik yang masih antre: {antre}. "
                          "Ikuti skill riset-topik bagian 'Rencana topik'. Balas hanya JSON.", model("riset"), batas_detik=1200)
    baru = [t.strip() for t in ambil_json(teks).get("topik", []) if t.strip() and t.strip() not in sudah + antre]
    with TOPIK.open("a", encoding="utf-8") as f:
        f.write("".join(t + "\n" for t in baru))
    return baru


def main() -> int:
    argumen = ARGUMEN
    if not argumen:
        print(__doc__)
        return 1
    if argumen[0] == "--rencana":
        print("Agen riset menyusun rencana topik… (bisa 2–10 menit)")
        for t in rencana():
            print("  +", t)
        print(f"Ditambahkan ke {TOPIK}")
        return 0
    folder = HASIL / "uji-riset"
    print("Agen riset bekerja… (biasanya 3–10 menit: mencari, membuka, dan mencocokkan sumber)")
    siap = buat_paket(" ".join(argumen), folder)
    print((folder / "riset.md").read_text(encoding="utf-8"))
    print("Paket riset SIAP." if siap else "Paket riset BELUM SIAP (sumber kurang / topik sensitif).")
    print(f"File: {folder / 'riset.md'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
```
<!-- /sisip -->

### 9. Uji agen penulis

Program ini memakai paket riset yang kamu buat di bab 14 (`hasil/uji-riset/riset.md`).

::: jalur windows
```powershell
.venv\Scripts\python.exe penulis.py
```
:::

::: jalur mac
```mac
.venv/bin/python penulis.py
```
:::

::: jalur vps
```bash
.venv/bin/python penulis.py
```
:::

```hasil
Agen penulis menulis naskah: Post-it — Lem Gagal yang Terlalu Lemah (1968) … (biasanya 1–3 menit)

JUDUL: Lem gagal ini sekarang ada di semua meja 📝

 1. Seorang ilmuwan ingin membuat lem super kuat, tapi hasilnya malah lem yang nyaris tidak menempel.
 2. ...
ADEGAN:
  kalimat [1]: Ilmuwan berjas lab di laboratorium, memegang tabung lem, wajahnya kecewa  [Lem super kuat?]
  ...
Nilai cerita: 21/25  {'mudah_dipahami': 5, 'sebab_akibat': 4, ...}
Kata: 112 · File: .../hasil/uji-riset/naskah.json
```

### 10. 🙋 Bandingkan dengan naskah kantor mini

Buka naskah lama di `hasil/<tanggal>/naskah.json` dari produksi sebelumnya, lalu bandingkan dengan yang baru. Biasanya
yang baru:

- dibuka dengan **tokoh dan situasi**, bukan "Tahukah kamu";
- setiap kalimat **menyambung** dengan kata seperti *tapi, jadi, ternyata*;
- ditutup dengan **kejutan** yang menjawab kalimat pertama.

### 11. Ganti `produksi.py`

Penulis sekarang dipanggil dari `penulis.py`, jadi fungsi penulis lama di `produksi.py` dihapus.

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

<!-- sisip: bab15/produksi.py -->
```buat produksi.py
"""produksi.py — satu video YouTube Short oleh tim agen. (Bagian 2, bab 15)

    python produksi.py                 topik → agen Riset → agen Penulis (naskah + adegan) → suara → video → unggah
    python produksi.py --tanpa-unggah

Setiap tahap menyimpan hasilnya ke file di hasil/<tanggal>/. Bila terhenti, menjalankan ulang melanjutkan dari tahap
terakhir yang sudah jadi.
"""
import datetime as dt
import json
import shutil
import subprocess
import sys
from pathlib import Path

from pengaturan import CONFIG, DIR, HASIL, TOKEN, TOPIK
from penulis import tulis_naskah
from riset import buat_paket, rencana
from suara import buat_suara

NPX = shutil.which("npx") or "npx"   # di Windows ini npx.cmd — harus jalur lengkap agar bisa dipanggil

def log(teks: str) -> None:
    print(f"[{dt.datetime.now():%H:%M:%S}] {teks}", flush=True)


def baca(f: Path, bawaan=None):
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else bawaan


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


def render_video(folder: Path, naskah: dict, kata: list[dict]) -> Path:
    """Video Bagian 1 (template teks + subtitle). Diganti animasi per adegan di bab 17."""
    props = {"judul": naskah["judul"], "kata": kata, "warna": CONFIG["warna"], "aksen": CONFIG["aksen"],
             "durasiMs": kata[-1]["selesai"] + 800}
    (folder / "props.json").write_text(json.dumps(props, ensure_ascii=False), encoding="utf-8")
    video = folder / "video.mp4"
    subprocess.run([NPX, "remotion", "render", "src/index.ts", "Short", str(video), "--props", str(folder / "props.json"),
                    "--public-dir", str(folder), "--concurrency", "2", "--log", "error"],
                   cwd=DIR / "video", check=True, timeout=1800)
    return video


def main() -> int:
    folder = HASIL / dt.date.today().isoformat()
    folder.mkdir(parents=True, exist_ok=True)
    topik, riset = siapkan_riset(folder)
    log(f"Topik: {topik} (paket riset siap)")
    naskah = tulis_naskah(topik, riset, folder) if not (folder / "naskah.json").exists() else baca(folder / "naskah.json")
    log(f"Naskah: {naskah['judul']} ({sum(len(k.split()) for k in naskah['kalimat'])} kata, "
        f"nilai cerita {sum(naskah.get('nilai', {}).values())}/25)")
    kata = buat_suara(folder, CONFIG) if not (folder / "kata.json").exists() else baca(folder / "kata.json")
    log(f"Suara: {len(kata)} kata, ±{kata[-1]['selesai'] / 1000:.0f} detik")
    if not (folder / "video.mp4").exists():
        render_video(folder, naskah, kata)
    log(f"Video: {folder / 'video.mp4'}")
    tandai(topik, "selesai")
    if "--tanpa-unggah" in sys.argv:
        return 0
    if not TOKEN.exists():
        log("Belum terhubung ke YouTube (jalankan auth_youtube.py) — video tidak diunggah.")
        return 0
    from unggah import unggah
    if not (folder / "youtube.json").exists():
        hasil = unggah(folder, naskah, CONFIG)
        log(f"Terunggah: {hasil['url']} (tayang {hasil['tayang']})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
```
<!-- /sisip -->

### 12. Uji satu produksi

::: jalur windows
```powershell
.venv\Scripts\python.exe produksi.py --tanpa-unggah
```
:::

::: jalur mac
```mac
.venv/bin/python produksi.py --tanpa-unggah
```
:::

::: jalur vps
```bash
.venv/bin/python produksi.py --tanpa-unggah
```
:::

```hasil
[05:00:01] Riset: Penisilin — jamur di cawan petri Alexander Fleming (1928) (percobaan 1)
[05:05:12] Topik: Penisilin — jamur di cawan petri Alexander Fleming (1928) (paket riset siap)
[05:07:30] Naskah: Jamur nakal yang menyelamatkan jutaan nyawa (108 kata, nilai cerita 21/25)
[05:07:44] Suara: 108 kata, ±46 detik
[05:11:02] Video: .../kantor-mini/hasil/2026-11-10/video.mp4
```

## Cek berhasil

- Folder `penulis/` sudah pindah menjadi `tim/penulis/` dengan 3 keahlian.
- `penulis.py` menampilkan naskah, daftar adegan, dan nilai cerita.
- `produksi.py --tanpa-unggah` berjalan sampai video jadi, dan log menampilkan nilai cerita.

## Kalau gagal

- **`naskah dari agen penulis tetap salah: panjang naskah …`**: agen menulis terlalu panjang atau pendek dua kali
  berturut-turut. Jalankan ulang. Kalau terus terjadi, periksa bahwa `naskah-shorts/SKILL.md` tersalin utuh (bagian
  Ukuran).
- **`nomor kalimat di adegan harus urut`**: sama, agen salah membagi adegan dua kali. Jalankan ulang.
- **`FileNotFoundError: … tim/penulis`**: langkah 1 belum dijalankan. Folder `penulis/` harus berada di dalam `tim/`.
- **`Tidak ada …config.json`**: kamu menjalankan program di luar folder `kantor-mini`. Jalankan `cd` dulu.
- **Suara membaca "satu sembilan empat lima"**: penulis menulis angka dengan simbol. Ulangi produksi; aturannya ada di
  `gaya-bahasa-lisan`.

## Dari setup saya: versi tutorial vs versi lengkap

| | Versi tutorial | Setup pribadi saya |
|---|---|---|
| Keahlian | 3 | 10: + pustaka pola hook viral, struktur retensi Shorts, judul dan CTA, pemeriksa "tulisan terasa AI", storyboard khusus kartun |
| Adegan | 5–8 adegan dengan keterangan visual | Storyboard kartun lengkap: kamera, ekspresi tokoh, dialog per adegan |

## Selanjutnya

Bab 16: agen **Pengisi suara**, yang memastikan nama asing dan kata sulit dibaca dengan benar.
