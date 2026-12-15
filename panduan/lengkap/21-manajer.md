# 21 — Agen Manajer: Laporan Harian dan Tim yang Belajar

> **Setelah bab ini kamu bisa:**
> - menambah **manajer** yang menulis laporan harian singkat untukmu;
> - mengubah temuan analis menjadi aturan tim, yang baru berlaku setelah **kamu setujui**.
>
> **Kenapa penting:** Kantor makin pintar setiap minggu, tapi keputusan tetap di tanganmu.
>
> **Untuk AI yang memandu:** pastikan bab 20 sudah selesai. Bab ini mengganti `agen.py`.

## Siklus belajar

```
 agen Analis (statistik)  ─┐
                           ├──▶ agen Manajer menyaring ──▶ usulan bernomor ──▶ ANDA: setujui / tolak
 riwayat QC (masalah yang  ─┘                                                        │
 berulang 2 kali atau lebih)                                                         ▼
                                                     tim/<agen>/pedoman.md ◀── aturan masuk ke pedoman agen itu
                                                              │
                                                              ▼
                                         agen.py menyertakan pedoman di SETIAP tugas agen itu
```

Inilah cara kantor kamu **makin bagus dari minggu ke minggu**, tanpa kamu menyunting keahlian agen sendiri. Pedoman
adalah file biasa (`tim/penulis/pedoman.md`, dan seterusnya). Kamu boleh membuka, mengubah, atau menghapus barisnya
kapan saja.

## Langkah

### 1. Buat folder agen manajer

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
mkdir tim\manajer\.claude\skills\laporan-harian, tim\manajer\.claude\skills\usulan-perbaikan
```
:::

::: jalur mac
```mac
mkdir -p tim/manajer/.claude/skills/laporan-harian tim/manajer/.claude/skills/usulan-perbaikan
```
:::

::: jalur vps
```bash
mkdir -p tim/manajer/.claude/skills/laporan-harian tim/manajer/.claude/skills/usulan-perbaikan
```
:::

### 2. Buku aturan

::: jalur windows
```powershell
notepad tim\manajer\CLAUDE.md
```
:::

::: jalur mac vps
```laptop
nano tim/manajer/CLAUDE.md
```
:::

<!-- sisip: tim/manajer/CLAUDE.md -->
```buat tim/manajer/CLAUDE.md
# Agen Manajer

Kamu manajer sebuah kantor kecil berisi agen AI yang membuat YouTube Shorts setiap hari: riset, penulis, pengisi
suara, editor video, quality control, publisher, dan analis. Pemilik kantor adalah atasanmu.

## Tugas
- **Laporan harian** untuk pemilik: ikuti skill `laporan-harian`.
- **Usulan perbaikan**: ubah temuan analis dan QC menjadi aturan yang jelas untuk agen tertentu, ikuti skill
  `usulan-perbaikan`. Aturan baru berlaku hanya setelah pemilik menyetujuinya.

## Aturan
- Singkat dan jujur. Pemilik membaca laporanmu di HP. Kabar buruk disampaikan apa adanya, beserta langkah berikutnya.
- Jangan mengarang angka atau kejadian. Semua dari data yang diberikan.
- Kamu tidak mengubah file. Balas dengan isi yang diminta saja; program yang menyimpannya.
```
<!-- /sisip -->

### 3. Keahlian laporan harian

::: jalur windows
```powershell
notepad tim\manajer\.claude\skills\laporan-harian\SKILL.md
```
:::

::: jalur mac vps
```laptop
nano tim/manajer/.claude/skills/laporan-harian/SKILL.md
```
:::

<!-- sisip: tim/manajer/.claude/skills/laporan-harian/SKILL.md -->
````buat tim/manajer/.claude/skills/laporan-harian/SKILL.md
---
name: laporan-harian
description: Menulis laporan harian singkat untuk pemilik kantor dari status produksi hari ini (tahap yang selesai, hasil QC, unggahan, galat di log). Gunakan setiap kali diminta laporan harian.
---

# Laporan Harian

Pemilik membaca laporan ini di HP dalam 30 detik. Tulis dalam Markdown, paling banyak 12 baris:

```markdown
**Laporan <tanggal> · <nama channel>**
<status satu baris: ✅ selesai dan terjadwal / ⏳ menunggu persetujuan / ⚠️ bermasalah / 💤 belum jalan>

- Topik: <topik>
- Video: <judul> · tayang <jam> (atau: belum diunggah, karena …)
- QC: <LOLOS di putaran ke-N / REVISI karena …>
- <hal penting lain: topik ditolak riset, revisi, suara cadangan dipakai, galat>

**Perlu Anda lakukan:** <tindakan konkret, atau "tidak ada">
```

## Aturan
- Status dipilih dari data: ada `youtube.json` → terjadwal; ada `menunggu.json` tanpa keputusan → menunggu
  persetujuan; ada galat di log tanpa video → bermasalah.
- Galat dijelaskan dengan bahasa awam (misalnya "kuota Claude habis, produksi dilanjutkan otomatis besok") dan apa
  yang harus pemilik lakukan, bila ada.
- Jangan menyalin log mentah.
````
<!-- /sisip -->

### 4. Keahlian usulan perbaikan

::: jalur windows
```powershell
notepad tim\manajer\.claude\skills\usulan-perbaikan\SKILL.md
```
:::

::: jalur mac vps
```laptop
nano tim/manajer/.claude/skills/usulan-perbaikan/SKILL.md
```
:::

<!-- sisip: tim/manajer/.claude/skills/usulan-perbaikan/SKILL.md -->
````buat tim/manajer/.claude/skills/usulan-perbaikan/SKILL.md
---
name: usulan-perbaikan
description: Menyaring usulan dari agen analis dan pola masalah QC menjadi paling banyak 3 aturan baru yang jelas untuk agen tertentu, siap disetujui pemilik. Gunakan setiap kali diminta memproses usulan perbaikan.
---

# Usulan Perbaikan

Aturan baru adalah cara tim **belajar**. Setelah pemilik menyetujui, aturan masuk ke `pedoman.md` agen itu dan
dipatuhi di setiap tugas berikutnya.

## Bahan
- Usulan baru dari agen analis (berdasarkan statistik YouTube).
- Ringkasan masalah QC 14 hari terakhir (masalah yang berulang = kandidat aturan).
- Pedoman yang sudah berlaku tiap agen (jangan mengusulkan yang sudah ada).

## Langkah
1. Gabungkan usulan yang mirip. Buang yang bertentangan dengan pedoman yang sudah berlaku.
2. Masalah QC yang muncul **2 kali atau lebih** layak dijadikan aturan untuk agen yang membuat kesalahan itu.
3. Pilih **paling banyak 3** usulan terkuat.
4. Tulis setiap aturan sebagai **perintah singkat yang bisa dicek**: "Hook menyebut tokoh dan benda di 6 kata pertama",
   bukan "Buat hook lebih menarik".

## Format balasan (JSON saja)
```json
{"usulan": [
  {"agen": "penulis", "aturan": "...", "alasan": "1 kalimat: dari data apa", "sumber": "analis/qc"}
]}
```
Bila tidak ada yang layak: `{"usulan": []}`.
````
<!-- /sisip -->

### 5. Ganti `agen.py` (pedoman ikut dikirim)

Tambahannya hanya 3 baris: bila ada `pedoman.md` di folder agen, isinya ditambahkan ke setiap tugas.

::: jalur windows
```powershell
notepad agen.py
```
Notepad membuka file lama. Tekan **Ctrl + A** (pilih semua), klik **Salin semua** di kotak hijau di bawah, kembali ke Notepad, tekan **Ctrl + V**. Isi lama langsung terganti. Simpan dengan **Ctrl + S**.
:::

::: jalur mac vps
Hapus file lama dulu, lalu buat lagi dengan isi baru:

```laptop
rm agen.py && nano agen.py
```
:::

<!-- sisip: agen.py -->
````buat agen.py
"""agen.py — satu cara memanggil setiap agen di tim/<nama>/ (dipakai semua program agen).

Agen = Claude Code yang dijalankan di foldernya sendiri: ia membaca CLAUDE.md (aturan) dan .claude/skills/ (keahlian)
di folder itu. Agen hanya boleh memakai alat yang diizinkan di sini — tidak ada terminal.
Bila ada tim/<nama>/pedoman.md (aturan tambahan yang Anda setujui, bab 21), isinya ikut dikirim di setiap tugas.
"""
import json
import shutil
import subprocess
from pathlib import Path

DIR = Path(__file__).resolve().parent
CLAUDE = shutil.which("claude") or str(Path.home() / ".local/bin/claude")


def tanya(nama: str, prompt: str, model: str = "sonnet", alat: str = "WebSearch,WebFetch,Skill",
          batas_detik: int = 1800, folder_tambahan: Path | None = None) -> str:
    """Jalankan agen tim/<nama>/ dengan satu tugas, kembalikan jawabannya (teks).
    folder_tambahan = folder lain yang boleh DIBACA agen (mis. gambar cuplikan untuk agen QC)."""
    ruang = DIR / "tim" / nama
    pedoman = ruang / "pedoman.md"
    if pedoman.exists() and pedoman.read_text(encoding="utf-8").strip():
        prompt += "\n\nPEDOMAN TAMBAHAN dari pemilik (wajib dipatuhi, berlaku di atas skill):\n" + pedoman.read_text(encoding="utf-8")
    perintah = [CLAUDE, "-p", prompt, "--output-format", "json", "--model", model, "--allowedTools", alat]
    if folder_tambahan:
        perintah += ["--add-dir", str(folder_tambahan)]
    r = subprocess.run(perintah, cwd=ruang, capture_output=True, text=True, encoding="utf-8", errors="replace",
                       timeout=batas_detik)
    try:
        jawab = json.loads(r.stdout)
    except ValueError:
        raise RuntimeError(f"Agen {nama} tidak menjawab dengan benar: {(r.stderr or r.stdout)[-300:]}")
    teks = jawab.get("result") or ""
    if jawab.get("is_error") or "limit" in teks.lower()[:200]:
        raise RuntimeError(f"Agen {nama} gagal / kuota habis: {teks[:300]}")
    return teks


def ambil_json(teks: str) -> dict:
    """Ambil objek JSON dari jawaban agen (kadang diberi teks atau ``` di sekitarnya)."""
    return json.loads(teks[teks.find("{"): teks.rfind("}") + 1])
````
<!-- /sisip -->

### 6. Program agen manajer: `manajer.py`

::: jalur windows
```powershell
notepad manajer.py
```
:::

::: jalur mac vps
```laptop
nano manajer.py
```
:::

<!-- sisip: manajer.py -->
```buat manajer.py
"""manajer.py — agen Manajer: laporan harian, usulan perbaikan, dan pedoman tim yang Anda setujui.

    python manajer.py laporan           laporan hari ini → hasil/laporan/harian-<tanggal>.md
    python manajer.py usulan            saring usulan analis + masalah QC → daftar usulan bernomor
    python manajer.py setujui 3         usulan nomor 3 masuk pedoman.md agen itu (berlaku mulai tugas berikutnya)
    python manajer.py tolak 3           usulan nomor 3 dibuang
    python manajer.py pedoman           tampilkan pedoman semua agen
"""
import datetime as dt
import json
import sys

from agen import DIR, ambil_json, tanya
from pengaturan import ARGUMEN, CONFIG, HASIL, model

AGEN = ["riset", "penulis", "suara", "video", "qc", "publisher", "analis"]
F_USUL = HASIL / "usulan.json"


def baca(f, bawaan=""):
    return f.read_text(encoding="utf-8") if f.exists() else bawaan


def laporan(tanggal: str = "") -> str:
    tgl = tanggal or dt.date.today().isoformat()
    folder = HASIL / tgl
    berkas = sorted(p.name for p in folder.iterdir()) if folder.exists() else []
    data = {"tanggal": tgl, "channel": CONFIG["channel"], "file_hasil": berkas,
            "topik": baca(folder / "topik.txt").strip(),
            "qc": json.loads(baca(folder / "qc.json", "{}")), "riwayat_qc": json.loads(baca(folder / "qc-riwayat.json", "[]")),
            "publikasi_judul": json.loads(baca(folder / "publikasi.json", "{}")).get("judul"),
            "youtube": json.loads(baca(folder / "youtube.json", "{}")),
            "menunggu": json.loads(baca(folder / "menunggu.json", "{}")), "keputusan": json.loads(baca(folder / "keputusan.json", "{}")),
            "log_terakhir": baca(HASIL / "log.txt").splitlines()[-40:]}
    teks = tanya("manajer", "Tulis laporan harian. Ikuti skill laporan-harian. Balas hanya laporannya dalam Markdown.\n\n"
                            + json.dumps(data, ensure_ascii=False, indent=1), model("manajer"), alat="Skill", batas_detik=600)
    (HASIL / "laporan").mkdir(parents=True, exist_ok=True)
    (HASIL / "laporan" / f"harian-{tgl}.md").write_text(teks.strip() + "\n", encoding="utf-8")
    return teks.strip()


def masalah_qc(hari: int = 14) -> list[str]:
    batas = (dt.date.today() - dt.timedelta(days=hari)).isoformat()
    hasil = []
    for f in sorted(HASIL.glob("*/qc-riwayat.json")):
        if f.parent.name >= batas:
            for q in json.loads(f.read_text(encoding="utf-8")):
                hasil += [f"[{m['bagian']}] {m['apa']}" for m in q.get("masalah", [])]
    return hasil


def proses_usulan() -> list[dict]:
    semua = json.loads(baca(F_USUL, "[]"))
    baru = [u for u in semua if u["status"] == "baru"]
    pedoman = {a: baca(DIR / "tim" / a / "pedoman.md") for a in AGEN}
    jawab = ambil_json(tanya("manajer", "Proses usulan perbaikan. Ikuti skill usulan-perbaikan. Balas hanya JSON.\n\n"
                                        f"USULAN ANALIS:\n{json.dumps(baru, ensure_ascii=False, indent=1)}\n\n"
                                        f"MASALAH QC 14 HARI:\n{json.dumps(masalah_qc(), ensure_ascii=False, indent=1)}\n\n"
                                        f"PEDOMAN YANG SUDAH BERLAKU:\n{json.dumps(pedoman, ensure_ascii=False, indent=1)}",
                             model("manajer"), alat="Skill", batas_detik=600))
    for u in baru:
        u["status"] = "diproses"
    tgl = dt.date.today().isoformat()
    for u in jawab.get("usulan", []):
        if u.get("agen") in AGEN and u.get("aturan"):
            semua.append(dict(u, id=max([x["id"] for x in semua] or [0]) + 1, tanggal=tgl, status="menunggu"))
    F_USUL.write_text(json.dumps(semua, ensure_ascii=False, indent=1), encoding="utf-8")
    return [u for u in semua if u["status"] == "menunggu"]


def putuskan(nomor: int, setuju: bool) -> str:
    semua = json.loads(baca(F_USUL, "[]"))
    u = next((x for x in semua if x["id"] == nomor and x["status"] == "menunggu"), None)
    if not u:
        return f"Usulan {nomor} tidak ada atau sudah diputuskan."
    u["status"] = "disetujui" if setuju else "ditolak"
    if setuju:
        f = DIR / "tim" / u["agen"] / "pedoman.md"
        awal = baca(f) or f"# Pedoman agen {u['agen']}\n\nAturan tambahan yang disetujui pemilik.\n\n"
        f.write_text(awal + f"- {u['aturan']} _(disetujui {dt.date.today()}, usulan #{nomor})_\n", encoding="utf-8")
    F_USUL.write_text(json.dumps(semua, ensure_ascii=False, indent=1), encoding="utf-8")
    return f"Usulan {nomor} {u['status']}." + (f" Masuk ke tim/{u['agen']}/pedoman.md" if setuju else "")


def main() -> int:
    perintah = ARGUMEN[0] if ARGUMEN else ""
    if perintah == "laporan":
        print(laporan(ARGUMEN[1] if len(ARGUMEN) > 1 else ""))
    elif perintah == "usulan":
        print("Agen manajer menyaring usulan… (kurang dari 1 menit)")
        for u in proses_usulan():
            print(f"  #{u['id']} [{u['agen']}] {u['aturan']}\n       alasan: {u['alasan']}")
        print("Setujui dengan: python manajer.py setujui <nomor>   ·   tolak: python manajer.py tolak <nomor>")
    elif perintah in ("setujui", "tolak") and len(ARGUMEN) > 1:
        print(putuskan(int(ARGUMEN[1]), perintah == "setujui"))
    elif perintah == "pedoman":
        for a in AGEN:
            isi = baca(DIR / "tim" / a / "pedoman.md").strip()
            if isi:
                print(isi + "\n")
    else:
        print(__doc__)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
```
<!-- /sisip -->

### 7. Coba laporan harian

::: jalur windows
```powershell
.venv\Scripts\python.exe manajer.py laporan
```
:::

::: jalur mac
```mac
.venv/bin/python manajer.py laporan
```
:::

::: jalur vps
```bash
.venv/bin/python manajer.py laporan
```
:::

```hasil
**Laporan 2026-11-10 · Asal-Usul Tak Terduga**
✅ Selesai dan terjadwal

- Topik: Penisilin — jamur di cawan petri Alexander Fleming (1928)
- Video: Jamur nakal yang menyelamatkan jutaan nyawa 🦠 · tayang 17:00
- QC: LOLOS di putaran ke-2 (putaran 1: emoji api tidak cocok dengan cerita jamur)

**Perlu Anda lakukan:** tidak ada
```

Laporan juga tersimpan di `hasil/laporan/harian-<tanggal>.md`. Mulai bab 22, laporan ini dikirim ke HP kamu lewat
Discord.

### 8. 🙋 Proses usulan dan putuskan

::: jalur windows
```powershell
.venv\Scripts\python.exe manajer.py usulan
```
:::

::: jalur mac
```mac
.venv/bin/python manajer.py usulan
```
:::

::: jalur vps
```bash
.venv/bin/python manajer.py usulan
```
:::

```hasil
Agen manajer menyaring usulan… (kurang dari 1 menit)
  #3 [penulis] Hook selalu menyebut tokoh dan benda konkret di 6 kata pertama.
       alasan: 3 video terbaik memakai pola ini (analis)
  #4 [video] Jangan memakai emoji api kecuali kalimatnya tentang api atau panas.
       alasan: QC menolak 2 kali minggu ini karena emoji api salah konteks (qc)
Setujui dengan: python manajer.py setujui <nomor>   ·   tolak: python manajer.py tolak <nomor>
```

Baca setiap usulan. Setujui yang masuk akal, tolak yang tidak:

::: jalur windows
```powershell
.venv\Scripts\python.exe manajer.py setujui 3
```
:::

::: jalur mac
```mac
.venv/bin/python manajer.py setujui 3
```
:::

::: jalur vps
```bash
.venv/bin/python manajer.py setujui 3
```
:::

```hasil
Usulan 3 disetujui. Masuk ke tim/penulis/pedoman.md
```

Lihat semua pedoman yang berlaku:

::: jalur windows
```powershell
.venv\Scripts\python.exe manajer.py pedoman
```
:::

::: jalur mac
```mac
.venv/bin/python manajer.py pedoman
```
:::

::: jalur vps
```bash
.venv/bin/python manajer.py pedoman
```
:::

> Belum ada usulan? Wajar bila analis belum berjalan (butuh 3 video publik) dan QC belum menemukan masalah berulang.
> Jalankan langkah ini lagi setelah analisis mingguan pertama.

## Cek berhasil

- `manajer.py laporan` menulis laporan singkat sesuai keadaan produksi hari ini.
- `manajer.py setujui <nomor>` membuat atau menambah `tim/<agen>/pedoman.md`.
- Produksi berikutnya mematuhi aturan baru itu (lihat hasil agen yang bersangkutan).

## Kalau gagal

- **`Usulan 3 tidak ada atau sudah diputuskan`**: nomornya salah atau sudah disetujui/ditolak. Jalankan
  `manajer.py usulan` untuk melihat daftar terbaru.
- **Aturan baru membuat hasil memburuk**: buka `tim/<agen>/pedoman.md`, hapus baris aturan itu, simpan. Berlaku di
  tugas berikutnya.
- **Laporan menyebut "belum jalan" padahal produksi sudah selesai**: laporan dibuat untuk tanggal **hari ini**. Untuk
  tanggal lain: `manajer.py laporan 2026-11-09`.

## Dari setup saya: versi tutorial vs versi lengkap

| | Versi tutorial | Setup pribadi saya |
|---|---|---|
| Laporan | Harian per channel | Harian + mingguan, dikirim ke Discord, dengan ingatan antar hari |
| Perintah | kamu menjalankan `manajer.py` | kamu bisa **mengobrol** dengan manajer di Discord atau panel: "lewati besok", "ganti topik Kamis", "ulang video hari ini" |
| Evaluasi aturan | Manual | Aturan baru dinilai ulang otomatis setelah 2 minggu / 7 video |

## Selanjutnya

Bab 22: persetujuan dari HP. Video yang lolos QC dikirim ke Discord, dan kamu cukup menekan ✅ atau ❌.
