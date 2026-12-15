#!/usr/bin/env python3
"""swipe.py — urutkan video berdasarkan kelipatan terhadap MEDIAN CHANNELNYA SENDIRI, lalu beri label pola judul.

Diadaptasi dari swipe.py (youtube-agent-skill, MIT). Perubahan: pola judul dikenali dalam bahasa Indonesia
& Inggris untuk niche dongeng/legenda dan kisah penemuan (pola asli repo hanya bahasa Inggris dan untuk video
kreator/tutorial), Short dipisah dari video panjang bila URL-nya /shorts/, dan keluaran berbahasa Indonesia.

    python3 swipe.py kumpulan.json                 # kelipatan ≥ 1,5x
    python3 swipe.py kumpulan.json --min 2 --json

Masukan: keluaran kumpul_rss.py, atau daftar manual [{"channel","title","views","url"}].
Views mentah mengukur besar channel, bukan ide. 400 ribu di channel bermedian 2 juta itu biasa; 40 ribu di
channel bermedian 3 ribu itu yang perlu dipelajari. Minimal 4 video per channel, kalau tidak median tidak berarti.
Label pola adalah penilaian atas KATA JUDUL, bukan klaim kenapa videonya berhasil.
Catatan: video yang baru tayang (< 3 hari) belum selesai mengumpulkan views — kelipatannya masih rendah.
"""
import json
import os
import re
import statistics
import sys

POLA = [  # (nama, [regex]) — urutan = prioritas bila skor sama
    ("Asal-usul / origin", [r"\basal[- ]?(usul|mula)\b", r"\bawalnya\b", r"\b(origin|how .* (began|started|was born))\b", r"\bberawal\b"]),  # izin-edisi: pola kata umum
    ("Kejadian mustahil", [r"\b(berubah (jadi|menjadi)|menjadi seorang|lahir dari|hidup lagi|tenggelam sendiri)\b",
                           r"\b(turned into|became a|born from|came back)\b"]),
    ("Kesalahan/kebetulan", [r"\b(tak sengaja|tidak sengaja|gara-gara|salah|lupa|gagal)\b",
                             r"\b(accident(al(ly)?)?|mistake|by chance|forgot|failed|happy accident)\b"]),
    ("Tokoh bernama + nasib", [r"\b(raja|ratu|putri|pangeran|kakek|nenek|dewi|dewa|si)\s+[A-Z]\w+",
                               r"\b(king|queen|princess|prince|old man|old woman)\b"]),
    ("Pertanyaan", [r"\?\s*\S*$", r"^(kenapa|mengapa|bagaimana|apa|siapa)\b", r"^(why|how|what|who)\b"]),
    ("Larangan/kutukan", [r"\b(kutuk|kutukan|larangan|jangan|pantang|terlarang)\b", r"\b(curse[d]?|forbidden|never|don't)\b"]),
    ("Angka/tanggal", [r"\b\d{2,4}\b", r"\b(seribu|sejuta|satu malam|sehari|semalam)\b", r"\b(one night|a thousand|\d+ years)\b"]),
    ("Sosok/benda + keanehan ('… yang …')", [r"\S+ yang \S+", r"\b\w+ (who|that) \w+"]),
    ("Hantu/makhluk", [r"\b(hantu|siluman|naga|raksasa|jin|genderuwo|buaya|harimau)\b", r"\b(ghost|dragon|giant|demon|spirit|witch)\b"]),
]


def pola(title):
    best, n = "Tak berlabel", 0
    for nama, ps in POLA:
        # pola yang mencari huruf kapital (nama tokoh) dicocokkan peka huruf besar; sisanya tidak
        k = sum(1 for p in ps if re.search(p, title, 0 if "[A-Z]" in p else re.I))
        if k > n:
            best, n = nama, k
    return best


def bentuk(url):
    return "short" if "/shorts/" in (url or "") else "video"


def main():
    a = sys.argv[1:]
    as_json = "--json" in a
    a = [x for x in a if x != "--json"]
    lo = float(a[a.index("--min") + 1]) if "--min" in a else 1.5
    files = [x for x in a if not x.startswith("--") and not re.match(r"^[\d.]+$", x)]
    if not files or not os.path.exists(files[0]):
        print(__doc__); sys.exit(1)
    rows = json.load(open(files[0], encoding="utf-8"))
    if isinstance(rows, dict):
        rows = rows.get("videos", [])
    by = {}
    for r in rows:
        by.setdefault((r.get("channel", "?"), bentuk(r.get("url"))), []).append(r)
    out, tipis = [], []
    for (ch, bt), vids in by.items():
        views = [float(v.get("views", 0) or 0) for v in vids]
        med = statistics.median(views) if views else 0
        if len(vids) < 4:
            tipis.append((ch, bt, len(vids))); continue
        for v in vids:
            m = (float(v.get("views", 0) or 0) / med) if med else 0
            out.append({"channel": ch, "bentuk": bt, "niche": v.get("niche", ""), "bahasa": v.get("bahasa", ""),
                        "title": v.get("title", ""), "views": int(v.get("views", 0) or 0), "median": int(med),
                        "kelipatan": round(m, 2), "pola": pola(v.get("title", "")), "url": v.get("url", "")})
    out = sorted([r for r in out if r["kelipatan"] >= lo], key=lambda r: -r["kelipatan"])
    if as_json:
        print(json.dumps({"outlier": out, "channel_tipis": tipis}, indent=1, ensure_ascii=False)); return
    print(f"\n  {len(rows)} video dari {len(by)} kelompok channel, outlier ≥ {lo}x median channelnya\n")
    for r in out[:25]:
        print(f"    {r['kelipatan']:5.2f}x {r['views']:>9,} vs median {r['median']:>8,}  {r['channel'][:20]:<20} {r['title'][:55]}")
        print(f"           pola: {r['pola']}{'  [' + r['niche'] + ']' if r['niche'] else ''}")
    if not out:
        print("    tidak ada yang lolos — tambah channel pembanding atau turunkan --min")
    if tipis:
        print("\n  dilewati (< 4 video, median tidak berarti): " + ", ".join(f"{c} {b} ({n})" for c, b, n in tipis[:8]))
    hit = {}
    for r in out:
        hit[r["pola"]] = hit.get(r["pola"], 0) + 1
    if hit:
        print("\n  pola judul di antara outlier")
        for f, n in sorted(hit.items(), key=lambda x: -x[1]):
            print(f"    {n:2d}x  {f}")
    print()


if __name__ == "__main__":
    main()
