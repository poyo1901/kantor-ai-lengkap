"""siapkan_tim.py — bangun ruang kerja 8 karyawan dari templat edisi kosong (dijalankan installer / sekali di awal).

    python siapkan_tim.py [--perbarui] [--coba]

Sumber: <instalasi>/templat/tim/<id>/ (CLAUDE.md, .claude/skills, pedoman.md, catatan awal) → konfigurasi.TIM.
Penanda {{SAPAAN}} {{PEMILIK}} {{URL_PANEL}} {{KANTOR_CLI}} {{ZONA_LABEL}} diisi dari kantor.toml, dan nama karyawan diganti
bila [tim] di kantor.toml memberi nama lain (mis. raka = "Budi").

Aman diulang: tanpa --perbarui hanya berkas yang BELUM ada yang dibuat. Dengan --perbarui, CLAUDE.md & skill ditimpa
versi terbaru; pedoman.md dan isi catatan/ (ingatan & hasil kerja tim) TIDAK PERNAH ditimpa.
"""
from __future__ import annotations

import argparse
import re
import sys

import konfigurasi as konf

TEMPLAT = konf.KODE.parent / "templat" / "tim"
TEKS = {".md", ".txt", ".json", ".py", ".js", ".ts", ".yml", ".yaml", ".csv", ""}


def isi_templat(s: str) -> str:
    """Isi penanda & nama karyawan. Dipakai juga untuk persona chat (tidak berpengaruh pada teks tanpa penanda)."""
    for a, b in (("{{SAPAAN}}", konf.SAPAAN), ("{{PEMILIK}}", konf.PEMILIK), ("{{URL_PANEL}}", konf.URL_PANEL),
                 ("{{KANTOR_CLI}}", str(konf.KANTOR_CLI)), ("{{ZONA_LABEL}}", konf.ZONA_LABEL)):
        s = s.replace(a, b)
    for sid, bawaan in konf.NAMA_STAF_BAWAAN.items():
        baru = konf.nama_staf(sid)
        if baru != bawaan:  # hanya nama tampilan; id folder (../raka/catatan) tetap huruf kecil
            s = re.sub(rf"\b{bawaan}\b", baru, s)
    return s


def siapkan(perbarui: bool = False, coba: bool = False, log=print) -> int:
    if not TEMPLAT.is_dir():
        raise SystemExit(f"templat tidak ditemukan: {TEMPLAT} (siapkan_tim hanya untuk edisi kosong)")
    dibuat = 0
    for src in sorted(TEMPLAT.rglob("*")):
        if not src.is_file():
            continue
        rel = src.relative_to(TEMPLAT)
        dst = konf.TIM / rel
        milik_tim = rel.name == "pedoman.md" or "catatan" in rel.parts  # ingatan & hasil kerja: jangan ditimpa
        if dst.exists() and (milik_tim or not perbarui):
            continue
        log(f"{'[coba] ' if coba else ''}{'perbarui' if dst.exists() else 'buat'} {rel}")
        dibuat += 1
        if coba:
            continue
        dst.parent.mkdir(parents=True, exist_ok=True)
        if src.suffix in TEKS:
            dst.write_text(isi_templat(src.read_text(encoding="utf-8")), encoding="utf-8")
        else:
            dst.write_bytes(src.read_bytes())
    for d in ("docs/kanal", "raka/catatan/rencana"):
        (konf.TIM / d).mkdir(parents=True, exist_ok=True)
    konf.OUTPUT.mkdir(parents=True, exist_ok=True)
    log(f"{dibuat} berkas {'akan ' if coba else ''}dibuat/diperbarui di {konf.TIM}")
    return dibuat


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--perbarui", action="store_true", help="timpa CLAUDE.md & skill dengan versi templat terbaru")
    ap.add_argument("--coba", action="store_true", help="hanya tampilkan yang akan dibuat")
    x = ap.parse_args()
    siapkan(x.perbarui, x.coba)
    sys.exit(0)
