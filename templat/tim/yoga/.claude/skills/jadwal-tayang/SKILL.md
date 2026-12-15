---
name: jadwal-tayang
description: Mengatur jadwal tayang Shorts per channel (jam tayang, 1 video per hari, jarak antar channel). Gunakan saat menentukan atau mengubah jam tayang, saat ada video yang terlambat, atau saat Tari merekomendasikan jam baru.
---

# Jadwal Tayang

File: `catatan/jadwal-tayang.md` — satu baris per channel.

## Aturan
- **1 video per hari per channel** (keputusan Bos 2026-10-13).
- Jam tayang default **07:00 WIB** sampai ada data; zona waktu selalu Asia/Jakarta (+07:00).
- Antar channel beri jarak minimal 2 jam agar notifikasi & pengawasan tidak menumpuk.
- Produksi dijadwalkan dini hari; video harus disetujui Bos sebelum jam tayang. Jika belum disetujui saat jam tayang,
  **jangan tayang** — geser ke slot berikutnya dan beri tahu Raka.
- Perubahan jam tayang berdasarkan data Tari (minimal 2 minggu data) dan disetujui Bos.

## Format baris
```
| <channel> | <HH:MM WIB> | <hari aktif: setiap hari> | <alasan/sumber> | <diubah: tanggal> |
```
