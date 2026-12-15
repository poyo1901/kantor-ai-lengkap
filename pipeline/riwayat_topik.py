"""riwayat_topik.py — SATU daftar topik yang pernah dibuat di SEMUA channel (temuan Bos 2026-11-21: topik lama masuk lagi,
mis. kisah kopi yang sama muncul di dua channel, atau satu topik terulang dua kali).

Sumber: run.json (topik) & youtube.json (judul tayang) di folder produksi + baris rencana Raka yang sudah lewat. Pengecekan
mirip memakai kata kunci (nama diri & kata ≥ 4 huruf, tanpa kata umum): ≥ 1 nama diri yang sama ATAU ≥ 50% kata kunci sama.

  python riwayat_topik.py "Legenda Kaldi dan kopi"     → cek satu topik
  python riwayat_topik.py --daftar                      → daftar ringkas untuk prompt
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import konfigurasi as konf

OUT = konf.OUTPUT
UMUM = set("""yang dan atau dari untuk dengan pada dalam adalah karena kenapa mengapa bagaimana tidak bukan sang para seorang sebuah
ini itu jadi malah lalu saat ketika usul asal legenda kisah cerita mitos fakta tahun abad dunia orang tokoh ternyata benda
temuan penemuan tak sengaja sengaja versi baru lama kuno raja putri desa negeri asli the and of a an in on at to for with how why
what when origin story legend myth accidental invention""".split())


def _kunci(teks: str) -> tuple[set[str], set[str]]:
    """(nama diri, kata kunci). Nama diri = kata berhuruf besar di tengah kalimat atau kata unik ≥ 6 huruf."""
    teks = re.sub(r"\(.*?\)", lambda m: " " + m.group(0)[1:-1] + " ", teks or "")
    kata = re.findall(r"[A-Za-zÀ-ÿĞğŞşİıÇçÖöÜü'-]+", teks)
    nama = {k.lower().strip("'-") for i, k in enumerate(kata) if k[:1].isupper() and i > 0 and len(k) >= 4 and k.lower() not in UMUM}
    kunci = {k.lower().strip("'-") for k in kata if len(k) >= 4 and k.lower() not in UMUM}
    return nama, kunci


def mirip(a: str, b: str) -> bool:
    na, ka = _kunci(a)
    nb, kb = _kunci(b)
    if na & nb:
        return True
    if not ka or not kb:
        return False
    return len(ka & kb) / min(len(ka), len(kb)) >= 0.5


def kumpulkan() -> list[dict]:
    """Semua topik yang pernah diproduksi/tayang: [{tanggal, folder, topik}] (unik per folder induk)."""
    hasil, lihat = [], set()
    for d in sorted(OUT.glob("20*-*")):
        if not d.is_dir():
            continue
        teks = []
        try:
            rj = json.loads((d / "run.json").read_text(encoding="utf-8")) if (d / "run.json").is_file() else {}
            teks.append(rj.get("topik") or "")
        except Exception:
            pass
        try:
            yt = json.loads((d / "youtube.json").read_text(encoding="utf-8")) if (d / "youtube.json").is_file() else {}
            teks.append(yt.get("judul") or "")
        except Exception:
            pass
        teks = [t for t in teks if t and len(t) > 3]
        if not teks:
            continue
        kunci = (d.name[:10], teks[0].lower()[:60])
        if kunci in lihat:
            continue
        lihat.add(kunci)
        hasil.append({"tanggal": d.name[:10], "folder": d.name, "topik": " · ".join(dict.fromkeys(teks))})
    return hasil


def cek(topik: str, kecuali_tanggal: str | None = None, kecuali_folder: str | None = None) -> dict | None:
    """Topik lama yang mirip (atau None). `kecuali_*` = produksi yang sedang dilanjutkan sendiri (jangan dianggap ganda)."""
    if not topik:
        return None
    for r in kumpulkan():
        if kecuali_tanggal and r["tanggal"] == kecuali_tanggal and (not kecuali_folder or r["folder"].startswith(kecuali_folder)):
            continue
        if any(mirip(topik, t) for t in r["topik"].split(" · ")):
            return r
    return None


def ringkas(n: int = 150) -> str:
    """Daftar untuk prompt Raka/Dimas/Sekar: topik terbaru lebih dulu."""
    baris = [f"- {r['tanggal']} {r['topik'][:90]}" for r in reversed(kumpulkan())]
    return "\n".join(baris[:n]) or "(belum ada)"


ATURAN = ("TOPIK TIDAK BOLEH MENGULANG: berikut SEMUA topik yang sudah pernah dibuat di channel mana pun (termasuk channel lain "
          "& yang sudah dijeda). Topik sama ATAU tokoh/benda/legenda yang sama dengan sudut lain = DILARANG. Pilih yang benar-benar baru.")


if __name__ == "__main__":
    if "--daftar" in sys.argv:
        print(ringkas())
    elif len(sys.argv) > 1:
        r = cek(" ".join(sys.argv[1:]))
        print(f"SUDAH PERNAH: {r['tanggal']} {r['topik']}" if r else "baru")
    else:
        print(__doc__)
