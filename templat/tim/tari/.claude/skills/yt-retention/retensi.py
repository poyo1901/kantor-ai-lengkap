#!/usr/bin/env python3
"""retensi.py — membaca kurva penonton dari YouTube Analytics API dan menunjuk KALIMAT tempat penonton pergi.

Diadaptasi dari retention.py (youtube-agent-skill, MIT). Repo asli membaca CSV ekspor Studio dan mengukur
"hook leak" di 30 detik pertama (cocok untuk video 10 menit). Untuk Short 30–40 detik dan video panjang ± 2 menit
kita memakai zona relatif dari kalibrasi 2026-11-18: penonton paling banyak pergi di **10–30% video** (kalimat 2–4).

Masukan kurva = baris API `dimensions=elapsedVideoTimeRatio, metrics=audienceWatchRatio` ([[rasio, bertahan], …]),
bentuk yang sudah diambil pipeline/kurva_mingguan.py. CSV ekspor Studio (2 kolom) juga diterima.

    python3 retensi.py kurva.json --durasi 38 --kalimat babak-1/dialog.json
    python3 retensi.py kurva.csv --durasi 112 --kalimat words.json --json
    python3 retensi.py --semua data.json        # banyak video: [{"judul","durasi"?,"kurva":[…],"naskah":[…]?}]

Laporan:
  AWAL   0→10%  : yang hilang di kalimat 1 (hook)
  ZONA   10→30% : yang hilang di kalimat 2–4 (aturan lanjut-aksi)       ← sisa 10→30% = kurva(30%)/kurva(10%)
  TEBING        : 3 penurunan paling curam + kalimat yang sedang diucapkan (bila --kalimat & --durasi)
  LUNCUR 30→95% : laju turun rata-rata di sisa video (tempo/isi)
Video panjang: bandingkan bertahan di awal tiap bab (dari yt-chapters) secara manual sampai pipeline menyediakannya.
"""
import csv
import json
import os
import statistics as st
import sys


def muat_kurva(path):
    if path.endswith(".json"):
        j = json.load(open(path, encoding="utf-8"))
        rows = j.get("rows", j) if isinstance(j, dict) else j
        return [(float(a), float(b)) for a, b in rows]
    rows = []
    with open(path, newline="", encoding="utf-8-sig", errors="replace") as fh:
        for r in csv.reader(fh):
            v = []
            for c in r:
                try:
                    v.append(float(c.strip().replace("%", "").replace(",", ".")))
                except ValueError:
                    pass
            if len(v) >= 2:
                rows.append((v[0], v[1]))
    if rows and max(x for x, _ in rows) > 1.5:  # sumbu persen → rasio
        rows = [(x / 100, y / 100 if y > 3 else y) for x, y in rows]
    return rows


def muat_kalimat(path):
    """dialog.json / words.json (kolom sentences: start,end,teks/text) → [(mulai, akhir, teks, bagian)]."""
    j = json.load(open(path, encoding="utf-8"))
    sen = j.get("sentences") or []
    out = [(s["start"], s["end"], s.get("teks") or s.get("text") or "", s.get("babak", "")) for s in sen]
    if not out and j.get("words"):
        out = [(w["start"], w["end"], w.get("text", ""), "") for w in j["words"]]
    return out


def at(rows, t):
    return min(rows, key=lambda r: abs(r[0] - t))[1] if rows else 0.0


def analisis(rows, durasi=None, kalimat=None):
    rows = sorted(rows)
    a0, a10, a30, a95 = at(rows, 0.01), at(rows, 0.10), at(rows, 0.30), at(rows, 0.95)
    turun = []
    for i in range(1, len(rows)):
        (x0, y0), (x1, y1) = rows[i - 1], rows[i]
        if x0 >= 0.02 and x1 <= 0.97:  # abaikan ujung kurva yang berisik
            turun.append(((y0 - y1) / max(x1 - x0, 1e-6), x0, y0 - y1))
    turun.sort(reverse=True)
    tebing = []
    for laju, x, hilang in turun[:3]:
        if hilang <= 0:
            continue
        d = {"di_rasio": round(x, 2), "hilang": round(hilang, 3)}
        if durasi:
            d["detik"] = round(x * durasi, 1)
            if kalimat:
                t = x * durasi
                dekat = [k[2] for k in kalimat if k[0] - 0.5 <= t <= k[1] + 0.5]
                d["kalimat"] = " / ".join(dekat)[:160]
        tebing.append(d)
    luncur = (a30 - a95) / 0.65 if a30 else 0
    return {"awal_hilang": round(a0 - a10, 3), "sisa_10_30": round(a30 / a10, 3) if a10 else None,
            "luncur_per_10persen": round(luncur / 10, 3), "bertahan": {"10%": a10, "30%": a30, "95%": a95},
            "tebing": tebing}


def main():
    a = sys.argv[1:]
    as_json = "--json" in a
    a = [x for x in a if x != "--json"]
    opsi = lambda k: a[a.index(k) + 1] if k in a else None
    if "--semua" in a:
        d = json.load(open(opsi("--semua"), encoding="utf-8"))
        hasil = []
        for v in d:
            if len(v.get("kurva") or []) < 8:
                continue
            r = analisis([(float(x), float(y)) for x, y in v["kurva"]], v.get("durasi"))
            hasil.append({"judul": v.get("judul", ""), "views": v.get("views"), **r})
        hasil.sort(key=lambda r: r["sisa_10_30"] or 0)
        if as_json:
            print(json.dumps(hasil, indent=1, ensure_ascii=False)); return
        med = st.median(r["sisa_10_30"] for r in hasil if r["sisa_10_30"])
        print(f"\n  {len(hasil)} video · median sisa 10→30% = {med:.2f} (makin kecil = makin banyak pergi di kalimat 2–4)\n")
        for r in hasil[:8] + [None] + hasil[-5:]:
            if r is None:
                print("    …"); continue
            print(f"    sisa {r['sisa_10_30']:.2f}  awal −{r['awal_hilang']:.2f}  {str(r['views'] or ''):>7}  {r['judul'][:60]}")
        print()
        return
    files = [x for x in a if not x.startswith("--") and x not in (opsi("--durasi"), opsi("--kalimat"))]
    if not files or not os.path.exists(files[0]):
        print(__doc__); sys.exit(1)
    rows = muat_kurva(files[0])
    if len(rows) < 8:
        print("kurva kurang dari 8 titik — video terlalu sedikit ditonton (API memberi kurva mulai ± 100 views)"); sys.exit(1)
    dur = float(opsi("--durasi")) if opsi("--durasi") else None
    kal = muat_kalimat(opsi("--kalimat")) if opsi("--kalimat") else None
    r = analisis(rows, dur, kal)
    if as_json:
        print(json.dumps(r, indent=1, ensure_ascii=False)); return
    b = r["bertahan"]
    print(f"\n  {files[0]} · {len(rows)} titik · bertahan 10% {b['10%']:.2f} → 30% {b['30%']:.2f} → 95% {b['95%']:.2f}")
    print(f"  AWAL    −{r['awal_hilang']:.2f} di 0→10% (kalimat 1)")
    print(f"  ZONA    sisa 10→30% = {r['sisa_10_30']:.2f} (kalimat 2–4; median channel kita 2026-11: ± 0,65)")
    print("  TEBING")
    for t in r["tebing"]:
        w = f"{t['detik']:.0f} dtk" if "detik" in t else f"rasio {t['di_rasio']}"
        print(f"    −{t['hilang']:.2f} di {w}" + (f'  "{t["kalimat"]}"' if t.get("kalimat") else ""))
    print(f"  LUNCUR  −{r['luncur_per_10persen']:.3f} per 10% video di 30→95% (tempo/isi tengah)\n")


if __name__ == "__main__":
    main()
