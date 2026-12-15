"""bersih.py — hemat disk VPS: video yang SUDAH TAYANG di YouTube lebih dari 7 hari dihapus dari server.

Yang dihapus: video.mp4, video-pratinjau.mp4, narasi.wav, public/ (salinan audio render), dan folder proyek film studio
(kecuali score.js/film.js/song.js). Yang disimpan: naskah, narasi.mp3, words.json, laporan, thumbnail — panel memutar
videonya langsung dari YouTube. Dijalankan otomatis di akhir sync_youtube.py (tiap 30 menit); aman dijalankan berulang.

  python bersih.py [--hari 7] [--coba]      --coba = hanya tampilkan yang akan dihapus
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import shutil
from pathlib import Path

import konfigurasi as konf  # noqa: E402

OUT = konf.OUTPUT
STUDIO = konf.TIM / "nadia/catatan/studio"
SIMPAN_STUDIO = {"score.js", "film.js", "song.js"}


def _waktu_tayang(y: dict, f: Path) -> dt.datetime:
    """Kapan video tayang: waktu terbit asli dari YouTube → jadwal tayang → tanggal produksi di nama folder.
    (Bukan waktu berkas diubah — youtube.json ditulis ulang tiap 30 menit oleh sinkron.)"""
    for k in ("published_at", "publish_at"):
        if y.get(k):
            try:
                return dt.datetime.fromisoformat(str(y[k]).replace("Z", "+00:00")).astimezone().replace(tzinfo=None)
            except ValueError:
                pass
    try:
        return dt.datetime.strptime(f.parent.name[:10], "%Y-%m-%d") + dt.timedelta(days=1)  # tayang paling lambat sehari setelah produksi
    except ValueError:
        return dt.datetime.now()  # tidak diketahui → jangan dihapus


def bersihkan(hari: int | None = None, coba: bool = False, log=print) -> int:
    if hari is None:  # pilihan Bos di panel (Pengaturan → hapus video lama); 0 = tidak pernah
        try:
            import pengaturan
            hari = int(pengaturan.baca()["umum"].get("hapus_hari", 7))
        except Exception:
            hari = 7
    if hari <= 0:
        return 0
    batas = dt.datetime.now() - dt.timedelta(days=hari)
    total = 0
    for yf in sorted(OUT.glob("*/youtube.json")):
        try:
            y = json.loads(yf.read_text(encoding="utf-8"))
        except Exception:
            continue
        d = yf.parent
        if y.get("status") != "public" or y.get("lokal_dihapus") or _waktu_tayang(y, yf) > batas:
            continue
        hapus = [d / n for n in ("video.mp4", "video-pratinjau.mp4", "narasi.wav") if (d / n).is_file()]
        hapus += [d / "public"] if (d / "public").is_dir() else []
        proj = STUDIO / d.name
        if proj.is_dir():
            hapus += [x for x in proj.iterdir() if x.name not in SIMPAN_STUDIO]
        ukuran = sum((x.stat().st_size if x.is_file() else sum(f.stat().st_size for f in x.rglob("*") if f.is_file())) for x in hapus)
        log(f"{'[coba] ' if coba else ''}{d.name}: hapus {len(hapus)} item ({ukuran / 1e6:.1f} MB) → tonton di {y.get('url')}")
        total += ukuran
        if coba:
            continue
        for x in hapus:
            shutil.rmtree(x) if x.is_dir() else x.unlink(missing_ok=True)
        y["lokal_dihapus"] = dt.date.today().isoformat()
        yf.write_text(json.dumps(y, ensure_ascii=False, indent=1), encoding="utf-8")
    if total:
        log(f"{'akan dibebaskan' if coba else 'dibebaskan'}: {total / 1e6:.1f} MB")
    return total


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--hari", type=int, default=None)
    ap.add_argument("--coba", action="store_true")
    x = ap.parse_args()
    bersihkan(x.hari, x.coba)
