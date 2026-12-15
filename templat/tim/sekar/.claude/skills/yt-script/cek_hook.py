#!/usr/bin/env python3
"""cek_hook.py — memeriksa pembuka naskah (kalimat 1–4) dengan aturan yang TERUKUR di channel kita.

Diadaptasi dari hookscore.py (youtube-agent-skill, MIT). Skor bawaan repo (kekhususan, "kamu", taruhan,
rasa ingin tahu, panjang) TIDAK dipakai: diuji 2026-11-19 pada 137 video kita, skornya tidak membedakan
video laris dan sepi (AUC 0,50; di channel EN malah terbalik 0,42). Yang terukur hanya ini:

  * penonton paling banyak pergi di 10–30% video = kalimat 2–4;
  * kalimat 2–3 yang LANGSUNG MELANJUTKAN AKSI (Tapi/Lalu/Padahal/Sampai…) → 21/28 video di atas median
    channelnya; kalimat 2–3 berupa KETERANGAN (Ini X/Namanya/Tahun…) → 12/20 di bawah median.

Jadi alat ini tidak memberi "skor hook". Ia memberi VONIS per babak: LULUS / PERIKSA / PERBAIKI, dengan
alasan dan saran perbaikan. Kalimat 1 tidak dinilai dari kata-katanya (tidak terbukti), hanya dicek panjangnya.

    python3 cek_hook.py naskah.dialog.json          # format teater (per babak)
    python3 cek_hook.py naskah.storyboard.json      # format lama (kolom "naskah")
    python3 cek_hook.py naskah.txt --bahasa en      # satu kalimat per baris
    python3 cek_hook.py --kalibrasi data.json       # ulangi uji pada data channel (views + naskah)
    tambahkan --json untuk keluaran mesin.
"""
from __future__ import annotations

import json
import os
import re
import statistics as st
import sys

# Daftar kata sambung SAMA PERSIS dengan pipeline/kurva_mingguan.py (aturan yang diuji). Jangan diperluas
# tanpa uji ulang: versi yang lebih luas (masalahnya/ternyata/kok/menurut…) diuji 2026-11-19 dan sinyalnya
# melemah (56% vs 81% di atas median).
AKSI = {"id": r"^(tapi|lalu|sampai|padahal|namun|bukannya|anehnya)\b",
        "en": r"^(but|then|until|instead|so|yet)\b"}
KET = {"id": r"^(ini|namanya|tahun|pada tahun|letak|lokasi)\b",
       "en": r"^(this is|it's called|its name|in \d{4}|located)\b"}
KATA_PER_DTK = {"id": 2.2, "en": 2.8}   # laju suara produksi 2026-11-17/18 (words.json)
JEDA_BARIS = 0.9                        # jeda antar-baris/antar-pembicara di gaya teater (uji-teater)
SHORT = (30, 40)                        # durasi Short per babak (keputusan Bos 2026-11-19)
BARIS = (5, 7)


def bersih(t: str) -> str:
    return re.sub(r"^[\s\"'“”‘’(\[*-]+", "", (t or "")).lower()


def jenis(kal: str, b: str) -> str:
    k = bersih(kal)
    if re.search(AKSI[b], k):
        return "aksi"
    if re.search(KET[b], k):
        return "keterangan"
    return "netral"


def nilai_babak(baris: list[dict], b: str, judul: str = "") -> dict:
    """baris: [{"siapa": "narator", "teks": "…"}]"""
    teks = [x.get("teks", "") for x in baris]
    kata = sum(len(t.split()) for t in teks)
    durasi = kata / KATA_PER_DTK[b] + JEDA_BARIS * max(0, len(teks) - 1)
    temuan, saran = [], []
    j = [jenis(t, b) for t in teks[1:4]]
    k23, k4 = j[:2], j[2:3]
    if "keterangan" in k23:
        i = k23.index("keterangan") + 2
        temuan.append(f"kalimat {i} berupa KETERANGAN (\"{teks[i-1][:50]}\")")
        saran.append(f"pindahkan keterangan di kalimat {i} ke belakang (setelah kalimat 4); "
                     "kalimat 2–3 harus melanjutkan kejadian kalimat 1")
    if "aksi" not in k23:
        dialog = [x for x in baris[1:3] if x.get("siapa", "narator") != "narator"]
        if dialog and "keterangan" not in k23:
            temuan.append("kalimat 2–3 berupa dialog tokoh tanpa kata sambung aksi (belum ada data dialog)")
        elif "keterangan" not in k23:
            temuan.append("kalimat 2–3 tidak diawali kata sambung aksi")
        saran.append("buka kalimat 2 atau 3 dengan " + ("Tapi/Lalu/Padahal/Sampai/Anehnya…" if b == "id"
                     else "But/Then/Until/Instead/So/Yet…") + " yang melanjutkan kejadian kalimat 1")
    if k4 == ["keterangan"]:
        temuan.append(f"kalimat 4 berupa keterangan (USUL-005: kalimat 2–4 lanjut aksi)")
        saran.append("geser keterangan kalimat 4 ke paruh kedua babak")
    k1 = len(teks[0].split()) if teks else 0
    if k1 > 16:
        temuan.append(f"kalimat 1 panjang ({k1} kata ≈ {k1 / KATA_PER_DTK[b]:.1f} dtk)")
        saran.append("potong kalimat 1 jadi ≤ 16 kata; sisanya pindah ke kalimat 2 sebagai lanjutan aksi")
    if not (BARIS[0] <= len(teks) <= BARIS[1]):
        temuan.append(f"{len(teks)} baris (target {BARIS[0]}–{BARIS[1]})")
    if not (SHORT[0] - 3 <= durasi <= SHORT[1] + 3):
        temuan.append(f"perkiraan {durasi:.0f} dtk (target Short {SHORT[0]}–{SHORT[1]} dtk)")
    akhir = teks[-1].strip() if teks else ""
    if akhir and not (akhir.endswith("?") or akhir.endswith("…") or akhir.endswith("...")):
        temuan.append("baris terakhir belum terdengar menggantung (cek manual: ada pertanyaan terbuka?)")
    ada_dialog = any(x.get("siapa", "narator") != "narator" for x in baris[1:3])
    if "keterangan" in k23:
        vonis = "PERBAIKI"
    elif "aksi" in k23:
        vonis = "LULUS" if not temuan else "PERIKSA"
    else:
        vonis = "PERIKSA" if ada_dialog else "PERBAIKI"
    return {"judul": judul, "vonis": vonis, "kalimat_2_4": j, "baris": len(teks), "kata": kata,
            "perkiraan_dtk": round(durasi, 1), "temuan": temuan, "saran": saran}


def muat(path: str, b: str | None):
    j = None
    if path.endswith(".json"):
        j = json.load(open(path, encoding="utf-8"))
    if isinstance(j, dict) and "babak" in j:
        b = b or j.get("bahasa") or "id"
        return b, [(x.get("judul", f"babak {i+1}"), x.get("baris", [])) for i, x in enumerate(j["babak"])]
    if isinstance(j, dict) and "naskah" in j:
        b = b or j.get("bahasa") or "id"
        return b, [(j.get("judul", ""), [{"siapa": "narator", "teks": t} for t in j["naskah"]])]
    lines = [l.strip() for l in open(path, encoding="utf-8").read().splitlines() if l.strip()]
    return b or "id", [("", [{"siapa": "narator", "teks": t} for t in lines])]


def kalibrasi(path: str) -> dict:
    """Uji ulang pada data: [{"kanal","bahasa","views","naskah":[kalimat…]}]. Hasil per vonis."""
    d = [v for v in json.load(open(path, encoding="utf-8")) if v.get("naskah")]
    by: dict[str, list] = {}
    for v in d:
        by.setdefault(v["kanal"], []).append(v["views"])
    med = {k: st.median(x) for k, x in by.items()}
    hasil: dict = {}
    for v in d:
        b = v.get("bahasa") or "id"
        r = nilai_babak([{"siapa": "narator", "teks": t} for t in v["naskah"]], b)
        kunci = "aksi" if "aksi" in r["kalimat_2_4"][:2] else "keterangan" if "keterangan" in r["kalimat_2_4"][:2] else "netral"
        h = hasil.setdefault(b, {}).setdefault(kunci, {"n": 0, "di_atas_median": 0})
        h["n"] += 1
        h["di_atas_median"] += v["views"] > med[v["kanal"]]
    return hasil


def main() -> None:
    a = sys.argv[1:]
    as_json = "--json" in a
    a = [x for x in a if x != "--json"]
    b = a[a.index("--bahasa") + 1] if "--bahasa" in a else None
    if "--kalibrasi" in a:
        h = kalibrasi(a[a.index("--kalibrasi") + 1])
        if as_json:
            print(json.dumps(h, indent=1, ensure_ascii=False)); return
        for bhs, g in h.items():
            for k, x in g.items():
                print(f"  {bhs} {k:<11} {x['di_atas_median']:3d}/{x['n']:<3d} di atas median channel "
                      f"({100 * x['di_atas_median'] / x['n']:.0f}%)")
        return
    files = [x for x in a if not x.startswith("--") and x != b]
    if not files or not os.path.exists(files[0]):
        print(__doc__); sys.exit(1)
    b, babak = muat(files[0], b)
    out = [nilai_babak(baris, b, judul) for judul, baris in babak]
    if as_json:
        print(json.dumps(out, indent=1, ensure_ascii=False)); return
    for r in out:
        print(f"\n  {r['judul'] or files[0]}  →  {r['vonis']}")
        print(f"    kalimat 2–4: {', '.join(r['kalimat_2_4'])} · {r['baris']} baris · {r['kata']} kata · ± {r['perkiraan_dtk']} dtk")
        for t in r["temuan"]:
            print(f"    · {t}")
        for s in r["saran"]:
            print(f"    → {s}")
    print("\n  Vonis ini hanya aturan kalimat 2–4 yang terukur; kalimat 1 dan gantungan tetap dinilai manusia.\n")


if __name__ == "__main__":
    main()
