"""teater.py — alur TEATER SERIAL (Fase 3, docs/rencana-teater-serial.md). Satu cerita tiap 2 hari per channel:
  Sekar naskah berpembicara (pembuka + 2 babak + penutup) → Laras uji baca (nyambung, mudah, kata umum) → Bayu suara per
  tokoh (dialog.py) → Nadia skenario panggung (skill `skenario-panggung`) → render (panggung.py): 2 Short 9:16 + 1 video
  panjang 16:9 → Laras QC → Yoga paket: video panjang + Short babak 1 tayang hari A, Short babak 2 tayang hari B.
Unggah berantai (publish.py `lanjutan`): ✅ Bos pada video panjang → panjang + babak 1 diunggah, babak 2 diunggah hari B
(hemat kuota unggah ± 6/hari untuk semua channel). Tiap langkah bisa dilanjutkan (hasil yang masih berlaku dipakai).

Aktif per channel lewat profil: "teater": {"aktif": true, "gaya": "konon"|"bulat", "siklus_mulai": "2026-11-20",
"siklus_hari": 2, "jam_uji": ["17:00", "19:00", "21:00"]}.

  python teater.py --kanal konon [--tanggal 2026-11-20] [--kering]   (--kering: sampai render + QC, tanpa paket/Discord)
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import shutil
import subprocess
import time
from pathlib import Path

import konfigurasi as konf
import produksi as p
import kanal
import dialog
import panggung

dc, log, say, working, done, ask, field, pesan = p.dc, p.log, p.say, p.working, p.done, p.ask, p.field, p.pesan
TEAM, OUT, WIB = p.TEAM, p.OUTPUT, konf.ZONA
NASKAH_DIR = TEAM / "sekar/catatan/naskah"
SKEN_DIR = TEAM / "nadia/catatan/panggung"
BAGIAN = ["pembuka", "babak-1", "babak-2", "penutup"]
STOK = {
    "konon": "pemeran stok (aset): kakek-bijak, bangsawan, raja, putri, pemuda, ibu, anak, nenek, warga-1, warga-2, warga-3, "
             "makhluk-ajaib, bayi",
    "bulat": "pemeran stok (aset): penemu, asisten, pedagang, anak, bos-pabrik, polisi",
}


# ───────────────────────── siklus & jam tayang ─────────────────────────
def atur(prof: dict) -> dict:
    t = dict(prof.get("teater") or {})
    t.setdefault("siklus_hari", 2)
    t.setdefault("gaya", "konon")
    return t


def hari_cerita(prof: dict, tgl: dt.date) -> bool:
    """Produksi cerita hanya pada hari pertama tiap siklus (mis. tiap 2 hari sejak siklus_mulai)."""
    t = atur(prof)
    if not t.get("aktif") or not t.get("siklus_mulai"):
        return False
    d = (tgl - dt.date.fromisoformat(t["siklus_mulai"])).days
    return d >= 0 and d % int(t["siklus_hari"]) == 0


def jam_tayang(prof: dict, tgl: dt.date, tambah_hari: int = 0) -> tuple[str, str]:
    """(ISO, jam) tayang. USUL-006: jam bergilir per siklus dari `jam_uji` (bila ada), selain itu jadwal.jam_tayang."""
    t = atur(prof)
    jam = prof["jadwal"]["jam_tayang"]
    if t.get("jam_uji") and t.get("siklus_mulai"):
        ke = (tgl - dt.date.fromisoformat(t["siklus_mulai"])).days // int(t["siklus_hari"])
        jam = t["jam_uji"][ke % len(t["jam_uji"])]
    h, m = map(int, jam.split(":"))
    # hari A = hari produksi (keputusan Bos 2026-11-19: tayang hari itu juga); produksi molor → geser ke hari berikutnya
    t = dt.datetime(tgl.year, tgl.month, tgl.day, h, m, tzinfo=WIB)
    paling_cepat = dt.datetime.now(WIB) + dt.timedelta(minutes=90)
    if t < paling_cepat:  # produksi molor → jam cadangan hari itu juga (tidak menumpuk dengan video esok hari)
        c = (paling_cepat + dt.timedelta(minutes=59)).replace(minute=0, second=0, microsecond=0)
        t = c if c.date() == tgl and c.hour <= 21 else t + dt.timedelta(days=1)
        while t < paling_cepat:
            t += dt.timedelta(days=1)
    return (t + dt.timedelta(days=tambah_hari)).isoformat(), t.strftime("%H:%M")


# ───────────────────────── 1. naskah (Sekar) + uji baca (Laras) ─────────────────────────
ATURAN_BAHASA = """BAHASA (wajib, keputusan Bos): pakai kata sehari-hari yang PALING UMUM dipahami penonton awam — hindari kata baku/kuno,
istilah ilmiah, dan kata daerah tanpa penjelasan. Kalimat pendek (≤ 12 kata). Nama tokoh/tempat asing langsung dijelaskan
perannya ("Lambung, sang patih"). Dialog terdengar seperti orang bicara, bukan membaca buku."""
ATURAN_ALUR = """ALUR (wajib): satu garis cerita yang jelas sebab-akibatnya — setiap baris menyambung atau menjawab baris sebelumnya,
tanpa lompatan. Kalimat 2–4 tiap babak LANGSUNG melanjutkan kejadian (Tapi/Lalu/Padahal…), keterangan (asal cerita, tahun,
nama tempat lengkap) baru di penutup (USUL-005). Babak 1 berdiri sendiri: hook kejadian aneh di kalimat pertama, satu konflik,
ditutup gantungan. Babak 2 juga berdiri sendiri untuk penonton baru: kalimat pertama narator = hook baru yang sekaligus
merangkum konteks dalam satu kalimat, lalu konflik selesai. Cerita rakyat disampaikan sebagai legenda ("konon")."""


def tulis_naskah(prof: dict, slug: str, rencana: dict, temuan: str = "") -> dict:
    path = NASKAH_DIR / f"{slug}.dialog.json"
    if path.is_file() and not temuan:
        log("   naskah teater sudah ada — dipakai")
        return p.load_json(path)
    k, gaya = prof["konten"], atur(prof)["gaya"]
    topik = (f"Topik dari rencana: **{rencana.get('Topik')}** (asal: {rencana.get('Asal', '-')}); judul kerja: {rencana.get('Judul kerja', '-')}; "
             f"hook usulan: {rencana.get('Hook', '-')}; catatan risiko: {rencana.get('Risiko', '-')}."
             if rencana and rencana.get("Topik") else "Belum ada rencana — pilih sendiri satu topik niche yang belum pernah dibuat.")
    if rencana.get("riset"):
        topik += (f"\nPAKET RISET DIMAS (WAJIB jadi dasar fakta, jangan klaim di luar isinya): `../dimas/catatan/riset/{rencana['riset']}`"
                  f" — topik: {rencana.get('Topik')}.")
    working("sekar", f"Menulis naskah teater {prof['nama']}")
    reply = ask("sekar", f"""TUGAS PRODUKSI — NASKAH TEATER SERIAL ({'REVISI' if temuan else 'baru'}) — channel {prof['nama']} ({p.TODAY})
Niche: {k['niche']}. Penonton: {prof['target']['penonton']} (dewasa muda 25–44 th). Hindari: {k['hindari']}. {topik}
Pakai skill `teknik-cerita` + `gaya-bahasa-lisan` (dan yt-script/yt-shorts bila ada). Bentuk: teater — NARATOR membuka babak,
TOKOH memainkan adegan lewat dialog. Satu cerita = PEMBUKA + 2 BABAK + PENUTUP:
- pembuka: 1–2 baris narator (± 15 dtk, 25–40 kata) — hanya untuk video panjang; memperkenalkan keanehan cerita.
- babak-1 & babak-2: masing-masing jadi satu Short **30–40 detik = 5–7 baris, total 60–90 kata**; narator ± 30%, dialog ± 70%.
- penutup: 2 baris narator (± 15 dtk): asal cerita ("salah satu versi" bila ada banyak versi) + satu pertanyaan ke penonton.
{ATURAN_ALUR}
{ATURAN_BAHASA}
Pemeran: 2–4 tokoh + narator; id huruf kecil tanpa spasi; `aset` dipilih dari {STOK[gaya]}; `jenis` = narator|pria|wanita|anak;
`gaya` = cara bicara singkat (mis. "lelaki tua yang sabar"). Tokoh ajaib boleh `efek` "aecho=0.8:0.7:60:0.25".
{('TEMUAN UJI BACA YANG WAJIB DIPERBAIKI:' + chr(10) + temuan) if temuan else ''}
Tulis `catatan/naskah/{slug}.dialog.json`:
{{"judul_panjang" (≤ 70 karakter, gambaran aneh/misteri + nama legenda bila dikenal), "judul_babak": [judul Short 1, judul Short 2]
(≤ 60 karakter, boleh 1 emoji, masing-masing bisa dimengerti tanpa yang lain), "teks_thumbnail" (2–4 kata besar), "bahasa": "{prof['bahasa']}",
"pemeran": {{"narator": {{"jenis": "narator", "gaya": "..."}}, "<id>": {{"jenis": "...", "gaya": "...", "aset": "..."}}}},
"pembuka": [{{"siapa": "narator", "teks": "..."}}], "babak": [{{"judul": "...", "baris": [{{"siapa": "...", "teks": "..."}}]}}, {{...}}],
"penutup": [{{"siapa": "narator", "teks": "..."}}], "musik": "misterius|tenang|ceria|sedih|tegang|heroik",
"deskripsi" (2–3 kalimat + asal cerita), "tags": [...]}}
{p.PESAN_RULE} Pesan untuk Laras (uji baca).
Baris terakhir persis:
NASKAH: catatan/naskah/{slug}.dialog.json""", [TEAM / "dimas/catatan"])
    n = p.load_json(path)
    say("sekar", pesan(reply, f"Laras, naskah teater \"{n.get('judul_panjang')}\" siap diuji baca."))
    done("sekar", "Naskah teater")
    return n


def kalimat(teks: str) -> list[str]:
    return [k for k in re.split(r"(?<=[.!?…])\s+", teks.strip()) if k.strip()]


def cek_ringan(n: dict) -> list[str]:
    """Catatan gaya yang tidak menghentikan produksi: kalimat > 15 kata (dihitung per kalimat, bukan per baris)."""
    catatan = []
    for i, b in enumerate(n.get("babak") or [], 1):
        for x in b.get("baris") or []:
            for k in kalimat(x["teks"]):
                if len(k.split()) > 15:
                    catatan.append(f"babak {i}: kalimat {len(k.split())} kata: \"{k[:60]}…\"")
    return catatan


def cek_otomatis(n: dict) -> list[str]:
    """Pemeriksaan BENTUK yang wajib benar (menghentikan produksi bila salah): kelengkapan, jumlah baris, jumlah kata."""
    err = []
    for kunci in ("judul_panjang", "judul_babak", "pemeran", "pembuka", "babak", "penutup"):
        if not n.get(kunci):
            err.append(f"`{kunci}` kosong/tidak ada")
    if err:
        return err
    if len(n["babak"]) != 2:
        err.append(f"harus tepat 2 babak (ada {len(n['babak'])})")
    for i, b in enumerate(n["babak"], 1):
        baris = b.get("baris") or []
        kata = sum(len(x["teks"].split()) for x in baris)
        if not 5 <= len(baris) <= 7:
            err.append(f"babak {i}: {len(baris)} baris (harus 5–7)")
        if not 45 <= kata <= 110:
            err.append(f"babak {i}: {kata} kata (harus ± 60–90 agar 30–40 detik)")
        for x in baris:
            if x["siapa"] not in n["pemeran"]:
                err.append(f"babak {i}: pembicara '{x['siapa']}' tidak ada di pemeran")
    return err


def uji_baca(prof: dict, slug: str, n: dict, terakhir: bool = False) -> tuple[bool, str]:
    working("laras", "Uji baca naskah teater")
    reply = ask("laras", f"""TUGAS PRODUKSI — UJI BACA NASKAH TEATER — {prof['nama']} ({p.TODAY})
Baca `../sekar/catatan/naskah/{slug}.dialog.json` seperti PENONTON AWAM yang baru pertama melihat. Nilai dengan jujur:
1. NYAMBUNG: tiap baris menyambung/menjawab baris sebelumnya, sebab-akibat jelas, tidak ada lompatan atau tokoh yang tiba-tiba.
2. MUDAH DIPAHAMI: kata sehari-hari yang paling umum (tandai SETIAP kata baku/kuno/istilah/daerah yang kurang umum + usulan
   gantinya), kalimat pendek, nama asing dijelaskan perannya.
3. MENARIK: kalimat pertama tiap babak = kejadian aneh yang langsung terbayang; kalimat 2–4 langsung lanjut aksi (bukan
   keterangan); babak 1 ditutup gantungan; babak 2 bisa dipahami penonton baru.
4. AMAN: cerita rakyat sebagai legenda, tidak menyinggung budaya/agama, tidak melebihi fakta riset.
REVISI hanya untuk masalah BERAT yang membuat penonton bingung/pergi atau salah fakta (sesuai USUL-003: maks. hal yang
benar-benar perlu). Usulan kecil (pilihan kata, gaya) tulis sebagai "saran" di laporan tapi tetap LOLOS. Ciri channel BUKAN
masalah: nama tokoh/legenda yang sudah dijelaskan.
{('Ini uji baca terakhir: putuskan LOLOS kecuali masih ada masalah berat.' + chr(10)) if terakhir else ''}Simpan laporan ke `catatan/qa/{slug}-naskah.md`.
{p.PESAN_RULE}
Baris terakhir persis:
UJI: <LOLOS/REVISI> | TEMUAN: <daftar singkat yang harus diubah, atau ->""", [TEAM / "sekar/catatan"])
    ok = "LOLOS" in (field(reply, "UJI") or "").upper()
    temuan = field(reply, "TEMUAN") or ""
    lap = TEAM / "laras/catatan/qa" / f"{slug}-naskah.md"
    if not ok and lap.is_file():
        temuan = lap.read_text(encoding="utf-8")[-3000:]
    say("laras", pesan(reply, f"Uji baca naskah: {'LOLOS' if ok else 'REVISI'}."))
    done("laras", f"Uji baca: {'LOLOS' if ok else 'REVISI'}")
    return ok, temuan


def naskah_lolos(prof: dict, slug: str, rencana: dict) -> dict:
    tanda = OUT / slug / "naskah-lolos.json"
    path = NASKAH_DIR / f"{slug}.dialog.json"
    if tanda.is_file() and path.is_file() and path.stat().st_mtime <= tanda.stat().st_mtime:
        log("   naskah sudah lolos uji baca — dipakai")  # produksi dilanjutkan → Laras tidak menguji ulang
        return p.load_json(path)
    n = tulis_naskah(prof, slug, rencana)
    uji = 0
    for putaran in range(5):
        err = cek_otomatis(n)
        if err:  # bentuk rusak → kembali ke Sekar tanpa memakai jatah uji baca Laras
            if putaran == 4:
                raise p.StageError("bentuk naskah teater masih salah: " + "; ".join(err)[:300])
            log(f"   naskah: perbaiki bentuk — {'; '.join(err)[:200]}")
            n = tulis_naskah(prof, slug, rencana, "Pemeriksaan otomatis (bentuk): " + "; ".join(err))
            continue
        uji += 1
        ok, temuan = uji_baca(prof, slug, n, terakhir=uji >= 3)
        if ok or uji >= 3:
            if not ok:
                log(f"   naskah dipakai setelah 3 uji baca; temuan terakhir dicatat: {temuan[:200]}")
                say("raka", f"Catatan: naskah {prof['nama']} lanjut setelah 3 putaran uji baca (temuan kecil dicatat untuk evaluasi).")
            ringan = cek_ringan(n)
            if ringan:
                log("   catatan gaya (tidak menghentikan): " + "; ".join(ringan)[:300])
            tanda.write_text(json.dumps({"lolos": dt.datetime.now().isoformat(timespec="seconds"), "uji": uji,
                                         "catatan": ringan[:10]}, ensure_ascii=False))
            return n
        log(f"   naskah revisi {uji}: {temuan[:200]}")
        n = tulis_naskah(prof, slug, rencana, temuan + ("\nCatatan gaya: " + "; ".join(cek_ringan(n)) if cek_ringan(n) else ""))
    return n


# ───────────────────────── 2. suara ─────────────────────────
def bagian(n: dict) -> dict[str, list[dict]]:
    return {"pembuka": n["pembuka"], "babak-1": n["babak"][0]["baris"], "babak-2": n["babak"][1]["baris"], "penutup": n["penutup"]}


def suara(n: dict, out: Path, bahasa: str) -> dict[str, Path]:
    working("bayu", "Suara teater (satu suara per tokoh)")
    hasil = {}
    for nama, baris in bagian(n).items():
        d = out / nama
        if not (d / "dialog.json").is_file():
            dialog.buat_babak({"baris": baris}, n["pemeran"], bahasa, d, "gemini")
        hasil[nama] = d
    cat = [c for nama in BAGIAN for c in p.load_json(hasil[nama] / "dialog.json").get("catatan", [])]
    if any("edge" in c for c in cat):
        say("bayu", "Catatan: sebagian suara memakai cadangan Edge (kuota Gemini) — " + "; ".join(sorted(set(c for c in cat if "edge" in c)))[:300])
    done("bayu", "Suara teater " + ", ".join(f"{k} {p.load_json(v / 'dialog.json')['durasi']}s" for k, v in hasil.items()))
    return hasil


# ───────────────────────── 3. skenario panggung (Nadia) ─────────────────────────
def skenario(prof: dict, slug: str, n: dict, suara_dir: dict[str, Path], galat: str = "") -> dict[str, Path]:
    SKEN_DIR.mkdir(parents=True, exist_ok=True)
    gaya = atur(prof)["gaya"]
    file = {nama: SKEN_DIR / f"{slug}.{nama}.panggung.json" for nama in BAGIAN}
    if all(f.is_file() for f in file.values()) and not galat:
        return file
    pemeran = {k: v.get("aset") for k, v in n["pemeran"].items() if v.get("aset")}
    rinci = {nama: [{"baris": i + 1, "siapa": b["siapa"], "teks": b["teks"],
                     "detik": round(s["end"] - s["start"], 1)}
                    for i, (b, s) in enumerate(zip(bagian(n)[nama], p.load_json(suara_dir[nama] / "dialog.json")["sentences"]))]
             for nama in BAGIAN}
    working("nadia", f"Skenario panggung ({gaya})")
    reply = ask("nadia", f"""TUGAS PRODUKSI — SKENARIO PANGGUNG TEATER ({'PERBAIKAN' if galat else 'baru'}) — {prof['nama']}, gaya **{gaya}**
Pakai skill `skenario-panggung` (baca SKILL.md + stok gaya {gaya}). JANGAN menulis kode gambar — cukup JSON skenario.
Pemetaan pemeran → aset: {json.dumps(pemeran, ensure_ascii=False)}. Musik: {n.get('musik', 'misterius')}.
Tulis 4 file (satu per bagian), tiap file: {{"gaya": "{gaya}", "musik": "{n.get('musik', 'misterius')}", "pemeran": {json.dumps(pemeran, ensure_ascii=False)},
"judul": "<kartu judul pendek, kosongkan untuk penutup>", "adegan": [satu adegan per baris, "baris" 1..N]}}
{chr(10).join(f'- `catatan/panggung/{slug}.{nama}.panggung.json` — baris: {json.dumps(rinci[nama], ensure_ascii=False)}' for nama in BAGIAN)}
Babak-1 & babak-2 akan jadi Short 9:16 sendiri-sendiri, keempatnya digabung jadi video panjang 16:9 — jaga tokoh, posisi, dan
latar tetap konsisten antarbagian. Tokoh penting di x 150..930.
{('GALAT YANG HARUS DIPERBAIKI:' + chr(10) + galat) if galat else ''}
Baris terakhir persis:
PANGGUNG: {len(BAGIAN)} file | CATATAN: <ringkas>""", [TEAM / "sekar/catatan"])
    for nama, f in file.items():
        sk = p.load_json(f)
        if len(sk.get("adegan", [])) != len(bagian(n)[nama]):
            raise p.StageError(f"skenario {nama}: {len(sk.get('adegan', []))} adegan ≠ {len(bagian(n)[nama])} baris")
    say("nadia", pesan(reply, "Skenario panggung siap dirakit."))
    done("nadia", "Skenario panggung")
    return file


# ───────────────────────── 4. render ─────────────────────────
def render(slug: str, sken: dict[str, Path], suara_dir: dict[str, Path], out: Path,
           shorts: tuple[int, ...] = (1,), panjang_juga: bool = True) -> dict[str, Path]:
    working("nadia", f"Merakit & merender ({len(shorts)} Short 9:16{' + video panjang 16:9' if panjang_juga else ''})")
    v = {}
    for k in shorts:
        f = out / f"short-{k}.mp4"
        if not f.is_file():
            panggung.rakit(sken[f"babak-{k}"], suara_dir[f"babak-{k}"], f"{slug}-b{k}", "9:16", f)
        v[f"short-{k}"] = f
    if not panjang_juga:
        done("nadia", "Render teater selesai")
        return v
    panjang = out / "panjang.mp4"
    if not panjang.is_file():
        potong = []
        for nama in BAGIAN:
            f = out / f"lebar-{nama}.mp4"
            if not f.is_file():
                panggung.rakit(sken[nama], suara_dir[nama], f"{slug}-{nama}-lebar", "16:9", f)
            potong.append(f)
        daftar = out / "lebar.txt"
        daftar.write_text("".join(f"file '{f}'\n" for f in potong))
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(daftar),
                        "-c:v", "libx264", "-crf", "20", "-preset", "medium", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart",
                        str(panjang)], check=True)
    v["panjang"] = panjang
    done("nadia", "Render teater selesai")
    return v


def thumbnail(n: dict, out: Path, suara_dir: dict[str, Path]) -> Path | None:
    """Frame close-up babak 1 (adegan ke-2) dari video panjang + teks besar bergaris (1280×720)."""
    f = out / "thumbnail.jpg"
    if f.is_file():
        return f
    try:
        from PIL import Image, ImageDraw, ImageFont
        d_pembuka = p.load_json(suara_dir["pembuka"] / "dialog.json")["durasi"]
        s = p.load_json(suara_dir["babak-1"] / "dialog.json")["sentences"]
        t = d_pembuka + (s[1]["start"] + s[1]["end"]) / 2 if len(s) > 1 else d_pembuka + 2
        raw = out / "thumb-raw.jpg"
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{t:.2f}", "-i", str(out / "panjang.mp4"),
                        "-frames:v", "1", "-vf", "scale=1280:720", str(raw)], check=True)
        img = Image.open(raw).convert("RGB")
        dr = ImageDraw.Draw(img)
        teks = (n.get("teks_thumbnail") or n["judul_panjang"]).upper()
        font = next((ImageFont.truetype(x, 104) for x in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
                                                          "C:/Windows/Fonts/arialbd.ttf") if Path(x).is_file()), ImageFont.load_default())
        kata, baris = teks.split(), [""]
        for w in kata:
            if dr.textlength((baris[-1] + " " + w).strip(), font=font) > 1150:
                baris.append(w)
            else:
                baris[-1] = (baris[-1] + " " + w).strip()
        y = 720 - 60 - len(baris) * 116
        for b in baris:
            dr.text((640, y), b, font=font, fill="#FFE14D", anchor="ma", stroke_width=10, stroke_fill="#1B1A22")
            y += 116
        img.save(f, quality=92)
        raw.unlink(missing_ok=True)
        return f
    except Exception as e:
        log(f"   thumbnail gagal dibuat: {e}")
        return None


# ───────────────────────── 4b. kemasan (Yoga: yt-package + yt-seo) ─────────────────────────
KEMAS_DIR = TEAM / "yoga/catatan/kemasan"
CEK_JUDUL = TEAM / "yoga/.claude/skills/yt-package/cek_judul.py"


def cek_judul(judul: str, thumb: str | None, nama: str | None) -> list[str]:
    """Masalah teknis judul dari alat skill yt-package (terpotong, kata hampa, mengulang thumbnail, nama legenda)."""
    if not CEK_JUDUL.is_file() or not judul:
        return []
    arg = [konf.PYTHON, "-X", "utf8", str(CEK_JUDUL), "--judul", judul, "--json"] + (["--thumb", thumb] if thumb else []) + \
        (["--nama", nama] if nama else [])
    try:
        r = subprocess.run(arg, capture_output=True, text=True, timeout=60, encoding="utf-8")
        hasil = json.loads(r.stdout)[0]
    except Exception:
        return []
    return [f"\"{judul[:50]}\": {m[1]}" for m in hasil.get("masalah", []) if m[0] != "ponsel"]


def kemas(prof: dict, slug: str, n: dict, naskah_rel: str, video_panjang: bool = True) -> dict:
    """Yoga mengemas judul video panjang + Short, teks thumbnail, deskripsi, tag (skill yt-package, yt-seo) → n diperbarui."""
    KEMAS_DIR.mkdir(parents=True, exist_ok=True)
    f = KEMAS_DIR / f"{slug}.json"
    en = prof["bahasa"] == "en"
    temuan = ""
    for putaran in range(2):
        if not f.is_file() or temuan:
            working("yoga", f"Kemasan judul & thumbnail {prof['nama']}")
            reply = ask("yoga", f"""TUGAS PRODUKSI — KEMASAN VIDEO ({'REVISI' if temuan else 'baru'}) — {prof['nama']} ({p.TODAY}), bahasa {'Inggris' if en else 'Indonesia'}
Pakai skill `yt-package` (judul + teks thumbnail sebagai satu pasangan) dan `yt-seo` (deskripsi & tag). Baca naskah `{naskah_rel}`.
Buat: judul video panjang (≤ 60 karakter, 40 karakter pertama sudah memuat tokoh/kejadian, WAJIB memuat nama legenda/tokoh untuk
pencarian), teks thumbnail ≤ 3 kata yang TIDAK mengulang kata judul, judul Short babak 1 & 2 (masing-masing bisa dipahami sendiri,
≤ 60 karakter, boleh 1 emoji di akhir), deskripsi (2–3 kalimat yang memuat nama legenda/tokoh + asal cerita, "salah satu versi" bila
banyak versi), dan 8–15 tag (nama legenda, tokoh, asal, jenis cerita). Kata paling umum, tanpa kata hampa (luar biasa, heboh, viral…).
{('MASALAH DARI PEMERIKSA JUDUL YANG WAJIB DIPERBAIKI:' + chr(10) + temuan) if temuan else ''}
Tulis `catatan/kemasan/{slug}.json`: {{"judul_panjang", "teks_thumbnail", "judul_short": [babak 1, babak 2], "deskripsi", "tags": [...],
"nama": "<nama legenda/tokoh utama untuk pencarian>"}}
Baris terakhir persis:
KEMASAN: catatan/kemasan/{slug}.json""", [TEAM / "sekar/catatan"])
            say("yoga", pesan(reply, f"Kemasan {prof['nama']} siap."))
        try:
            k = p.load_json(f)
        except Exception as e:
            temuan = f"file kemasan tidak terbaca: {e}"
            continue
        masalah = (cek_judul(k.get("judul_panjang", ""), k.get("teks_thumbnail"), k.get("nama")) if video_panjang else []) + \
            [m for j in (k.get("judul_short") or [])[:2] for m in cek_judul(j, None, None)]
        if not masalah or putaran == 1:
            if masalah:
                log("   kemasan: masih ada catatan teknis — dipakai: " + "; ".join(masalah)[:300])
            done("yoga", "Kemasan judul & thumbnail")
            js = (k.get("judul_short") or [])[:2]
            return dict(n, judul_panjang=k.get("judul_panjang") or n["judul_panjang"],
                        teks_thumbnail=k.get("teks_thumbnail") or n.get("teks_thumbnail"),
                        judul_babak=[js[i] if i < len(js) and js[i] else n["judul_babak"][i] for i in (0, 1)],
                        deskripsi=k.get("deskripsi") or n.get("deskripsi", ""), tags=k.get("tags") or n.get("tags", []))
        temuan = "\n".join(masalah)
    return n


# ───────────────────────── 5. QC & paket ─────────────────────────
def storyboard_short(n: dict, k: int, slug_k: str) -> dict:
    """Bentuk storyboard lama untuk QC Laras & arsip (naskah = kalimat babak)."""
    b = n["babak"][k - 1]
    sb = {"judul": n["judul_babak"][k - 1], "naskah": [x["teks"] for x in b["baris"]],
          "scenes": [{"id": f"b{i + 1}", "kalimat": [i + 1]} for i in range(len(b["baris"]))],
          "deskripsi": n.get("deskripsi", ""), "tags": n.get("tags", []), "teater": True}
    (NASKAH_DIR / f"{slug_k}.storyboard.json").write_text(json.dumps(sb, ensure_ascii=False, indent=1), encoding="utf-8")
    return sb


def bab(suara_dir: dict[str, Path], n: dict, en: bool) -> str:
    """Bab YouTube (yt-chapters): 0:00 pembuka, babak 1, babak 2, penutup — tiap bab ≥ 10 dtk."""
    nama = ["Pembuka" if not en else "Intro", n["babak"][0].get("judul") or "Babak 1", n["babak"][1].get("judul") or "Babak 2",
            "Penutup" if not en else "Ending"]
    t, baris = 0.0, []
    for i, k in enumerate(BAGIAN):
        baris.append(f"{int(t // 60)}:{int(t % 60):02d} {nama[i]}")
        t += p.load_json(suara_dir[k] / "dialog.json")["durasi"]
    return "\n".join(baris)


def paket(prof: dict, slug: str, n: dict, tgl: dt.date, v: dict[str, Path], suara_dir: dict[str, Path], qa: str) -> None:
    """Video panjang (bila ada) + Short yang ada. ✅ pada video panjang → Short ikut terunggah dengan tautannya."""
    en = prof["bahasa"] == "en"
    kaki = "🎬 Made with the help of AI, supervised by humans." if en else "🎬 Dibuat dengan bantuan AI, diawasi manusia."
    iso_a, jam = jam_tayang(prof, tgl)
    iso_b, _ = jam_tayang(prof, tgl, 1)
    dasar = {"tags": n.get("tags") or [], "kategori": "1", "bahasa": prof["bahasa"], "privacy": "private", "made_for_kids": False,
             "contains_synthetic_media": False, "kanal": prof["id"], "catatan": f"QC Laras: {qa}", "teater": slug, "jam": jam}
    ada_panjang = "panjang" in v
    if (OUT / (f"{slug}-panjang" if ada_panjang else f"{slug}-b1") / "publikasi.json").is_file():
        log(f"   paket {slug} sudah dikirim — dilewati")
        return
    lanjut = ""  # keputusan Bos 2026-11-22: Short berdiri sendiri, tidak mengarahkan ke video panjang
    isi, berkas = {}, {}
    for k in (1, 2):
        if f"short-{k}" not in v:
            continue
        s_k = f"{slug}-b{k}"
        isi[s_k] = dict(dasar, judul=n["judul_babak"][k - 1][:100], publish_at=iso_a if k == 1 else iso_b,
                        deskripsi=f"{n.get('deskripsi', '').strip()}\n\n{lanjut}{kaki}")
        if k == 2:
            isi[s_k]["unggah_setelah"] = iso_b[:10]
        berkas[s_k] = v[f"short-{k}"]
    if ada_panjang:
        utama = f"{slug}-panjang"
        isi = {utama: dict(dasar, judul=n["judul_panjang"][:100], publish_at=iso_a, lanjutan=list(isi),
                           deskripsi=f"{n.get('deskripsi', '').strip()}\n\n{bab(suara_dir, n, en)}\n\n{kaki}"), **isi}
        berkas[utama] = v["panjang"]
    else:
        utama = next(iter(isi))
    for s_, meta in isi.items():
        d = OUT / s_
        d.mkdir(exist_ok=True)
        if not (d / "video.mp4").is_file():
            shutil.copy(berkas[s_], d / "video.mp4")
        if s_.endswith("-panjang") and (OUT / slug / "thumbnail.jpg").is_file():
            shutil.copy(OUT / slug / "thumbnail.jpg", d / "thumbnail.jpg")
        (d / "run.json").write_text(json.dumps({"label": f"Teater {prof['nama']} {s_}", "topik": n["judul_panjang"], "fmt": "teater",
                                                "kanal": prof["id"], "bahasa": prof["bahasa"], "teater": slug}, ensure_ascii=False))
        (d / "publikasi.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    tayang = iso_a.replace("T", " ")[:16] + " " + konf.ZONA_LABEL
    isi_teks = " + ".join("video panjang" if x.endswith("-panjang") else f"Short {x[-1]}" for x in isi)
    for s_ in isi:
        if s_ != utama:
            dc.result("yoga", f"👀 [{prof['nama']}] Short: {isi[s_]['judul']}", "ok", "Pratinjau Short (ikut ✅ video panjang).", [], [berkas[s_]])
    dc.result("yoga", f"📦 [{prof['nama']}] {isi[utama]['judul']}", "tunggu",
              f"Tekan ✅ untuk menjadwalkan **{isi_teks}** (tayang {tayang}), atau ❌ + alasan." +
              ("" if qa == "LOLOS" else "\n⚠️ QC Laras masih mencatat temuan — lihat laporan."),
              [("Channel", prof["nama"]), ("Isi", isi_teks), ("Tayang", tayang), ("QC Laras", qa)], [berkas[utama]],
              components=dc.approval_buttons(utama))
    import pengaturan
    if pengaturan.persetujuan_otomatis(utama, qa, log):
        say("yoga", f"{prof['nama']}: {isi_teks} lolos QC → disetujui otomatis & dijadwalkan ✅ (tayang {tayang})")
    else:
        say("yoga", f"Bos, {prof['nama']} siap ditinjau: \"{isi[utama]['judul']}\" ({isi_teks}). Tombol ✅/❌ di {dc.mention('yoga')} 🙏")
    done("yoga", f"Paket teater {prof['nama']}")


def riset_dimas(prof: dict) -> dict:
    """Channel utama (kisah penemuan nyata): paket riset Dimas ≥ 2 sumber dulu, baru naskah."""
    sudah = [f for f in sorted((TEAM / "dimas/catatan/riset").glob(f"{p.TODAY}-*.md"))
             if "siap untuk sekar" in f.read_text(encoding="utf-8")[:600].lower()]
    if sudah:
        return {"Topik": sudah[-1].stem.split("-", 3)[-1].replace("-", " "), "riset": sudah[-1].name}
    run = p.Run(f"Teater {prof['nama']}", "kartun")
    p.stage_riset(run)
    return {"Topik": run.topik, "riset": run.riset.name if run.riset else None}


# ───────────────────────── alur ─────────────────────────
def produksi_cerita(prof: dict, tgl: dt.date, kering: bool = False) -> str:
    import slot
    import kendali
    slug = slug_cerita(prof, tgl)
    out = OUT / slug
    out.mkdir(exist_ok=True)
    rc = slot.rencana_hari(prof, tgl)
    if prof.get("utama") and not rc.get("Topik"):
        rc = dict(rc, **riset_dimas(prof))
    (out / "run.json").write_text(json.dumps({"label": f"Teater {prof['nama']} {tgl.isoformat()}", "topik": rc.get("Topik"),
                                              "fmt": f"teater-{atur(prof)['gaya']}", "kanal": prof["id"], "bahasa": prof["bahasa"]}, ensure_ascii=False))
    t0 = time.time()
    kendali.mulai_kerja(slug, "slot-service.log")
    log(f"===== TEATER {prof['nama']} {tgl} dimulai =====")
    say("raka", f"Tim, cerita teater **{prof['nama']}** dimulai{(': ' + rc['Judul kerja']) if rc.get('Judul kerja') else ''}. "
                "Sekar → Laras (uji baca) → Bayu → Nadia (panggung) → Laras → Yoga.")
    n = naskah_lolos(prof, slug, rc)
    sd = suara(n, out, prof["bahasa"])
    sken = skenario(prof, slug, n, sd)
    shorts = tuple(range(1, int(atur(prof).get("short", 1)) + 1))
    try:
        v = render(slug, sken, sd, out, shorts)
    except Exception as e:  # skenario salah (id/latar tak dikenal, JSON rusak) → satu kali perbaikan oleh Nadia
        log(f"   render gagal: {e}")
        sken = skenario(prof, slug, n, sd, galat=str(e)[-1500:])
        v = render(slug, sken, sd, out, shorts)
    n = kemas(prof, slug, n, f"../sekar/catatan/naskah/{slug}.dialog.json")
    thumbnail(n, out, sd)
    qa = "LOLOS"
    for k in shorts:
        s_k = f"{slug}-b{k}"
        sb = storyboard_short(n, k, s_k)
        hasil, ringkas, _ = slot.qc(prof, s_k, sb, v[f"short-{k}"])
        if hasil != "LOLOS":
            qa = f"REVISI (Short {k}: {ringkas})"
    done("laras", f"QC teater {prof['nama']}: {qa}")
    if not kering:
        paket(prof, slug, n, tgl, v, sd, qa)
    selesai_ditandai(prof, tgl)
    log(f"SELESAI teater dalam {(time.time() - t0) / 60:.1f} menit → {out}")
    for tp in kanal.turunan_dari(prof["id"]):  # versi bahasa lain: panggung yang sama, naskah & suara diadaptasi
        if tp["status"] != "aktif":
            continue
        try:
            turunan(prof, tp, slug, n, sken, tgl, kering)
        except Exception as e:
            log(f"GAGAL turunan {tp['nama']}: {e}")
            dc.error(f"Teater turunan {tp['nama']} gagal: {str(e)[:300]}")
    return slug


def adaptasi(induk: str, tp: dict, n: dict, temuan: str = "") -> dict:
    """Sekar mengadaptasi naskah teater ke bahasa channel turunan — bentuk, pembicara, dan jumlah baris SAMA (panggung dipakai ulang)."""
    import turunan as tu
    path = NASKAH_DIR / f"{induk}.{tp['bahasa']}.dialog.json"
    if path.is_file() and not temuan:
        return p.load_json(path)
    bhs = tu.NAMA_BAHASA.get(tp["bahasa"], tp["bahasa"])
    working("sekar", f"Adaptasi naskah teater ke bahasa {bhs}")
    reply = ask("sekar", f"""TUGAS PRODUKSI TURUNAN — NASKAH TEATER — channel {tp['nama']} ({p.TODAY})
Adaptasi `catatan/naskah/{induk}.dialog.json` ke bahasa {bhs} untuk penonton {tp['target']['negara']} ({tp['target']['penonton']}).
BUKAN terjemahan kata per kata: dialog natural seperti orang bicara, kata paling umum, kalimat pendek, hook tiap babak tetap kuat.
WAJIB SAMA dengan induk: kunci `pemeran` (boleh ubah `gaya` ke bahasa {bhs}), urutan & jumlah baris di pembuka, tiap babak, dan penutup,
serta `siapa` tiap baris — adegan & gambar dipakai ulang. Ganti judul_panjang, judul_babak, judul tiap babak, teks_thumbnail,
deskripsi, tags ke bahasa {bhs}; "bahasa": "{tp['bahasa']}".
{('TEMUAN YANG HARUS DIPERBAIKI:' + chr(10) + temuan) if temuan else ''}
Tulis `catatan/naskah/{path.name}`.
{p.PESAN_RULE} Pesan untuk Bayu.
Baris terakhir persis:
NASKAH: catatan/naskah/{path.name}""")
    a = p.load_json(path)
    for k in ("pembuka", "penutup"):
        if [x["siapa"] for x in a.get(k, [])] != [x["siapa"] for x in n[k]]:
            raise p.StageError(f"adaptasi {tp['bahasa']}: baris {k} tidak sama dengan induk")
    for i in (0, 1):
        if [x["siapa"] for x in a["babak"][i]["baris"]] != [x["siapa"] for x in n["babak"][i]["baris"]]:
            raise p.StageError(f"adaptasi {tp['bahasa']}: baris babak {i + 1} tidak sama dengan induk")
    say("sekar", pesan(reply, f"Bayu, naskah teater {tp['nama']} siap."))
    done("sekar", f"Naskah teater {tp['bahasa']}")
    return a


HARI_PANJANG_TURUNAN = 5   # Sabtu: video panjang channel luar (turunan berbahasa asing)
HARI_PANJANG_INDUK = 6     # Minggu: video panjang channel Indonesia (channel induk) — keputusan Bos 2026-11-24


def giliran_panjang(prof: dict, tgl: dt.date) -> bool:
    """Apakah channel turunan (luar) dari induk ini membuat video panjang hari ini? Keputusan Bos 2026-11-24: video panjang
    seminggu sekali — Sabtu channel luar, Minggu channel Indonesia, hari lain Short semua."""
    return tgl.weekday() == HARI_PANJANG_TURUNAN


def induk_panjang(prof: dict, tgl: dt.date) -> bool:
    """Apakah channel Indonesia (induk) membuat video panjang hari ini? (hanya Minggu)"""
    return tgl.weekday() == HARI_PANJANG_INDUK


def turunan(prof: dict, tp: dict, induk: str, n: dict, sken: dict[str, Path], tgl: dt.date, kering: bool = False) -> None:
    import slot
    slug = f"{induk}-{tp['bahasa']}"
    out = OUT / slug
    out.mkdir(exist_ok=True)
    log(f"===== turunan teater {tp['nama']} dimulai =====")
    a = adaptasi(induk, tp, n)
    sd = suara(a, out, tp["bahasa"])
    judul_bagian = {"pembuka": "", "babak-1": a["babak"][0].get("judul", ""), "babak-2": a["babak"][1].get("judul", ""), "penutup": ""}
    sken_t = {}
    for nama, f in sken.items():  # panggung sama, kartu judul diganti bahasa turunan
        sk = p.load_json(f)
        if sk.get("judul"):
            sk["judul"] = judul_bagian[nama] or sk["judul"]
        g = SKEN_DIR / f"{slug}.{nama}.panggung.json"
        g.write_text(json.dumps(sk, ensure_ascii=False), encoding="utf-8")
        sken_t[nama] = g
    panjang = giliran_panjang(prof, tgl)
    log(f"   {tp['nama']} hari ini: {'video panjang' if panjang else 'Short'} (giliran)")
    v = render(slug, sken_t, sd, out, () if panjang else (1,), panjang)
    a = kemas(tp, slug, a, f"../sekar/catatan/naskah/{induk}.{tp['bahasa']}.dialog.json", panjang)
    if panjang:
        thumbnail(a, out, sd)
    s_q = f"{slug}-panjang" if panjang else f"{slug}-b1"
    hasil, ringkas, _ = slot.qc(tp, s_q, storyboard_short(a, 1, s_q), v["panjang" if panjang else "short-1"])
    qa = "LOLOS" if hasil == "LOLOS" else f"REVISI ({ringkas})"
    if kering:
        return
    paket(tp, slug, a, tgl, v, sd, qa)


COBA_LAGI_MENIT = 30


def slug_cerita(prof: dict, tgl: dt.date) -> str:
    return f"{tgl.isoformat()}-{kanal.kode(prof)}-" + ("v2" if int(atur(prof).get("versi", 1)) >= 2 else "teater")
COBA_MAKS = 10


def tandai_gagal(prof: dict, tgl: dt.date, galat: str, slug: str | None = None) -> None:
    """Produksi teater terhenti (galat / batas mingguan Claude) → dicoba lagi otomatis oleh slot (lanjut dari tahap terakhir)."""
    f = OUT / (slug or slug_cerita(prof, tgl)) / "teater-gagal.json"
    f.parent.mkdir(exist_ok=True)
    lama = p.load_json(f) if f.is_file() else {}
    f.write_text(json.dumps({"waktu": dt.datetime.now().isoformat(timespec="seconds"), "coba": lama.get("coba", 0) + 1,
                             "galat": galat[:500]}, ensure_ascii=False))


def perlu_dilanjutkan(prof: dict, tgl: dt.date, slug: str | None = None) -> bool:
    """Ada produksi teater hari ini yang terhenti dan sudah waktunya dicoba lagi?"""
    d = OUT / (slug or slug_cerita(prof, tgl))
    f = d / "teater-gagal.json"
    if not f.is_file() or (OUT / f"{d.name}-panjang" / "publikasi.json").is_file() or (OUT / f"{d.name}-b1" / "publikasi.json").is_file():
        return False
    g_ = p.load_json(f)
    jeda = dt.datetime.now() - dt.datetime.fromisoformat(g_["waktu"])
    tunggu = dt.timedelta(minutes=COBA_LAGI_MENIT * min(4, 1 + g_.get("coba", 0) // 3))  # 30 → 60 → 90 → 120 menit
    return g_.get("coba", 0) < COBA_MAKS and jeda >= tunggu and dt.datetime.now().hour < 22


def selesai_ditandai(prof: dict, tgl: dt.date, slug: str | None = None) -> None:
    (OUT / (slug or slug_cerita(prof, tgl)) / "teater-gagal.json").unlink(missing_ok=True)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--kanal", required=True)
    ap.add_argument("--tanggal")
    ap.add_argument("--kering", action="store_true")
    a = ap.parse_args()
    tgl = dt.date.fromisoformat(a.tanggal) if a.tanggal else dt.date.today()
    prof = kanal.baca(kanal.cari(a.kanal))
    if not p.acquire_lock():
        log("produksi lain sedang berjalan — coba lagi nanti")
        return 2
    produksi_cerita(prof, tgl, a.kering)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
