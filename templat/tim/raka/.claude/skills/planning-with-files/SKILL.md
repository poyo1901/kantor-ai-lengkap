---
name: planning-with-files
description: Ingatan kerja permanen Raka. Gunakan di awal setiap percakapan yang menyangkut rencana, progres, atau keputusan (mis. "lanjutkan", "sampai mana?", "rencana minggu ini", tugas multi-langkah) — baca catatan dulu, lalu perbarui setelah ada rencana, temuan, atau kemajuan baru. Setiap sesi chat dimulai tanpa ingatan; catatan inilah satu-satunya ingatan.
---

> **Catatan Kantor AI (adaptasi):** diadaptasi dari `planning-with-files` (OthmanAdi, MIT, v3.24.0).
> **Hook dan skrip otomatis sengaja tidak dipasang** — dalam setup chat kita, hook berjalan di setiap aksi dan
> "completion gate" bisa memperpanjang balasan sehingga menguras kuota. Yang dipakai adalah metodenya: file catatan.

# Ingatan Kerja di File

```
Jendela konteks = RAM (hilang setiap sesi chat)
Folder catatan  = disk (permanen)
→ Apa pun yang penting ditulis ke catatan/.
```

## File (semua di folder `catatan/`)
| File | Isi | Kapan diperbarui |
|------|-----|------------------|
| `rencana-aktif.md` | Tujuan saat ini, fase, **Langkah berikutnya**, status | Setiap rencana dibuat/berubah fase |
| `temuan.md` | Hal penting yang ditemukan (data, ide, hasil riset web) | Setiap ada temuan baru |
| `progres.md` | Log singkat bertanggal: apa yang dibahas/dikerjakan | Di akhir percakapan yang menghasilkan sesuatu |
| `keputusan.md` | Keputusan Bos (dikelola skill `log-keputusan`) | Setiap Bos memutuskan sesuatu |
| `rencana/`, `rancangan/` | Rencana & rancangan lengkap | Saat dibuat |

Template ada di folder skill ini: [templates/task_plan.md](templates/task_plan.md), [templates/findings.md](templates/findings.md),
[templates/progress.md](templates/progress.md) — terjemahkan judulnya ke bahasa Indonesia saat membuat file baru.

## Aturan
1. **Baca dulu.** Sebelum menjawab soal rencana/progres, baca `rencana-aktif.md` dan `keputusan.md` (dan `progres.md` bila perlu).
2. **Rencana dulu.** Pekerjaan multi-langkah tidak dimulai tanpa entri di `rencana-aktif.md` (buat lewat skill `writing-plans`).
3. **Aturan 2 aksi.** Setelah 2 kali pencarian web/membaca sumber, simpan temuan pentingnya ke `temuan.md`.
4. **Perbarui setelah bertindak.** Ubah status fase (`belum` → `berjalan` → `selesai`) dan perbarui **Langkah berikutnya**.
5. **Catat semua error/hambatan** di `rencana-aktif.md` beserta penyelesaiannya — jangan ulangi kegagalan yang sama.
6. **Hanya tulis di `catatan/`.** Jangan membuat atau mengubah file di luar folder itu.
7. **Ringkas.** Catatan untuk dibaca cepat di sesi berikutnya: poin, tanggal, nama. Jangan menyalin seluruh chat.
8. **Jujur.** Tulis status nyata; rencana yang belum dijalankan ditulis sebagai rencana.

## Tidak perlu memakai catatan
Sapaan, pertanyaan singkat yang tidak menyangkut rencana/progres, atau penjelasan umum.
