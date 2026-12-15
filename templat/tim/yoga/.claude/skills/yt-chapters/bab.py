#!/usr/bin/env python3
"""bab.py — blok bab (chapters) untuk deskripsi video panjang teater, divalidasi dengan aturan YouTube.

Diadaptasi dari chapters.py (youtube-agent-skill, MIT). Repo asli MENEBAK batas bab dari jeda bicara di
transkrip. Kita tidak perlu menebak: video panjang dirakit dari bagian yang diketahui (pembuka, babak 1,
babak 2, penutup), jadi batasnya diambil dari durasi tiap bagian.

    python3 bab.py --bagian "Pembuka:15.2" "Di tengah sungai:38.4" "Sehari untuk sebuah istana:41" "Penutup:14"
    python3 bab.py <folder-keluaran>        # membaca babak-*/dialog.json ("durasi"), + pembuka/penutup bila ada
    tambahkan --json untuk keluaran mesin.

Aturan YouTube (dicek, bukan diasumsikan): bab pertama 00:00, minimal 3 bab, tiap bab ≥ 10 detik.
Bila durasi bagian berbeda dari video akhir (mis. ada transisi), beri --geser <detik> per transisi.
"""
import glob
import json
import os
import re
import sys

MIN = 10.0


def mmss(t):
    t = int(round(t)); h, m, s = t // 3600, (t % 3600) // 60, t % 60
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m:02d}:{s:02d}"


def dari_folder(d):
    bag = []
    for nama in ("pembuka",):
        f = os.path.join(d, nama, "dialog.json")
        if os.path.exists(f):
            bag.append(("Pembuka", json.load(open(f, encoding="utf-8"))["durasi"]))
    for f in sorted(glob.glob(os.path.join(d, "babak-*", "dialog.json")),
                    key=lambda p: int(re.search(r"babak-(\d+)", p).group(1))):
        j = json.load(open(f, encoding="utf-8"))
        n = re.search(r"babak-(\d+)", f).group(1)
        bag.append((j.get("judul") or f"Babak {n}", j["durasi"]))
    f = os.path.join(d, "penutup", "dialog.json")
    if os.path.exists(f):
        bag.append(("Penutup", json.load(open(f, encoding="utf-8"))["durasi"]))
    return bag


def main():
    a = sys.argv[1:]
    as_json = "--json" in a
    a = [x for x in a if x != "--json"]
    geser = float(a[a.index("--geser") + 1]) if "--geser" in a else 0.0
    if "--bagian" in a:
        bag = []
        for x in a[a.index("--bagian") + 1:]:
            if x.startswith("--"):
                break
            nama, _, dur = x.rpartition(":")
            bag.append((nama.strip(), float(dur)))
    elif a and os.path.isdir(a[0]):
        bag = dari_folder(a[0])
    else:
        print(__doc__); sys.exit(1)
    t, bab = 0.0, []
    for nama, dur in bag:
        bab.append({"mulai": round(t, 2), "label": mmss(t), "judul": nama, "detik": round(dur, 2)})
        t += dur + geser
    sah = len(bab) >= 3 and bab[0]["mulai"] == 0 and all(b["detik"] >= MIN for b in bab)
    alasan = []
    if len(bab) < 3:
        alasan.append(f"hanya {len(bab)} bab (minimal 3)")
    alasan += [f"\"{b['judul']}\" {b['detik']:.0f} dtk (< {MIN:.0f})" for b in bab if b["detik"] < MIN]
    if as_json:
        print(json.dumps({"sah": sah, "alasan": alasan, "bab": bab}, indent=1, ensure_ascii=False)); return
    print()
    for b in bab:
        print(f"{b['label']} {b['judul']}")
    print(f"\n  {len(bab)} bab · {'SAH' if sah else 'TIDAK SAH: ' + '; '.join(alasan)}")
    print("  Ganti judul babak menjadi janji bagian itu (3–5 kata) sebelum ditempel ke deskripsi.\n")


if __name__ == "__main__":
    main()
