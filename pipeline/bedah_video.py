"""bedah_video.py — "sidik jari" tempo sebuah video untuk membandingkan video kita dengan channel acuan (ide dari HyperFrames
style-sampling / reverse-any-video bagian gratisnya, Apache-2.0; ditulis ulang dengan ffmpeg).

Mengukur: durasi, jumlah potongan & potongan per menit, tahan terlama, rata-rata panjang adegan, kekerasan suara (LUFS),
kepadatan jeda (hening ≥ 0.3 dtk per menit), kecerahan rata-rata. Dipakai Tari di analisis mingguan.

  python bedah_video.py video_kita.mp4 [video_acuan.mp4 ...]      → tabel perbandingan + JSON
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path


def _ff(args: list[str], timeout: int = 1800) -> str:
    return subprocess.run(["ffmpeg", "-hide_banner", "-nostats", *args], capture_output=True, text=True, timeout=timeout).stderr


def durasi(f: Path) -> float:
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(f)], capture_output=True, text=True)
    return float(r.stdout.strip() or 0)


def bedah(f: Path) -> dict:
    d = durasi(f)
    # potongan: perubahan adegan > 0.3 (cukup tegas untuk potong/whip, tidak tertipu gerak kamera biasa)
    out = _ff(["-i", str(f), "-vf", "select='gt(scene,0.3)',showinfo", "-an", "-f", "null", "-"])
    potong = [float(m) for m in re.findall(r"pts_time:([\d.]+)", out)]
    batas = [0.0, *potong, d]
    adegan = [b - a for a, b in zip(batas, batas[1:]) if b - a > 0.05]
    lufs = re.findall(r"I:\s+(-?[\d.]+) LUFS", _ff(["-i", str(f), "-af", "ebur128", "-vn", "-f", "null", "-"]))
    hening = re.findall(r"silence_start", _ff(["-i", str(f), "-af", "silencedetect=noise=-35dB:d=0.3", "-vn", "-f", "null", "-"]))
    terang = re.findall(r"YAVG=([\d.]+)", _ff(["-i", str(f), "-vf", "fps=1,signalstats,metadata=print", "-an", "-f", "null", "-"]))
    menit = max(d / 60, 1e-6)
    return {
        "file": f.name, "durasi_dtk": round(d, 1), "potongan": len(potong), "potongan_per_menit": round(len(potong) / menit, 1),
        "adegan_rata_dtk": round(sum(adegan) / len(adegan), 2) if adegan else None, "tahan_terlama_dtk": round(max(adegan), 2) if adegan else None,
        "lufs": float(lufs[-1]) if lufs else None, "jeda_per_menit": round(len(hening) / menit, 1),
        "kecerahan_rata": round(sum(map(float, terang)) / len(terang), 1) if terang else None,
    }


def main() -> None:
    files = [Path(a) for a in sys.argv[1:] if Path(a).is_file()]
    if not files:
        print(__doc__)
        sys.exit(1)
    hasil = [bedah(f) for f in files]
    kol = ["durasi_dtk", "potongan_per_menit", "adegan_rata_dtk", "tahan_terlama_dtk", "lufs", "jeda_per_menit", "kecerahan_rata"]
    print("video".ljust(34) + "".join(k[:14].rjust(16) for k in kol))
    for h in hasil:
        print(h["file"][:33].ljust(34) + "".join(str(h[k]).rjust(16) for k in kol))
    print(json.dumps(hasil, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
