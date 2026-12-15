#!/usr/bin/env python3
"""kumpul_rss.py — kumpulkan judul + views video terbaru dari channel pembanding, TANPA kunci API.

Memakai RSS publik YouTube (https://www.youtube.com/feeds/videos.xml?channel_id=UC…): 15 video terbaru per
channel, lengkap dengan jumlah views. Tidak memakai token channel kita dan tidak memakan kuota YouTube Data
API (kuota itu dipakai untuk unggah: ± 6 unggahan/hari untuk semua channel).

    python3 kumpul_rss.py kanal-pembanding.md > kumpulan.json
    python3 kumpul_rss.py UCxxxx UCyyyy > kumpulan.json

Masukan .md/.txt: setiap baris yang memuat id channel (UC + 22 karakter) dibaca; teks lain diabaikan.
Kolom "niche" dan "bahasa" diambil dari baris yang sama bila ditulis dalam tabel `| id | nama | niche | bahasa |`.
Keluaran: [{"channel","channel_id","niche","bahasa","title","views","url","published"}] untuk swipe.py.
Catatan: RSS tidak memberi durasi; Short dan video panjang tercampur — swipe.py memisahkan lewat URL bila
YouTube memberi /shorts/, selain itu dianggap satu kelompok.
"""
import json
import re
import sys
import time
import urllib.request
import xml.etree.ElementTree as ET

NS = {"a": "http://www.w3.org/2005/Atom", "m": "http://search.yahoo.com/mrss/",
      "yt": "http://www.youtube.com/xml/schemas/2015"}
ID = re.compile(r"\bUC[\w-]{22}\b")


def daftar(args):
    out = []
    for a in args:
        if ID.fullmatch(a):
            out.append({"id": a, "niche": "", "bahasa": ""})
            continue
        for line in open(a, encoding="utf-8"):
            m = ID.search(line)
            if not m:
                continue
            kol = [c.strip() for c in line.strip().strip("|").split("|")]
            out.append({"id": m.group(0), "niche": kol[2] if len(kol) > 2 else "",
                        "bahasa": kol[3] if len(kol) > 3 else ""})
    return out


def ambil(cid):
    url = f"https://www.youtube.com/feeds/videos.xml?channel_id={cid}"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (riset-niche)"})
    with urllib.request.urlopen(req, timeout=20) as r:
        root = ET.fromstring(r.read())
    nama = root.findtext("a:title", default=cid, namespaces=NS)
    for e in root.findall("a:entry", NS):
        st = e.find("m:group/m:community/m:statistics", NS)
        link = e.find("a:link", NS)
        yield {"channel": nama, "channel_id": cid, "title": e.findtext("a:title", "", NS),
               "views": int(st.get("views", 0)) if st is not None else 0,
               "url": link.get("href") if link is not None else "",
               "published": e.findtext("a:published", "", NS)}


def main():
    if len(sys.argv) < 2:
        print(__doc__); sys.exit(1)
    rows = []
    for k in daftar(sys.argv[1:]):
        try:
            for v in ambil(k["id"]):
                v.update(niche=k["niche"], bahasa=k["bahasa"]); rows.append(v)
        except Exception as g:  # satu channel gagal tidak menghentikan
            print(f"gagal {k['id']}: {g}", file=sys.stderr)
        time.sleep(1)
    json.dump(rows, sys.stdout, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
