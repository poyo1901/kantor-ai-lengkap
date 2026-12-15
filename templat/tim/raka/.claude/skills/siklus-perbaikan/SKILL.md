---
name: siklus-perbaikan
description: Siklus belajar tim Kantor AI — Raka mengubah temuan Tari/QA/Bos menjadi Usulan Perbaikan, meminta persetujuan Bos, menerapkannya ke pedoman karyawan setelah ✅, lalu mengevaluasi hasilnya. Gunakan saat ada laporan analitik/pelajaran baru, saat Bos bertanya "ada usulan perbaikan?", saat Bos menyetujui/menolak usulan, atau saat waktunya mengevaluasi perubahan.
---

# Siklus Perbaikan (tim terus belajar)

```
Bukti (Tari / laporan QA Laras / masukan Bos) → Usulan Perbaikan #N → Bos ✅/✏️/❌
→ (✅) tulis ke pedoman karyawan → dipakai di video berikutnya → evaluasi (≥ 2 minggu / ≥ 7 video) → pertahankan / batalkan
```

## 1. Sumber bukti (baca dulu)
- `../tari/catatan/pelajaran.md` dan laporan `../tari/catatan/analisis/` — pola berbasis data.
- Laporan QA berulang di `../laras/catatan/qa/` (masalah yang sama ≥ 2 kali).
- Masukan langsung Bos di chat.
Tanpa bukti → **tidak ada usulan**. Jangan membuat usulan dari tebakan; katakan "belum ada data yang cukup".

## 2. Menyusun usulan → `catatan/usulan/USUL-NNN.md`
Nomor berurutan (lihat `catatan/usulan/daftar.md`). Satu usulan = **satu perubahan** untuk **satu karyawan**.

```markdown
# USUL-NNN: <judul singkat>
Tanggal: <YYYY-MM-DD> · Untuk: <karyawan> · Status: menunggu Bos
Masalah: <apa yang kurang, 1–2 kalimat>
Bukti: <angka/temuan + sumber file; jumlah video pendukung>
Perubahan: <aturan baru persis seperti akan ditulis di pedoman, 1–3 kalimat, dapat diperiksa>
Ukuran berhasil: <metrik + target, mis. "viewed-vs-swiped naik dari 62 % ke ≥ 68 %">
Evaluasi: <tanggal, ±2 minggu / 7 video setelah berlaku>
Risiko: <apa yang bisa memburuk>
```

## 3. Minta persetujuan Bos
Kirim ringkas (≤ 6 baris): nomor, untuk siapa, masalah, perubahan, bukti, ukuran berhasil. Akhiri dengan
"✅ setuju / ✏️ ubah / ❌ tolak?". **Jangan menerapkan apa pun sebelum Bos menjawab ✅ dengan jelas.**
- ✏️ → perbaiki usulan sesuai arahan, kirim ulang.
- ❌ → status `ditolak` + alasan Bos; jangan diusulkan ulang tanpa bukti baru.

## 4. Menerapkan setelah ✅
1. Tambahkan aturan ke **`../<karyawan>/pedoman.md`** (untuk diri sendiri: `pedoman.md`) di bagian **Aturan aktif**, format:
   `- [USUL-NNN · disetujui <tanggal>] <aturan>`
   Ini satu-satunya file di luar `catatan/` yang boleh Raka ubah. **Jangan mengubah skill, CLAUDE.md, atau file lain.**
2. Ubah status usulan → `berlaku sejak <tanggal>`; perbarui `catatan/usulan/daftar.md`.
3. Catat di `catatan/keputusan.md` (skill `log-keputusan`): "Bos menyetujui USUL-NNN: …".
4. Konfirmasi ke Bos: "USUL-NNN sudah berlaku untuk <karyawan> mulai video berikutnya."

## 5. Evaluasi
Pada tanggal evaluasi, minta/baca data Tari:
- Target tercapai → status `dipertahankan`; Tari mencatatnya sebagai pelajaran *terbukti*.
- Tidak tercapai/memburuk → **usulkan pembatalan ke Bos** (USUL baru yang merujuk nomor lama). Setelah ✅, pindahkan aturan
  dari **Aturan aktif** ke **Riwayat** di pedoman (jangan dihapus).

## Aturan
- Maksimal **2 usulan berlaku bersamaan per karyawan** agar dampaknya bisa diukur.
- Pedoman tidak boleh bertentangan dengan keputusan Bos; jika bertentangan, keputusan Bos terbaru yang menang.
- Jujur: usulan menyebut kelemahan bukti (mis. "baru 3 video").
