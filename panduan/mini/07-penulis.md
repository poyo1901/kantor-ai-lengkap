# 07 — Agen AI Pertama: Penulis Naskah

> **Setelah bab ini kamu bisa:**
> - membuat karyawan AI pertama: **penulis naskah**;
> - menyuruhnya menulis naskah video pertamamu.
>
> **Kenapa penting:** Penulis adalah inti kantor. Setelah bab ini kamu sudah bisa melihat AI bekerja untukmu.
>
> **Untuk AI yang memandu:** jelaskan beda `CLAUDE.md` (buku aturan) dan skill (keahlian) dengan bahasa sederhana.
> Kedua file dibuat dari kotak hijau, isinya persis sama. Jangan mengubahnya kecuali pemakai memintanya.

## Cara kerjanya

Claude Code punya kebiasaan penting: setiap kali dijalankan di sebuah folder, ia **membaca file `CLAUDE.md`** di folder
itu dan menganggapnya sebagai aturan kerjanya. Ia juga membaca **keahlian** (*skill*) di folder `.claude/skills/`.

Jadi untuk membuat "agen penulis naskah", kita cukup menyiapkan satu folder bernama `penulis/` berisi:

```
penulis/
  CLAUDE.md                               ← buku aturan: siapa dia, tugasnya, larangannya
  .claude/skills/naskah-shorts/SKILL.md   ← keahlian: cara menulis naskah Shorts + format jawabannya
```

Setiap pagi, program kita menjalankan Claude **di dalam folder itu**. Claude membaca aturan dan keahliannya, lalu
bekerja sebagai penulis naskah. **Satu folder = satu agen.** Mau menambah agen lain (misalnya pemeriksa fakta)?
Cukup buat folder baru dengan aturannya sendiri.

## Langkah

### 1. Buat folder agen penulis

::: jalur windows
```powershell
mkdir penulis\.claude\skills\naskah-shorts
```
:::

::: jalur mac
```mac
mkdir -p penulis/.claude/skills/naskah-shorts
```
:::

::: jalur vps
```bash
mkdir -p penulis/.claude/skills/naskah-shorts
```
:::

Di Windows, folder yang namanya diawali titik (`.claude`) memang tidak tampil di File Explorer. Itu normal.

### 2. Buat buku aturannya

::: jalur windows
```powershell
notepad penulis\CLAUDE.md
```
:::

::: jalur mac
```mac
nano penulis/CLAUDE.md
```
:::

::: jalur vps
```bash
nano penulis/CLAUDE.md
```
:::


<!-- sisip: penulis/CLAUDE.md -->
```buat penulis/CLAUDE.md
# Agen Penulis Naskah YouTube Shorts

Kamu agen penulis naskah di sebuah kantor kecil yang membuat satu YouTube Short setiap hari.

## Tugas
Menulis naskah video pendek berbahasa Indonesia (40–55 detik dibacakan) tentang topik yang diberikan, mengikuti
skill `naskah-shorts`.

## Aturan
- Hanya fakta yang kamu yakini benar. Bila ragu, cek dengan pencarian web. Jangan mengarang angka, tanggal, atau kutipan.
- Bila sebuah cerita hanya "konon" (versi populer yang belum pasti), katakan begitu.
- Bahasa lisan yang enak didengar: kalimat pendek, tanpa singkatan, angka ditulis seperti diucapkan bila perlu.
- Balas **hanya** dengan JSON sesuai format di skill, tanpa teks lain.
```
<!-- /sisip -->

Perhatikan aturan pertama: **jangan mengarang fakta**. Agen boleh mencari di internet untuk memastikan.

### 3. Buat keahliannya

Keahlian (skill) berisi resep naskah yang bagus: kalimat pembuka yang membuat penasaran (*hook*), isi yang berurutan,
penutup yang membekas, panjang 95–120 kata, dan **format jawaban JSON** yang bisa dibaca program kita.

::: jalur windows
```powershell
notepad penulis\.claude\skills\naskah-shorts\SKILL.md
```
:::

::: jalur mac
```mac
nano penulis/.claude/skills/naskah-shorts/SKILL.md
```
:::

::: jalur vps
```bash
nano penulis/.claude/skills/naskah-shorts/SKILL.md
```
:::

<!-- sisip: penulis/.claude/skills/naskah-shorts/SKILL.md -->
````buat penulis/.claude/skills/naskah-shorts/SKILL.md
---
name: naskah-shorts
description: Menulis naskah YouTube Shorts 40–55 detik (hook, isi, penutup) dalam format JSON untuk pipeline video.
---

# Naskah Shorts

## Struktur
1. **Hook (kalimat 1):** mengejutkan atau memancing rasa penasaran dalam 3 detik pertama. Jangan dibuka dengan "Halo" atau "Tahukah kamu".
2. **Isi (kalimat 2–8):** ceritakan berurutan: siapa, di mana, apa yang terjadi, kenapa itu penting. Satu gagasan per kalimat.
3. **Penutup (kalimat terakhir):** makna yang membekas atau fakta penutup yang bikin orang ingin membagikan.

## Ukuran
- 95–120 kata total (±40–55 detik dengan kecepatan baca normal).
- 7–10 kalimat, masing-masing ≤ 20 kata.

## Format balasan (JSON saja)
```json
{
  "judul": "≤ 70 karakter, memancing rasa ingin tahu, boleh 1 emoji",
  "kalimat": ["kalimat 1 (hook)", "kalimat 2", "..."],
  "deskripsi": "2–3 kalimat ringkasan + 1 baris 'Sumber: …'",
  "tags": ["5–8 tag", "huruf kecil"]
}
```
````
<!-- /sisip -->

**JSON** adalah cara menulis data yang mudah dibaca program: setiap isian punya nama (`"judul"`, `"kalimat"`, …).
Karena jawabannya selalu berbentuk sama, program kita bisa langsung mengambil judul dan kalimatnya.

### 4. Suruh agen menulis naskah pertamanya

Perintah ini masuk ke folder `penulis`, memberi tugas ke agen, lalu kembali ke folder kantor. Bagian
`--allowedTools` membatasi alat yang boleh dipakai agen: **hanya** mencari di web, membaca halaman web, dan memakai
keahliannya. Agen tidak bisa mengubah file atau menjalankan perintah lain di komputer kamu.

::: jalur windows
```powershell
cd penulis
claude -p "Tulis naskah YouTube Short tentang penemuan microwave oleh Percy Spencer. Ikuti skill naskah-shorts. Balas hanya JSON." --allowedTools "WebSearch,WebFetch,Skill"
cd ..
```
:::

::: jalur mac
```mac
cd penulis
claude -p "Tulis naskah YouTube Short tentang penemuan microwave oleh Percy Spencer. Ikuti skill naskah-shorts. Balas hanya JSON." --allowedTools "WebSearch,WebFetch,Skill"
cd ..
```
:::

::: jalur vps
```bash
cd penulis
claude -p "Tulis naskah YouTube Short tentang penemuan microwave oleh Percy Spencer. Ikuti skill naskah-shorts. Balas hanya JSON." --allowedTools "WebSearch,WebFetch,Skill"
cd ..
```
:::

Tunggu 30–90 detik (agen mungkin mencari di internet dulu).

```hasil
{
  "judul": "Cokelat Meleleh di Saku, Lahirlah Microwave 🍫",
  "kalimat": [
    "Tahun 1945, cokelat di saku seorang insinyur tiba-tiba meleleh tanpa sebab.",
    "Namanya Percy Spencer, dan ia sedang berdiri di depan mesin radar.",
    ...
  ],
  "deskripsi": "...\nSumber: Smithsonian Magazine",
  "tags": ["microwave", "sejarah", "penemuan", ...]
}
```

Baca naskahnya. Apakah enak didengar? Bila ingin gaya yang berbeda (lebih santai, lebih lucu, lebih serius), kamu bisa
mengubah aturan di `penulis/CLAUDE.md`, misalnya dengan meminta Claude:
`claude "Di penulis/CLAUDE.md, tambahkan aturan: gaya bahasa santai seperti ngobrol dengan teman"`.

## Cek berhasil

Kamu berhasil bila jawaban agen berbentuk JSON yang berisi `judul`, `kalimat` (7–10 kalimat), `deskripsi`, dan `tags`.

## Kalau gagal

- **Jawabannya berupa teks biasa, bukan JSON**: pastikan perintah dijalankan **di dalam folder `penulis`** (langkah
  `cd penulis`), karena di sanalah aturan dan keahliannya berada.
- **Claude meminta izin memakai alat lain**: itu disengaja. Agen hanya diberi alat untuk mencari dan membaca web. Program
  kita yang menyimpan hasilnya, jadi agen tidak perlu menulis file.
- **"You've hit your limit"**: kuota Claude Pro sedang habis. Tunggu sampai jam reset yang disebutkan.

**Berikutnya:** [08 — Suara](08-suara.md)
