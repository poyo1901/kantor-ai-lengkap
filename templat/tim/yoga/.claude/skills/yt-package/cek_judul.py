#!/usr/bin/env python3
"""cek_judul.py — memeriksa pasangan judul + teks thumbnail sebelum tayang (ID & EN).

Diadaptasi dari title.py (youtube-agent-skill, MIT). Yang dipertahankan: batas potong 60 karakter (pencarian
desktop) dan 40 (beranda ponsel), thumbnail tidak boleh mengulang kata judul, ≤ 3 kata di thumbnail,
≤ 2 kata HURUF BESAR. Yang diubah: kata kosong & kata hampa dalam bahasa Indonesia, emoji tidak dihitung
sebagai kata, wajib memuat nama legenda/tokoh bila diberikan (--nama, untuk pencarian), dan aturan "harus ada
angka" dari repo DITURUNKAN jadi catatan — di 138 judul kita hanya 12 yang berangka, terlalu sedikit untuk
dijadikan aturan. Skor repo asli & skor alat ini sama-sama TIDAK membedakan judul laris/sepi (AUC 0,45–0,55):
alat ini menjaga aturan teknis (terpotong, mengulang, nama untuk pencarian), bukan meramal klik.

    python3 cek_judul.py --judul "…" --thumb "TUJUH BULAN" --nama "Tujuh Bulan"
    python3 cek_judul.py judul.txt --nama "Putri Junjung Buih"       # satu judul per baris, diurutkan
    tambahkan --json untuk keluaran mesin.

Skor 0–100 hanya merangkum jumlah masalah; ia BUKAN ramalan CTR.
"""
import json
import os
import re
import sys

DESKTOP, PONSEL, KERAS = 60, 40, 100
HAMPA = {"amazing", "incredible", "insane", "crazy", "huge", "massive", "ultimate", "best", "powerful", "secret",
         "epic", "perfect", "shocking", "unbelievable", "luar biasa", "menakjubkan", "gila", "heboh", "viral",
         "rahasia", "terbaik", "dahsyat", "mengejutkan", "fantastis", "wajib", "terbongkar"}
KOSONG = {"the", "a", "an", "of", "for", "to", "in", "on", "and", "or", "is", "are", "with", "your", "you", "my",
          "this", "that", "it", "how", "what", "why", "who", "yang", "di", "ke", "dari", "dan", "ini", "itu", "dengan",
          "untuk", "pada", "jadi", "ada", "seorang", "sebuah", "para", "si", "kenapa", "apa", "bagaimana", "siapa"}


def kata(t):
    return re.findall(r"[a-zà-ÿ0-9']+", t.lower())


def cek(judul, thumb=None, nama=None):
    t = judul.strip()
    n = len(t)
    masalah, baik = [], []
    if n > KERAS:
        masalah.append(("panjang", f"{n} karakter — batas keras YouTube {KERAS}"))
    elif n > DESKTOP:
        masalah.append(("panjang", f"{n} karakter — pencarian desktop memotong sekitar {DESKTOP}"))
    else:
        baik.append(f"{n} karakter, muat di potongan desktop {DESKTOP}")
    if n > PONSEL:
        kepala = t[:PONSEL].rsplit(" ", 1)[0]
        masalah.append(("ponsel", f'beranda ponsel menampilkan ± "{kepala}…" — pastikan tokoh/kejadian masih terbaca'))
    besar = [w for w in t.split() if len(w) > 2 and w.isupper() and w.isalpha()]
    if len(besar) > 2:
        masalah.append(("teriak", f"{len(besar)} kata huruf besar — maksimal 2 sebelum terasa spam"))
    lo = t.lower()
    h = sorted({w for w in HAMPA if re.search(rf"\b{re.escape(w)}\b", lo)})
    if h:
        masalah.append(("hampa", f"{', '.join(h)} — ganti dengan nama tokoh, benda, atau kejadian"))
    if nama:
        if all(w in kata(t) for w in kata(nama)):
            baik.append(f'memuat nama "{nama}" (bisa ditemukan lewat pencarian)')
        else:
            masalah.append(("nama", f'tidak memuat "{nama}" — orang mencari nama legenda/tokoh'))
    if t.rstrip(" " + "".join(ch for ch in t if ord(ch) > 0x2000)).endswith("?"):
        baik.append("pertanyaan terbuka")
    depan = [w for w in kata(t)[:3] if w not in KOSONG]
    if not depan:
        masalah.append(("depan", "tiga kata pertama kosong makna — majukan tokoh/kejadian"))
    catatan = []
    if not re.search(r"\d", t):
        catatan.append("tanpa angka (repo asli menyarankan angka; di data kita belum terbukti)")
    if thumb:
        tw, jw = set(kata(thumb)) - KOSONG, set(kata(t)) - KOSONG
        sama = tw & jw
        if sama:
            masalah.append(("ulang", f"thumbnail mengulang judul pada: {', '.join(sorted(sama))} — thumbnail harus "
                                     "mengatakan yang tidak dikatakan judul"))
        else:
            baik.append("thumbnail & judul memakai kata berbeda")
        if len(kata(thumb)) > 3:
            masalah.append(("thumb", f"{len(kata(thumb))} kata di thumbnail — maksimal 3 agar terbaca di ukuran beranda"))
    skor = max(0, min(100, 100 - 14 * len(masalah) + 4 * len(baik)))
    return {"judul": t, "karakter": n, "skor": skor, "masalah": masalah, "baik": baik, "catatan": catatan}


def tampil(r):
    print(f'\n  "{r["judul"]}"')
    print(f"  {r['karakter']} karakter   skor {r['skor']}/100")
    for k, m in r["masalah"]:
        print(f"    ✗  {k:<8} {m}")
    for m in r["baik"]:
        print(f"    ✓           {m}")
    for m in r["catatan"]:
        print(f"    ·           {m}")


def main():
    a = sys.argv[1:]
    as_json = "--json" in a
    a = [x for x in a if x != "--json"]
    opsi = lambda k: a[a.index(k) + 1] if k in a else None
    thumb, nama = opsi("--thumb"), opsi("--nama")
    if "--judul" in a:
        rows = [cek(opsi("--judul"), thumb, nama)]
    elif a and os.path.exists(a[0]):
        rows = [cek(l, thumb, nama) for l in open(a[0], encoding="utf-8").read().splitlines() if l.strip()]
    else:
        print(__doc__); sys.exit(1)
    rows.sort(key=lambda r: -r["skor"])
    if as_json:
        print(json.dumps(rows, indent=1, ensure_ascii=False)); return
    for r in rows:
        tampil(r)
    print("\n  Skor = jumlah masalah, bukan ramalan klik. Pemenang dipilih manusia.\n")


if __name__ == "__main__":
    main()
