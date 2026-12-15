"""teater2.py — alur VIDEO PANJANG + SHORT v2 (keputusan Bos 2026-11-20, docs/rencana-teater-serial.md bagian v2).

Belajar dari v1 (visual tak sesuai kalimat, video panjang = potongan tempelan, Short menggantung, thumbnail polos):
  * SATU topik, DUA naskah utuh: Short 30–40 dtk (satu pertanyaan → satu jawaban, narator memimpin, lengkap & memuaskan,
    pola contoh "Kenapa gajah nggak pernah kabur?") dan video panjang ± 2–3 menit (cerita utuh mengalir, dialog tokoh).
  * Setiap kalimat punya "gambar" wajib (apa yang terlihat di layar) — Nadia menggambarnya persis.
  * Animasi: Animation Studio (Nadia menggambar isi cerita: tokoh & benda khusus). Video panjang digambar dulu (16:9),
    Short memakai ulang tokoh/benda/latarnya (9:16). Thumbnail video panjang digambar khusus (brief Yoga, yt-package).
  * Suara: tiap tokoh suara Gemini BERBEDA (dipilih otomatis), narator khas channel.
Langkah bisa dilanjutkan (hasil tersimpan dipakai ulang); coba ulang otomatis lewat slot (teater.tandai_gagal).

  python teater2.py --kanal asal [--tanggal 2026-11-21] [--kering]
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
import studio
import teater as t1
import bukti as bk
import sfx as efek

dc, log, say, working, done, ask, field, pesan = p.dc, p.log, p.say, p.working, p.done, p.ask, p.field, p.pesan
TEAM, OUT = p.TEAM, p.OUTPUT
NASKAH_DIR = t1.NASKAH_DIR
GAYA_STUDIO = {"konon": "kartun", "bulat": "kartun"}   # keputusan Bos 2026-11-21: kedua gaya (+ turunan EN) = kartun stick figure hangat
# (sebelumnya "konon" cat air, "bulat" pixel). Pembeda antarchannel = MEREK & ARAHAN_CHANNEL (warna, suasana, jenis bukti).
MEREK = {  # spesifikasi tetap per gaya (panduan HyperFrames: satu sumber merek, warna persis, daftar larangan)
    "bulat": "MEREK KARTUN PENEMU: tinta #2a2024, latar krem #efe0c2, aksen terakota #d4664a & mustard #e3b04b, sorot caption #f2c14e; "
              "huruf tebal sans; grain ± 4% + vinyet tipis HANYA di lapisan gambar. LARANGAN: gradien neon, bayangan tipis 1 px, "
              "teks putih tanpa garis tepi, ikon emoji di layar, lebih dari 3 warna aksen dalam satu adegan.",
    "konon": "MEREK DONGENG: gaya kartun stick figure yang sama dengan gaya penemu, tetapi suasana DONGENG: tinta #2a2024, latar senja/malam "
             "lembut (biru tua #2f3557, teal #5fa39a, plum #8c5a8f, krem #efe0c2 untuk siang), aksen emas bintang #f2d06b; tokoh memakai "
             "pakaian & penutup kepala khas budaya asal legenda (lewat `topi`/`baju`/`warna`), makhluk/benda ajaib digambar sederhana "
             "dengan kilau (`Stick.kilau`, `bintang`). Sorot caption #f2c14e. LARANGAN: warna neon, terlihat seperti video sains/pabrik, "
             "efek kilau di setiap adegan (simpan untuk momen ajaib), emoji di layar.",
}
ARAHAN_GAYA = {
    "kartun": "GAYA KARTUN (Bos 2026-11-21): WAJIB pakai kit `kit/stick.js` (baca `kit/STICK.md` dulu, tiru tempo `kit/stick-contoh/shots.js`): "
              "tokoh stick figure kepala besar & ekspresif, kamera tak pernah diam, whip pan, benturan = dentum+guncang. Tampilan hangat: garis "
              "tinta tebal, warna lembut Stick.WARNA/LATAR, detail kecil yang hidup. Susun film dengan `Stick.adegan(ctx, t, SHOTS)`.",
    "pixel": "GAYA PIXEL: gambar bentuk BESAR & sederhana (sedikit detail kecil — detail halus pecah jadi kotak), wajah & ekspresi dibesarkan, "
             "benda kunci besar di tengah, warna kontras jelas, teks layar tetap besar. Retro tapi tetap mudah dibaca di HP.",
    "watercolor": "GAYA CAT AIR: hangat & lembut, tapi subjek tetap jelas (kontras cukup, tidak buram).",
    "flat": "GAYA FLAT: bentuk bersih, warna cerah, kontras jelas.",
}
SUARA_POOL = {  # suara Gemini per jenis; tiap tokoh dalam satu cerita mendapat suara yang berbeda
    "pria": ["Orus", "Charon", "Fenrir", "Iapetus", "Umbriel", "Algenib", "Rasalgethi", "Alnilam"],
    "tua": ["Gacrux", "Algenib", "Charon", "Iapetus"],
    "wanita": ["Kore", "Aoede", "Despina", "Sulafat", "Vindemiatrix", "Callirrhoe"],
    "anak": ["Leda", "Achernar", "Zephyr", "Puck"],
}


def atur(prof: dict) -> dict:
    return t1.atur(prof)


def gaya_animasi(prof: dict) -> str:
    """'kartun' (2D, bawaan) atau '25d' (latar & benda 3D + stickman 2D) — pilihan Bos per channel di Profil Channel."""
    return "25d" if (prof.get("konten") or {}).get("gaya_animasi") == "25d" else "kartun"


ARAHAN_25D = """GAYA 2.5D (dipilih Bos untuk channel ini): LATAR & BENDA = 3D, TOKOH = stickman 2D. BACA DULU `kit/DUA5D.md` dan tiru contoh
`kit/contoh-25d/film.js` + `kit/contoh-25d/adegan.forma`. Tulis juga `__REL__/model/adegan.forma` (latar & benda, bahasa Forma-Pipe;
pipeline mengubahnya jadi model/adegan.glb). Di film.js: `const D = await Dua5D.mulai({glb: 'model/adegan.glb'})` di init,
`Dua5D.kamera(t); Dua5D.gambar(ctx)` lalu tokoh `Stick.tokoh` di `Dua5D.posisi([x,0,z])` di draw, `Stick.caption` di overlay.
Foto asli (visual "bukti") & grafik tetap di overlay seperti biasa. Jangan memodelkan tokoh 3D; jangan import() (pakai D.THREE)."""


def gaya_studio(prof: dict) -> str:
    return GAYA_STUDIO.get(atur(prof).get("gaya", "konon"), "watercolor")


# ───────────────────────── 1. naskah ─────────────────────────
# Bos 2026-11-22: "naskahnya kurang nyambung, harus ada kesimpulan, maksud cerita itu apa — durasi tidak perlu dipikirkan,
# yang penting cerita sampai ke penonton". Durasi longgar; yang wajib: alur sebab-akibat nyambung + kesimpulan/makna.
ALUR_WAJIB = """ALUR & KESIMPULAN (WAJIB, lebih penting dari durasi):
- NYAMBUNG: tiap kalimat lanjutan langsung dari kalimat sebelumnya (karena itu… / lalu… / ternyata…). Jangan lompat kejadian;
  penonton harus tahu SIAPA, KENAPA, dan APA AKIBATNYA. Setiap pertanyaan yang dilempar di awal ("Kok bisa?") DIJAWAB jelas.
- CERITA UTUH UNTUK PENONTON BARU (Bos 2026-11-24 — anggap penonton BELUM PERNAH dengar ceritanya):
  * SEBAB kejadian utama wajib ada (mis. Zeus menghukum manusia KARENA Prometheus mencuri api).
  * Tiap TOKOH dikenalkan sebelum/saat pertama muncul — siapa dia & hubungannya ("Epimetheus, adik Prometheus").
  * BENDA PENTING disebut asal mulanya & aturannya/larangannya ("guci titipan Zeus — jangan pernah dibuka!").
  * Hal yang tersisa/akibat akhir dijelaskan artinya, bukan cuma disebut.
  * Supaya dialog tetap banyak, penjelasan BOLEH diucapkan tokoh sendiri (Zeus: "Manusia harus dihukum! Simpan guci ini,
    jangan dibuka!"). Lebih baik buang detail tambahan (tahun, nama penerjemah, versi lain) daripada membuang sebab/pengenalan.
  * Tanpa kalimat ragu-ragu/janggal ("biasanya disebut…", "kurasa…").
  Pola: SEBAB → (TOKOH + BENDA + LARANGAN/TUJUAN) → PELANGGARAN/USAHA → AKIBAT → YANG TERSISA → "Jadi, …".
- KESIMPULAN (Bos 2026-11-22): sebelum ajakan, SATU kalimat yang MENYIMPULKAN CERITANYA SENDIRI supaya penonton paham
  maksudnya — inti kejadian + jawabannya, diawali "Jadi, …". Contoh legenda: "Jadi, Taro pulang tiga ratus tahun terlambat
  karena waktu di istana laut berjalan jauh lebih lambat." Contoh penemuan: "Jadi, microwave lahir dari cokelat yang meleleh
  di saku seorang insinyur radar." BUKAN nasihat, pesan moral, atau pelajaran hidup ("cerita ini mengingatkan kita…",
  "kita harus…", "pelajarannya…") — itu DILARANG.
- PENUTUP: kesimpulan cerita → SATU kalimat ajakan mengikuti channel sebagai kalimat PALING TERAKHIR. DILARANG kalimat setelah
  ajakan dan DILARANG kalimat menggantung/terpotong ("…", "orang masih bercerita…") — semua kalimat selesai.
- Batas durasi (Bos 2026-11-22 sore): Short di bawah 1 menit, video panjang ± 2 menit — alur & konsep SAMA,
  hanya beda panjang. Di dalam batas itu, utamakan cerita sampai ke penonton; tetap padat, tanpa pengulangan."""
HOOK_WAJIB = """HOOK KALIMAT 1 (Bos 2026-11-24, terutama channel dongeng/legenda): JANGAN dibuka dengan "Konon", "Alkisah", "Pada zaman
dahulu", "Once upon a time", "Legend has it", "They say". Buka langsung dengan HAL ANEH / MOMEN TEGANG / PERTANYAAN yang membuat
penonton penasaran dan ingin tahu kelanjutannya — sebut tokoh & keanehannya konkret, jawabannya ditahan. Contoh pola:
"Seorang putri cuma boleh bertemu suaminya satu malam dalam setahun — dan ayahnya sendiri yang memutuskan itu." /
"Kenapa di danau ini tidak ada satu ikan pun yang berani berenang di tengah?" / "Malam itu seekor sapi tiba-tiba bisa bicara."
`hook_teks` juga memancing penasaran (bukan judul legenda).
"""
POLA_SHORT = """SHORT (MAKS 1 menit — Bos 2026-11-22; ± 45–58 detik, 9–15 kalimat, ± 90–118 kata — JANGAN lebih dari 118 kata (ada jeda antara narator & tokoh):
suara bersemangat & jelas ± 2,5 kata/dtk; kalimat pendek-pendek supaya terasa "jlep") — cerita LENGKAP yang bisa dinikmati sendiri, pola contoh viral
"Kenapa gajah nggak pernah kabur?": kalimat 1 = pertanyaan/keanehan yang langsung terbayang; lalu jawaban diceritakan
langkah demi langkah dengan kejadian konkret yang saling menyambung; lalu penyelesaian yang "kena"; lalu KESIMPULAN (maksud
cerita); terakhir SATU kalimat ajakan mengikuti channel (JANGAN menyuruh menonton video panjang/video lain — Short ini
berdiri sendiri). TOKOH BANYAK BICARA (Bos 2026-11-24): minimal 4 baris dialog tokoh (± 40% baris) — tokoh mengucapkan
sendiri perasaan, keputusan & pertengkarannya; narator hanya menyambung (tempat, waktu, lompatan kejadian). Penonton Short harus paham & puas.
""" + ALUR_WAJIB + HOOK_WAJIB
POLA_PANJANG = """VIDEO PANJANG (± 2 menit — Bos 2026-11-22 sore: dipendekkan agar film ringan & kuota cukup; 1:45–2:20, 18–30 baris, 270–340 kata (± 2,5 kata/dtk); ALUR SAMA dengan Short, hanya lebih rinci: lebih banyak kejadian, dialog & detail); ALUR SAMA dengan Short, hanya lebih rinci: lebih banyak kejadian, dialog & detail) — cerita utuh yang MENGALIR dari awal sampai akhir:
pembuka (hook pemancing penasaran, TANPA membocorkan ending) → perkenalan tokoh & tempat → masalah → usaha/dialog tokoh → puncak →
penyelesaian → KESIMPULAN (maksud cerita) → penutup (asal cerita "salah satu versi" bila perlu + satu pertanyaan ke penonton
+ ajakan mengikuti channel sebagai kalimat terakhir). TOKOH BANYAK BICARA (Bos 2026-11-24): minimal 10 baris dialog tokoh
(± 45% baris) — kejadian penting diperankan lewat percakapan tokoh, bukan diceritakan narator. Tidak ada rangkuman ulang di tengah.
""" + ALUR_WAJIB + HOOK_WAJIB


ATURAN_V3 = """KONSEP VIDEO v3 (keputusan Bos 2026-11-21) — durasi & alur cerita TETAP, cara tampil diperkaya:
TIGA JENIS VISUAL per baris (`"visual"`):
- "tokoh"  = adegan animasi tokoh kita (dialog, aksi, perasaan). SEMUA baris dialog tokoh = "tokoh".
- "bukti"  = foto/arsip ASLI saat narator menyebut fakta, tempat, benda, atau orang nyata. Wajib `"label"` (≤ 5 kata, bahasa
             naskah, mis. "Ilustrasi alkemis Tiongkok kuno") dan `"cari"`: 3 kata kunci PENDEK (1–3 kata per kata kunci; kata kunci panjang
             sering tidak menemukan apa pun — mis. ["Urashima Taro", "tamatebako", "Japanese shrine"]), 2–3 kata kunci
             pencarian BAHASA INGGRIS untuk Wikimedia Commons, dari spesifik ke umum (mis. ["3M Saint Paul factory 1950s",
             "3M company history", "1950s chemistry laboratory"]) — kata kunci TERAKHIR selalu UMUM (jenis tempat/benda/era) supaya
             selalu ada foto ilustrasi. Short 4–6 baris bukti, video panjang 9–15 (Bos: foto asli diperbanyak).
- "grafik" = motion graphic penjelas: `"grafik": {"jenis": "angka|peta|garis_waktu|label", "isi": "<teks/angka/tempat>"}`
             (mis. angka "70 negara", peta "Saint Paul, USA", garis waktu "1952 → 1956"). Short 1–2, panjang 2–4.
Selang-seling, jangan 3 baris berturut jenis sama kecuali dialog. Bila sebuah fakta tak mungkin punya foto asli → "tokoh".
UNTUK LEGENDA/DONGENG: "bukti" HANYA untuk hal NYATA yang terkait (tempat yang dikaitkan dengan legenda,
artefak/naskah kuno di museum, peta wilayah asal cerita, alat musik/benda budaya). Labelnya jujur, mis. "Danau yang dikaitkan
dengan legenda ini" — JANGAN membuat legenda seolah peristiwa nyata. Short legenda 3–5 bukti (tempat, artefak, alam, budaya terkait); sisanya adegan tokoh.
GAYA BICARA: `"nada"` per baris = cepat (hook, rasa penasaran) | santai (penjelasan) | pelan (fakta mengejutkan/puncak) | tegang.
`"hening": true` pada baris yang SEBELUMNYA perlu jeda dramatis (maks 2 per naskah). Naskah gaya ngobrol: sapa penonton
"kamu"/"you", lempar pertanyaan, pakai kalimat penggantung ("tapi ada satu masalah…") sebelum jawaban.
TEKS LAYAR: `"tekan": ["kata"]` = 1–2 kata kunci per baris yang disorot di subtitle (angka, nama, "ternyata"). Tiap bagian
punya `"hook_teks"`: ≤ 6 kata besar di 2 detik pertama (pertanyaan pemancing, tidak sama persis dengan kalimat 1).
EFEK SUARA (Bos 2026-12-09: REALISTIS & PELAN): `"sfx": [{"id": "whoosh-transisi", "prompt": "...", "jenis": "sekali", "kata": "<kata pemicu>"}]`
HANYA (1) perpindahan adegan/kamera (whoosh/swish) dan (2) suara BENDA atau TEMPAT yang nyata di cerita (tutup keramik, pintu,
langkah, air, angin, api; suasana tempat: "jenis": "latar"). DILARANG bunyi kartun/komedi (boing, peluit, pop, buzzer) dan bunyi
emosi orang (desah sedih/kecewa, "sial", tawa, tepuk tangan, napas kaget, detak jantung), ding/kilau ajaib, dentum dramatis.
Short maks 6 efek kata, video panjang maks 14. UTAMAKAN `id` yang SUDAH ADA di pustaka Bayu (gratis & langsung siap):
__PUSTAKA_SFX__
Efek baru hanya bila benar-benar tidak ada yang cocok (`id` pendek huruf kecil-strip, `prompt` bahasa Inggris).
MUSIK: `"balik": <nomor baris>` di tiap bagian = baris tempat cerita berbalik/memuncak (musik berganti ke "musik_balik").
SHORT BERPUTAR: kalimat terakhir Short nyambung ke kalimat pertama (penonton tanpa sadar menonton ulang). Jawaban jangan
dibuka sebelum 2/3 Short.
KERAJINAN (panduan HyperFrames): tiap bagian punya `"kepala": {"pesan": "<1 kalimat yang harus diingat>", "alur": "<penasaran →
… → puas>", "suasana": "..."}`. Tiap baris: `"fokus"` = SATU hal yang paling besar di layar saat itu, `"emosi"` = rasa yang
dikejar penonton (penasaran/kaget/lega/geli/kagum). Tandai TEPAT SATU baris `"napas": true` (paling tenang, paling lama
dibaca) — baris lain terus berkembang. Satu `"motif"` (benda/suara kecil) muncul di awal dan kembali lebih besar di akhir
(tulis di kepala: `"motif": "..."`). Tiap detik punya tugas: tidak ada baris pengisi.
KEPADATAN: suara ± 2.2 kata/detik → satu baris ≤ 19 kata (paling banyak 2 baris sampai 26 kata). Short: kalimat 1 = hook yang
langsung terlihat di bingkai pertama, ide baru tiap 2–4 dtk. Video penjelas dibuka dengan ORANG/SITUASI, bukan definisi.
BENTUK BARIS (`"bentuk"`, opsional, supaya baris yang mirip tampil berbeda): mitos_dicoret | sebelum_sesudah | satu_dari_banyak |
langkah | kutipan | bab — Nadia menggambarnya sesuai bentuk itu."""


def tulis_naskah(prof: dict, slug: str, rencana: dict, temuan: str = "", bag: str = "short") -> dict:
    path = NASKAH_DIR / f"{slug}.v2.json"
    if path.is_file() and not temuan:
        log("   naskah v2 sudah ada — dipakai")
        return p.load_json(path)
    k = prof["konten"]
    topik = (f"Topik: **{rencana.get('Topik')}** (asal: {rencana.get('Asal', '-')}); judul kerja: {rencana.get('Judul kerja', '-')}; "
             f"hook usulan: {rencana.get('Hook', '-')}; risiko: {rencana.get('Risiko', '-')}."
             if rencana.get("Topik") else "Belum ada rencana — pilih sendiri satu topik niche yang belum pernah dibuat.\n"
             + __import__("riwayat_topik").ATURAN + "\n" + __import__("riwayat_topik").ringkas(120))
    if rencana.get("riset"):
        topik += f"\nPAKET RISET DIMAS (dasar fakta, jangan klaim di luar isinya): `../dimas/catatan/riset/{rencana['riset']}`."
    nama_bag = 'Short' if bag == 'short' else 'video panjang'
    working("sekar", f"Menulis naskah {nama_bag} {prof['nama']}")
    reply = ask("sekar", f"""TUGAS PRODUKSI — NASKAH v2 ({'REVISI' if temuan else 'baru'}) — {prof['nama']} ({p.TODAY})
Niche: {k['niche']}. Penonton dewasa muda (25–44 th). Hindari: {k['hindari']}. {topik}
Skill WAJIB: `naskah-mudah-dipahami` (baca dulu, jalankan daftar ceknya), lalu `teknik-cerita`, `gaya-bahasa-lisan`, `yt-script`/`yt-shorts`
(bagian hook & retensinya saja — format 2 babak di skill itu sudah DIGANTI aturan di bawah).
SATU naskah saja: {nama_bag} (keputusan Bos 2026-11-22: Short ya Short, video panjang ya video panjang — tiap video konten
sendiri dengan topik sendiri, berdiri sendiri, tidak mengarahkan ke video lain; ajakan di akhir = mengikuti channel ini).
{POLA_SHORT if bag == 'short' else POLA_PANJANG}
{t1.ATURAN_BAHASA}
{ATURAN_V3.replace("__PUSTAKA_SFX__", efek.library_summary()[:6000])}
GAMBAR PER KALIMAT (wajib): setiap baris punya "gambar" = apa yang terlihat di layar saat kalimat itu diucapkan, konkret &
bisa digambar (siapa, sedang apa, benda apa, sudut kamera: lebar/sedang/close-up). Gambar harus menunjukkan PERSIS isi
kalimat (kalimat "kambing melompat-lompat" → kambing yang melompat, bukan orang). Pakai satu tokoh utama & satu latar
utama yang konsisten; tambah tokoh/latar hanya bila cerita butuh.
Pemeran: narator + tokoh (id huruf kecil tanpa spasi); `jenis` = narator|pria|tua|wanita|anak; `ciri` = penampilan singkat
untuk digambar (umur, pakaian khas asal cerita, warna). `aset_khusus` = makhluk/benda/tempat khas cerita yang wajib digambar
(mis. kambing, buah kopi merah, biara batu) dengan ciri singkat.
{('TEMUAN YANG WAJIB DIPERBAIKI:' + chr(10) + temuan) if temuan else ''}
Tulis `catatan/naskah/{slug}.v2.json` (HANYA kunci "{bag}", jangan tulis kunci format lain):
{{"bahasa": "{prof['bahasa']}", "judul_kerja": "...", "pemeran": {{"narator": {{"jenis": "narator"}}, "<id>": {{"jenis": "...", "ciri": "...", "gaya": "cara bicara"}}}},
"aset_khusus": [{{"nama": "...", "ciri": "..."}}], "latar": [{{"nama": "...", "ciri": "..."}}],
{('"short": {"judul": "...", "hook_teks": "...", "balik": 5, "baris": [{"siapa": "narator", "teks": "...", "gambar": "...", "visual": "tokoh|bukti|grafik", '
  '"label": "...", "cari": ["..."], "grafik": {"jenis": "...", "isi": "..."}, "nada": "cepat|santai|pelan|tegang", "hening": false, "tekan": ["..."], "sfx": []}]},')
 if bag == 'short' else
 ('"panjang": {"judul": "...", "hook_teks": "...", "balik": 14, "baris": [{"siapa": "...", "teks": "...", "gambar": "...", "visual": "tokoh|bukti|grafik", '
  '"label": "...", "cari": ["..."], "grafik": {"jenis": "...", "isi": "..."}, "nada": "...", "tekan": [], "sfx": [], "bab": "<judul bab, hanya di baris awal bagian>"}]},')}
"musik": "misterius|tenang|ceria|sedih|tegang|heroik", "musik_balik": "<suasana saat berbalik>", "deskripsi": "...", "tags": [...]}}
{p.PESAN_RULE} Pesan untuk Laras.
Baris terakhir persis:
NASKAH: catatan/naskah/{slug}.v2.json""", [TEAM / "dimas/catatan"])
    n = p.load_json(path)
    say("sekar", pesan(reply, f"Laras, naskah {nama_bag} \"{n.get('judul_kerja')}\" siap diuji baca."))
    done("sekar", "Naskah v2")
    return n


def cek_bentuk(n: dict, bag_hari: str = "short") -> list[str]:
    err = []
    for k in ("pemeran", bag_hari):
        if not n.get(k):
            err.append(f"`{k}` kosong")
    if err:
        return err
    for bag, (b_min, b_max, w_min, w_max) in {"short": (8, 16, 85, 118), "panjang": (16, 32, 250, 350)}.items():
        if bag != bag_hari:
            continue
        baris = n[bag].get("baris") or []
        kata = sum(len(x.get("teks", "").split()) for x in baris)
        if not b_min <= len(baris) <= b_max:
            err.append(f"{bag}: {len(baris)} baris (harus {b_min}–{b_max})")
        if not w_min <= kata <= w_max:
            err.append(f"{bag}: {kata} kata (harus ± {w_min}–{w_max})")
        for x in baris:
            if x.get("siapa") not in n["pemeran"]:
                err.append(f"{bag}: pembicara '{x.get('siapa')}' tidak ada di pemeran")
            if not (x.get("gambar") or "").strip():
                err.append(f"{bag}: baris tanpa 'gambar': \"{x.get('teks', '')[:40]}…\"")
            if x.get("visual") not in ("tokoh", "bukti", "grafik"):
                x["visual"] = "tokoh"  # kosong/salah tulis → aman: digambar sebagai adegan tokoh
            if x["visual"] == "bukti" and not [q for q in (x.get("cari") or []) if isinstance(q, str) and q.strip()]:
                err.append(f"{bag}: baris bukti tanpa kata kunci 'cari': \"{x.get('teks', '')[:40]}…\"")
            if x["visual"] == "grafik" and not (x.get("grafik") or {}).get("isi"):
                x["visual"] = "tokoh"
        if baris:  # Bos 2026-11-22: akhir Short "Di Jepang, orang masih bercerita…" menggantung → dilarang
            akhir = (baris[-1].get("teks") or "").strip()
            if akhir.endswith(("…", "...", ",", "-", "—")):
                err.append(f"{bag}: kalimat terakhir menggantung (\"{akhir[-50:]}\") — tutup dengan kalimat utuh; ajakan mengikuti channel jadi kalimat paling akhir")
        jml_bukti = sum(1 for x in baris if x.get("visual") == "bukti")
        if jml_bukti < {"short": 3, "panjang": 9}[bag]:  # Bos: foto asli diperbanyak (Short ≥ 3, panjang ≥ 9)
            err.append(f"{bag}: baris foto asli (visual \"bukti\") hanya {jml_bukti} — minimal {3 if bag == 'short' else 9}")
        jml_dialog = sum(1 for x in baris if str(x.get("siapa", "narator")).lower() != "narator")
        if jml_dialog < {"short": 4, "panjang": 10}[bag]:  # Bos 2026-11-24: dialog tokoh ditambah
            err.append(f"{bag}: dialog tokoh hanya {jml_dialog} baris — minimal {4 if bag == 'short' else 10}; biarkan tokoh mengucapkan sendiri perasaan & keputusannya")
        awal = (baris[0].get("teks") or "").strip().lower() if baris else ""
        if awal.startswith(("konon", "alkisah", "pada zaman dahulu", "zaman dahulu", "dahulu kala", "once upon", "legend has it", "they say", "long ago")):
            err.append(f"{bag}: kalimat 1 dibuka \"{awal[:30]}…\" — buka dengan hal aneh/momen tegang/pertanyaan yang membuat penasaran (lihat HOOK KALIMAT 1)")
        jml_sfx = sum(len(x.get("sfx") or []) for x in baris)
        if jml_sfx > {"short": 8, "panjang": 20}[bag]:
            err.append(f"{bag}: {jml_sfx} efek suara (maks {8 if bag == 'short' else 20}) — jangan terlalu ramai")
    return err[:12]


def uji_baca(prof: dict, slug: str, terakhir: bool, bag: str = "short") -> tuple[bool, str]:
    working("laras", "Uji baca naskah v2")
    reply = ask("laras", f"""TUGAS PRODUKSI — UJI BACA NASKAH v2 — {prof['nama']} ({p.TODAY})
Baca `../sekar/catatan/naskah/{slug}.v2.json` sebagai penonton awam yang menonton di HP sambil lalu. Ukuran: daftar cek di
`../sekar/.claude/skills/naskah-mudah-dipahami/SKILL.md`. Nilai:
Naskah ini hanya berisi {'SHORT' if bag == 'short' else 'VIDEO PANJANG'} (berdiri sendiri, tidak mengarahkan ke video lain).
1. {'SHORT berdiri sendiri: kalimat 1 langsung memancing; jawaban/penyelesaian jelas; penonton paham & puas.' if bag == 'short' else
    'VIDEO PANJANG mengalir: satu alur sebab-akibat, pembuka tidak membocorkan ending, tidak ada pengulangan/rangkuman ulang, ' +
    'ending tuntas.'}
2. NYAMBUNG: tiap kalimat lanjut dari kalimat sebelumnya, tidak ada lompatan; pertanyaan di awal dijawab jelas. Tidak nyambung = BERAT.
2b. PENONTON BARU (Bos 2026-11-24): baca seolah kamu BELUM PERNAH mendengar cerita/legenda/penemuan ini — LUPAKAN yang kamu
   tahu. Tulis di laporan pertanyaan yang muncul di kepala penonton baru: "kenapa dia melakukan itu?", "siapa dia?", "benda
   itu dari mana?", "kenapa tidak boleh?", "artinya apa?". SATU saja pertanyaan seperti itu yang tidak terjawab di naskah =
   masalah BERAT → REVISI (sebut barisnya & apa yang kurang). Kalimat ragu-ragu/janggal ("biasanya disebut…", "kurasa…") = REVISI.
3. KESIMPULAN: sebelum ajakan ada satu kalimat "Jadi, …" yang menyimpulkan ceritanya sendiri (inti kejadian + jawabannya).
   Tidak ada kesimpulan, penonton awam masih bertanya "jadi maksudnya apa?", ATAU kesimpulannya berupa nasihat/pesan
   moral/pelajaran ("cerita ini mengingatkan kita…") = masalah BERAT → REVISI.
4. Ajakan di akhir mengarah ke channel ini (ikuti/subscribe), BUKAN "tonton video panjang/lengkap", dan ajakan itu kalimat
   TERAKHIR. Kalimat menggantung/terpotong ("…") atau kalimat tambahan setelah ajakan = masalah BERAT → REVISI.
Durasi BUKAN alasan revisi selama Short < 1 menit dan video panjang ± 2 menit (keputusan Bos 2026-11-22).
5. GAMBAR tiap kalimat persis menunjukkan isi kalimat & bisa digambar; tokoh/latar utama konsisten.
6. Kata sehari-hari yang paling umum, kalimat pendek. Kalimat 1 harus membuat penasaran (bukan "Konon…/Alkisah…/Once upon a time…"). Fakta sesuai riset; aman budaya.
REVISI hanya untuk masalah BERAT (bingung, tidak nyambung, gambar tak sesuai, salah fakta); usulan kecil = saran, tetap LOLOS.
{'Ini uji baca terakhir: LOLOS kecuali masih ada masalah berat.' if terakhir else ''}
Simpan laporan ke `catatan/qa/{slug}-naskah.md`.
{p.PESAN_RULE}
Baris terakhir persis:
UJI: <LOLOS/REVISI> | TEMUAN: <daftar singkat, atau ->""", [TEAM / "sekar/catatan"])
    ok = "LOLOS" in (field(reply, "UJI") or "").upper()
    temuan = field(reply, "TEMUAN") or ""
    lap = TEAM / "laras/catatan/qa" / f"{slug}-naskah.md"
    if not ok and lap.is_file():
        temuan = lap.read_text(encoding="utf-8")[-3000:]
    say("laras", pesan(reply, f"Uji baca naskah: {'LOLOS' if ok else 'REVISI'}."))
    done("laras", f"Uji baca v2: {'LOLOS' if ok else 'REVISI'}")
    return ok, temuan


def naskah_lolos(prof: dict, slug: str, rencana: dict, bag: str = "short") -> dict:
    tanda = OUT / slug / "naskah-lolos.json"
    path = NASKAH_DIR / f"{slug}.v2.json"
    if tanda.is_file() and path.is_file() and path.stat().st_mtime <= tanda.stat().st_mtime:
        return p.load_json(path)
    n = tulis_naskah(prof, slug, rencana, bag=bag)
    uji = 0
    for putaran in range(5):
        err = cek_bentuk(n, bag)
        if err:
            if putaran == 4:
                raise p.StageError("bentuk naskah v2 masih salah: " + "; ".join(err)[:300])
            n = tulis_naskah(prof, slug, rencana, "Pemeriksaan otomatis (bentuk): " + "; ".join(err), bag)
            continue
        uji += 1
        ok, temuan = uji_baca(prof, slug, uji >= 3, bag)
        if ok or uji >= 3:
            tanda.write_text(json.dumps({"lolos": dt.datetime.now().isoformat(timespec="seconds"), "uji": uji}))
            return n
        n = tulis_naskah(prof, slug, rencana, temuan, bag)
    return n


# ───────────────────────── 1b. bukti asli (foto/arsip berlisensi aman) ─────────────────────────
def cari_bukti(prof: dict, slug: str, n: dict, out: Path) -> dict:
    """Kandidat dari Wikimedia Commons (lisensi aman saja) → Dimas memilih yang paling cocok per baris → bukti.json.
    Gagal di mana pun (internet, tidak ada hasil, Dimas tidak memilih) → baris itu digambar Nadia sebagai adegan tokoh."""
    f = out / "bukti.json"
    if f.is_file():
        return p.load_json(f)
    folder = out / "bukti"
    try:
        kand = bk.kandidat(n, folder, log=log)
    except Exception as e:
        log(f"   bukti: pencarian gagal ({e}) — semua baris bukti digambar sebagai adegan tokoh")
        kand = {}
    pilihan: dict[str, dict | None] = {k: None for k in kand}
    if any(kand.values()):
        working("dimas", "Memilih foto/arsip asli untuk video")
        baris = {k: (n[k.split("-")[0]]["baris"][int(k.split("-")[1]) - 1]) for k in kand}
        daftar = {k: {"teks": baris[k]["teks"], "gambar": baris[k].get("gambar"),
                      "kandidat": [{"no": i + 1, "file": str(folder / c["file"]), "judul": c["judul"],
                                    "keterangan": c["keterangan"][:200], "tanggal": c["tanggal"]} for i, c in enumerate(v)]}
                  for k, v in kand.items() if v}
        reply = ask("dimas", f"""TUGAS PRODUKSI — PILIH BUKTI ASLI — {prof['nama']} ({p.TODAY})
Untuk tiap baris naskah di bawah, LIHAT gambar kandidatnya (buka file-nya) lalu pilih SATU yang paling menunjukkan isi kalimat
dan enak dilihat (tidak buram, tidak penuh teks kecil, bukan diagram rumit). Bos ingin foto asli DIPERBANYAK, jadi:
- "tepat"     = foto benda/tempat/orang/era yang PERSIS disebut kalimat.
- "ilustrasi" = foto yang MIRIP/mewakili (jenis benda, suasana, era, wilayah yang sama) tapi bukan yang persis disebut — BOLEH
                dipakai; sistem otomatis menulis disclaimer "Foto ilustrasi, bukan foto asli" di layar.
- 0           = HANYA bila semua kandidat tidak nyambung atau menyesatkan (era/budaya/tempat yang salah total). Label ≤ 5 kata, bahasa {'Inggris' if prof['bahasa'] == 'en' else 'Indonesia'}. Lisensi sudah disaring sistem (aman komersial).
{json.dumps(daftar, ensure_ascii=False, indent=1)}
Baris terakhir persis (JSON satu baris, kunci = kode baris, nilai = {{no, jenis, label}} atau 0):
PILIHAN: {{"short-01": {{"no": 2, "jenis": "tepat", "label": "Magnetron Raytheon 1940-an"}}, "short-03": {{"no": 1, "jenis": "ilustrasi", "label": "Laboratorium tahun 1940-an"}}, "panjang-05": 0}}""", [OUT / slug / "bukti"])
        try:
            raw = json.loads(field(reply, "PILIHAN") or "{}")
        except Exception:
            raw = {}
        for k, v in raw.items():
            no, label = (v.get("no"), v.get("label")) if isinstance(v, dict) else (v, None)
            ilustrasi = isinstance(v, dict) and str(v.get("jenis", "")).lower().startswith("ilus")
            if k in kand and isinstance(no, int) and 1 <= no <= len(kand[k]):
                c = dict(kand[k][no - 1])
                if bk.lisensi_aman(c["lisensi"]) and (folder / c["file"]).is_file():  # cek ulang (pertahanan berlapis)
                    if label:
                        c["label"] = str(label)[:60]
                    c["ilustrasi"] = ilustrasi
                    pilihan[k] = c
        done("dimas", f"Bukti asli: {sum(1 for v in pilihan.values() if v)} dari {len(pilihan)} baris")
    f.write_text(json.dumps(pilihan, ensure_ascii=False, indent=1), encoding="utf-8")
    return pilihan


def visual_baris(x: dict, kunci: str, bukti: dict) -> dict:
    """Visual final satu baris untuk Nadia (bukti tanpa foto terpilih → tokoh)."""
    v = x.get("visual") or "tokoh"
    if v == "bukti" and not bukti.get(kunci):
        v = "tokoh"
    hasil = {"visual": v}
    if v == "bukti":
        b = bukti[kunci]
        hasil.update(foto=f"assets/bukti/{kunci}.jpg", label=(b.get("label") or x.get("label") or "")[:60], ilustrasi=bool(b.get("ilustrasi")))
    if v == "grafik":
        hasil["grafik"] = x.get("grafik")
    if x.get("tekan"):
        hasil["tekan"] = x["tekan"]
    return hasil


# ───────────────────────── 2. suara (tiap tokoh berbeda) ─────────────────────────
def pilih_suara(n: dict, prof: dict) -> dict:
    """Narator = suara khas channel; tokoh lain mendapat suara Gemini yang belum dipakai, sesuai jenisnya."""
    pem = {k: dict(v) for k, v in n["pemeran"].items()}
    narator = prof.get("suara", {}).get("voice") or "Achird"
    pakai = {narator}
    for k, v in pem.items():
        if k == "narator" or v.get("jenis") == "narator":
            v.update(jenis="narator", suara=narator)
            continue
        jenis = v.get("jenis") if v.get("jenis") in SUARA_POOL else "pria"
        pilihan = [s for s in SUARA_POOL[jenis] if s not in pakai] or [s for p_ in SUARA_POOL.values() for s in p_ if s not in pakai]
        v["suara"] = pilihan[0] if pilihan else SUARA_POOL[jenis][0]
        v["jenis"] = {"tua": "pria"}.get(jenis, jenis)  # dialog.py hanya kenal narator/pria/wanita/anak (untuk cadangan Edge)
        pakai.add(v["suara"])
    return pem


def suara(n: dict, prof: dict, out: Path, bagian: tuple[str, ...] = ("panjang", "short")) -> dict[str, Path]:
    working("bayu", f"Suara {' + '.join(bagian)} (tiap tokoh berbeda)")
    pem = pilih_suara(n, prof)
    hasil = {}
    for bag in bagian:
        d = out / bag
        if not (d / "dialog.json").is_file():
            dialog.buat_babak({"baris": [{"siapa": x["siapa"], "teks": x["teks"], "nada": x.get("nada"), "hening": x.get("hening")}
                                         for x in n[bag]["baris"]]}, pem, prof["bahasa"], d, "gemini")
        hasil[bag] = d
    done("bayu", "Suara: " + ", ".join(f"{k} {p.load_json(v / 'dialog.json')['durasi']}s" for k, v in hasil.items())
         + " · " + ", ".join(f"{k}={v['suara']}" for k, v in pem.items()))
    return hasil


# ───────────────────────── 3. film (Animation Studio) ─────────────────────────
SCORE = """// DIBUAT OTOMATIS oleh teater2.py — jangan diubah (format & durasi dari suara)
(function () {
  const node = typeof require !== 'undefined';
  const U = node ? require('./engine/util') : globalThis.U;
  const FPS = 30, STYLE = '__GAYA__';
  const FORMAT = U.pickFormat('__FORMAT__');
  const [W, H] = U.formatSize(FORMAT);
  const SAFE = U.safeArea(W, H), WIDE = W / H > 1.2;
  const DURATION = __DURASI__;
  const SCORE = { FPS, STYLE, FORMAT, W, H, SAFE, WIDE, DURATION, markers: {} };
  if (node) module.exports = SCORE; else globalThis.SCORE = SCORE;
})();
"""
SONG = panggung.SONG_KONON


def skenario_audio(n: dict, bag: str, d: Path) -> dict:
    """Efek suara bertanda di naskah → file pustaka Bayu (ElevenLabs, dipakai ulang) + waktu tepat di kata pemicu;
    musik berganti di baris "balik". Gagal membuat efek → dilewati (video tetap jadi)."""
    dj = p.load_json(d / "dialog.json")
    words, sen = dj["words"], dj["sentences"]
    baris = n[bag]["baris"]
    cues = [c for x in baris for c in (x.get("sfx") or []) if isinstance(c, dict) and c.get("id")
            and efek.layak(c["id"], c.get("prompt", ""))]   # Bos 2026-12-09: hanya efek realistis
    try:
        files, catatan = efek.ensure(cues, log=log) if cues else ({}, [])
        for c in catatan:
            log(f"   efek suara: {c}")
    except Exception as e:
        log(f"   efek suara dilewati ({e})")
        files = {}
    idx = efek.index_layak()
    for c in cues:  # efek gagal dibuat → cari yang paling mirip di pustaka (kata yang sama di id/prompt)
        cid = efek.slug(c["id"])
        if cid in files:
            continue
        kata = set(re.findall(r"[a-z]{3,}", f"{cid} {c.get('prompt', '')}".lower()))
        skor = sorted(((len(kata & set(re.findall(r"[a-z]{3,}", f"{k} {v.get('prompt', '')}".lower()))), k) for k, v in idx.items()
                       if (efek.SFX_DIR / v["file"]).is_file()), reverse=True)
        if skor and skor[0][0] >= 1:
            files[cid] = efek.SFX_DIR / idx[skor[0][1]]["file"]
            log(f"   efek suara: {cid} → pakai '{skor[0][1]}' dari pustaka")
    adegan = []
    for i, x in enumerate(baris):
        daftar = [c for c in (x.get("sfx") or []) if isinstance(c, dict) and efek.slug(c.get("id", "")) in files
                  and efek.layak(c.get("id", ""), c.get("prompt", "")) and efek.layak(files[efek.slug(c["id"])].stem)]
        sfx_ = []
        for k, c in enumerate(daftar):
            w = efek.waktu_bunyi({"kalimat": [i + 1]}, words, sen, c.get("kata"), k, len(daftar))
            f_ = files[efek.slug(c["id"])]
            sfx_.append({"file": f_.name, "t": w["rel"], "volume": efek.VOLUME_LATAR if c.get("jenis") == "latar" else efek.VOLUME_MAKS,
                         "geser": 0.0 if c.get("jenis") == "latar" else round(1 / 30 - panggung.puncak(f_), 3)})
        adegan.append({"baris": i + 1, "sfx": sfx_})
    sk = {"musik": n.get("musik", "misterius"), "adegan": adegan}
    b = n[bag].get("balik")
    if isinstance(b, int) and 1 <= b <= len(sen) and n.get("musik_balik"):
        sk["balik"] = {"t": sen[b - 1]["start"], "musik": n["musik_balik"]}
    return sk


def pasang_bukti(proj: Path, bukti: dict, folder: Path, bag: str | None = None) -> None:
    (proj / "assets/bukti").mkdir(parents=True, exist_ok=True)
    for k, b in bukti.items():
        if b and (bag is None or k.startswith(bag)) and (folder / b["file"]).is_file():
            shutil.copy(folder / b["file"], proj / "assets/bukti" / f"{k}.jpg")


def proyek(slug: str, fmt: str, gaya: str, dialog_dir: Path | None, musik: str, durasi: float | None = None, sk: dict | None = None) -> Path:
    """Siapkan proyek Animation Studio (engine + kit + suara campuran + voice.json). Dipakai ulang bila film.js sudah ada."""
    proj = studio.STUDIO_DIR / slug
    if not (proj / "score.js").is_file():
        r = subprocess.run(["node", str(studio.SKILL / "scripts/new-project.js"), str(proj), "--format", fmt],
                           capture_output=True, text=True, timeout=120)
        if not (proj / "score.js").is_file():
            raise p.StageError("gagal menyiapkan proyek film: " + (r.stderr or r.stdout)[-400:])
        (proj / "film.js").write_text("// Nadia menulis film di sini\n", encoding="utf-8")
    studio.pasang_kit(proj)
    (proj / "assets").mkdir(exist_ok=True)
    (proj / "out").mkdir(exist_ok=True)
    if dialog_dir is not None:
        dur = panggung.campur_audio(sk or {"musik": musik, "adegan": []}, dialog_dir, proj / "assets/suara.wav") + 0.4
        shutil.copy(dialog_dir / "voice.json", proj / "out/voice.json")
        (proj / "song.js").write_text(SONG, encoding="utf-8")
    else:
        dur = durasi or 1.0
        (proj / "song.js").write_text("// tanpa suara (thumbnail)\nconsole.log('tanpa suara');\n", encoding="utf-8")
    (proj / "score.js").write_text(SCORE.replace("__GAYA__", gaya).replace("__FORMAT__", fmt).replace("__DURASI__", f"{dur:.2f}"),
                                   encoding="utf-8")
    return proj


KAMERA = {  # (sudut, gerak) — dipilih per nada baris, tidak pernah sama dengan baris sebelumnya
    "cepat": [("close-up wajah", "zoom cepat masuk (punch-in) lalu tahan"), ("sudut rendah (low angle)", "dorong masuk sambil naik"),
              ("detail benda (extreme close-up)", "zoom cepat lalu geser ke tokoh"), ("lebar", "whip dari samping lalu mendarat")],
    "santai": [("lebar (establishing)", "geser pelan ke samping (pan)"), ("sedang setinggi dada", "dorong pelan masuk"),
               ("dari belakang bahu (over-shoulder)", "geser pelan mengikuti pandangan"), ("dari atas (high angle)", "tarik pelan mundur")],
    "pelan": [("close-up ekstrem wajah/benda", "dorong sangat pelan masuk"), ("lebar dengan tokoh kecil", "tarik pelan mundur"),
              ("profil samping", "geser pelan sejajar tokoh")],
    "tegang": [("miring (dutch angle)", "goyang tangan + guncang ringan"), ("sudut rendah (low angle)", "dorong cepat masuk"),
               ("close-up mata/tangan", "zoom pelan menegangkan"), ("dari atas (high angle)", "turun cepat ke tokoh")],
}


def rencana_kamera(baris: list[dict]) -> list[dict]:
    """Sudut & gerak kamera per baris: bervariasi menurut nada, tidak ada dua baris berurutan dengan sudut sama."""
    hasil, lalu = [], ""
    for i, x in enumerate(baris):
        daftar = KAMERA.get(x.get("nada") or "santai", KAMERA["santai"])
        if i == 0:
            daftar = KAMERA["cepat"]  # hook: langsung dekat & bergerak
        pilih = next((k for j in range(len(daftar)) if (k := daftar[(i + j) % len(daftar)])[0] != lalu), daftar[i % len(daftar)])
        if x.get("visual") == "bukti":
            pilih = ("foto memenuhi layar", "Ken Burns: dorong pelan + geser")
        lalu = pilih[0]
        hasil.append({"sudut": pilih[0], "gerak": pilih[1]})
    return hasil


def garis_waktu(n: dict, bag: str, d: Path, bukti: dict | None = None) -> list[dict]:
    sen = p.load_json(d / "dialog.json")["sentences"]
    kam = rencana_kamera(n[bag]["baris"])
    return [{"baris": i + 1, "mulai": s["start"], "selesai": s["end"], "siapa": x["siapa"], "teks": x["teks"], "gambar": x.get("gambar", ""),
             "kamera": kam[i], **visual_baris(x, f"{bag}-{i + 1:02d}", bukti or {}), **({"bab": x["bab"]} if x.get("bab") else {})}
            for i, (x, s) in enumerate(zip(n[bag]["baris"], sen))]


ATURAN_FILM_V3 = """KONSEP v3 — DUA LAPISAN (wajib, temuan uji Bos 2026-11-21: subtitle, foto & tulisan ikut kasar/kertas):
- `draw(ctx, t)` = dunia animasi bergaya channel (tokoh, latar, benda, gerak grafik non-teks). Efek gaya (pixel/kertas/butiran)
  HANYA mengenai lapisan ini.
- `overlay(ctx, t)` (opsi Studio.film, digambar SESUDAH efek gaya) = semua yang harus MULUS & TAJAM: subtitle, HOOK_TEKS,
  label bukti, angka/teks grafik, dan FOTO ASLI. JANGAN beri foto tekstur/pixel/kertas.
Tiap baris punya "visual":
- "tokoh": adegan animasi seperti biasa (tokoh, dialog + gerak bibir, ekspresi) di `draw`.
- "bukti": di `overlay`, FOTO ASLI `foto` (Studio.loadImage di init) lewat
  `Stick.fotoArsip(ctx, img, lt, {dur, bingkai, label, ilustrasi, bahasa})` (label & disclaimer ilustrasi DIGAMBAR OTOMATIS) —
  memenuhi layar (atau `bingkai:true` = foto berbingkai coretan di tengah dunia kartun), Ken Burns + getar film halus.
  `label` (bila ada) di pojok atas: teks kecil-sedang di kapsul gelap transparan. Tanpa label → tanpa teks keterangan.
- "grafik": motion graphic sesuai `grafik.jenis` (angka = `Stick.hitung` lalu diam; tunjuk benda = `Stick.panah`/`lingkari`; peta = Data.map + Data.pin/Data.route lokasi
  `grafik.isi`; garis_waktu = titik tahun muncul berurutan; label = kartu teks + panah). Bentuk/latar boleh di `draw`, TEKS &
  ANGKA di `overlay`.
- Peralihan antarjenis visual: kamera berjalan/menoleh ke visual berikutnya (atau sapuan cepat saat pindah ruang); visual berganti paling lama tiap 5 detik.
SUBTITLE (di `overlay`): WAJIB `Stick.caption(ctx, t, VO, {tekan: <kata tekan baris aktif>, foto: <baris aktif bukti?>})` —
jangan menulis kode subtitle sendiri (ukuran, potongan 3 kata, zona aman & latar gelap di atas foto sudah tertanam). Kamera
"punch-in" kecil (zoom 6% selama 0.4 dtk) saat kata `tekan` diucapkan.
HOOK (di `overlay`): `Stick.hook(ctx, t, HOOK_TEKS)`. Bingkai pertama (t=0) sudah berisi hook + adegan — tidak pernah kosong.
AKTING: emosi berubah lewat `Stick.reaksi` + `Stick.keadaan`; benturan = `Stick.dentum` + `Stick.guncang(lt, t0, 'sedang')`.
Tidak boleh ada adegan diam > 5 detik (pemeriksa otomatis akan menolak).
KERAJINAN GERAK (panduan HyperFrames — wajib):
- SUARA ADALAH JAM: tiap elemen MUNCUL TEPAT di kata yang menyebutnya (waktu kata dari `VO.lines[i].words[j].t`); adegan
  sudah lengkap saat kalimatnya selesai; narasi tidak pernah menunggu gambar. Di t=0 hanya yang sedang diucapkan yang tampil.
- MENDARAT LALU DIAM: elemen yang sudah sampai berhenti; hanya yang memang berubah yang bergerak. Teks, angka & label TIDAK
  memantul/berputar/blur saat masuk (cukup naik + muncul, 0.4 dtk, easeOut). Pantulan/elastic HANYA untuk tokoh & benda.
- TUMPANG-TINDIH, BUKAN ANTRE: elemen berikutnya mulai sebelum yang sebelumnya selesai (jarak ± 0.09 dtk, gerak 0.5 dtk; teks
  per kata ± 0.1 dtk). Kecepatan: cepat 0.2 dtk (energi), sedang 0.4 dtk (penjelasan), lambat 0.6 dtk (haru).
- KEPADATAN tiap adegan: 1 elemen fokus besar (baris `fokus`), ≥ 2 elemen pendukung yang muncul di kata masing-masing,
  komposisi 60/40 (fokus tidak sendirian di tengah ruang kosong), ≥ 3 lapisan kedalaman (jauh lambat, depan cepat).
- Baris `napas`: satu-satunya adegan tenang (kamera pelan, tahan lebih lama). Baris lain terus berkembang.
- KAMERA SEPERTI KAMERAMEN (Bos 2026-11-22, acuan Short viral — WAJIB, menggantikan gaya potong/whip per baris):
  * Bagi cerita menjadi 2–4 RUANG (dunia utuh yang lebar, mis. pantai, istana laut, kampung). Di dalam satu ruang TIDAK ADA
    potongan: gambar seluruh ruang di satu dunia besar (tokoh & benda di posisi tetap), lalu KAMERA BERJALAN dengan
    `const cam = Stick.jalurKamera(t, JALUR, {goyang: 5})` lalu `Stick.kamera(ctx, cam, kedalaman)` per lapisan.
    JALUR = titik tujuan kamera; tiap baris naskah punya titik tujuan (kolom `kamera` di GARIS WAKTU = framing yang dituju:
    dekat ke wajah, turun ke benda yang disebut, menoleh ke tokoh lain, mundur lebar). `t` titik = VO.lines[i].t, `gerak` 0.4–0.8 dtk.
    Kamera tidak pernah diam & tidak pernah meloncat: berjalan, mendekat, menjauh, menoleh — seperti orang memegang kamera.
  * Pindah RUANG (2–3× per Short): sapuan kamera cepat yang menyambung (`tr: 'whip'` di Stick.adegan dengan blur gerak),
    BUKAN potong. Dalam ruang yang sama jangan pakai SHOTS terpisah per baris.
  * Gambar foto asli ("bukti") boleh tampil sebagai bingkai foto di dalam dunia (kamera berjalan ke bingkai itu) atau memenuhi
    layar di `overlay` dengan Ken Burns.
- ISYARAT SUARA (Bos 2026-12-09: REALISTIS & PELAN) — WAJIB tulis juga `__REL__/isyarat.json`: daftar
  `[{"t": detik, "sfx": "<id pustaka>", "kuat": 0.15–0.3}]` HANYA untuk: (1) kamera pindah ruang / menoleh cepat (whoosh-transisi,
  whoosh-cepat-1..4, swish-cepat-1..3) dan (2) suara BENDA atau TEMPAT nyata yang terlihat (tutup keramik, langkah-kaki, pintu,
  air, angin, api, kertas, kayu) — waktu PERSIS saat terjadi. DILARANG bunyi kartun/komedi & bunyi emosi (boing, peluit, pop,
  ding, kilau, buzzer, desah, tawa, kaget, detak jantung, dentum dramatis) — tidak tersedia di pustaka di bawah. Short ± 10–18
  isyarat, video panjang ± 18–30. Pilih id HANYA dari pustaka ini (nama file tanpa .mp3):
  __PUSTAKA_ID__
- CAPTION (Bos 2026-11-24): `Stick.caption` otomatis — narator = subtitle KECIL di bawah (seperti video panjang); kalimat tokoh =
  BALON DIALOG di atas kepala tokoh yang bicara. Syaratnya: tokoh yang bicara WAJIB digambar dengan `bicara: Stick.mulut(VO, t, '<id
  pemeran>')` (id persis seperti di naskah) dan TERLIHAT di layar saat kalimatnya; sisakan ruang ± 200 px di atas kepalanya (kamera
  jangan memotong kepala pembicara). Efek gaya/grading tidak pernah mengenai teks.
- Acak WAJIB ber-seed (Stick.rng / U.mulberry32) — render ulang harus identik."""


def tugas_film(prof: dict, proj: Path, n: dict, bag: str, d: Path, rujukan: Path | None, galat: str = "", bukti: dict | None = None) -> str:
    gaya = gaya_studio(prof)
    rel = f"catatan/studio/{proj.name}"
    lebar = bag == "panjang"
    return ask("nadia", f"""TUGAS PRODUKSI — FILM {'VIDEO PANJANG 16:9' if lebar else 'SHORT 9:16'} ({'PERBAIKAN' if galat else 'baru'}) — {prof['nama']}
Skill `animation-studio` (SKILL.md + references/engine-api.md, custom-characters.md, visual-style.md){' + pustaka `kit/KONON.md` (latar & pemeran cat air Konon, boleh dipakai)' if gaya == 'watercolor' else ' + kit `kit/STICK.md` (tokoh stick figure, kamera, whip — WAJIB)' if gaya == 'kartun' else ''}.
Proyek SUDAH disiapkan di `{rel}/` — tulis HANYA `{rel}/film.js` dan `{rel}/isyarat.json` (score.js & song.js dibuat pipeline, JANGAN diubah; engine/ jangan disentuh).
Gaya: **{gaya}**, format **{'16:9' if lebar else '9:16'}**. {ARAHAN_GAYA.get(gaya, '')}
{ARAHAN_25D.replace('__REL__', rel) if gaya_animasi(prof) == '25d' else ''}
{MEREK.get(atur(prof).get('gaya', ''), '')}
Suara & musik sudah jadi (`assets/suara.wav`).
Suara: `const VO = await Studio.loadJSON('out/voice.json')` di init; subtitle `Subs.fromVoice(VO)` + `Subs.draw` (gaya 'karaoke', di `overlay`, area aman
bawah); gerak bibir `Subs.mouth(VO, t, '<id tokoh>')` (lines[].who = id tokoh). WAKTU ADEGAN WAJIB dari `VO.lines[i].t / .end`
(baris ke-i), bukan detik yang ditulis tangan — film ini dipakai ulang untuk versi bahasa lain.
PEMERAN: {json.dumps(n['pemeran'], ensure_ascii=False)}
BENDA/MAKHLUK KHUSUS (wajib digambar, konsisten): {json.dumps(n.get('aset_khusus', []), ensure_ascii=False)}
LATAR: {json.dumps(n.get('latar', []), ensure_ascii=False)}
{ATURAN_FILM_V3.replace('__REL__', rel).replace('__PUSTAKA_ID__', ', '.join(sorted(efek.index_layak().keys()))[:7000])}
HOOK_TEKS: "{n[bag].get('hook_teks') or ''}"
GARIS WAKTU (satu adegan/potongan per baris; tampilkan PERSIS "gambar"-nya sesuai "visual"):
{json.dumps(garis_waktu(n, bag, d, bukti), ensure_ascii=False, indent=0)}
ATURAN VISUAL (contoh acuan: Short "Kenapa gajah nggak pernah kabur?" — sederhana, jelas, tiap kalimat tergambar):
- Yang diucapkan = yang terlihat. Subjek kalimat BESAR & jelas di tengah (close-up saat detail penting), latar sederhana, tidak ramai.
- Satu tokoh utama & latar utama konsisten (warna, baju, bentuk sama di semua adegan). Tokoh berbeda harus mudah dibedakan.
- Gerak hidup: tokoh bereaksi (ekspresi, gestur); sudut & gerak kamera tiap baris ikuti kolom `kamera` (lihat KAMERA & TRANSISI).
- Teks layar: subtitle karaoke + HOOK_TEKS di awal + label bukti/grafik (+ judul bab singkat bila ada "bab"). Tidak ada area kosong/hitam besar.
{('RUJUKAN: film video panjang cerita yang sama ada di `catatan/studio/' + rujukan.name + '/film.js` — PAKAI ULANG fungsi tokoh, benda, dan latarnya (salin) supaya Short dan video panjang terlihat satu dunia; tata ulang untuk 9:16.') if rujukan else ''}
{('GALAT/TEMUAN YANG HARUS DIPERBAIKI:' + chr(10) + galat) if galat else ''}
Baris terakhir persis:
FILM: {rel} | ADEGAN: <jumlah> | CATATAN: <ringkas>""", [studio.SKILL, TEAM / "sekar/catatan"])


def render_film(proj: Path, fmt: str) -> tuple[Path | None, str]:
    for langkah in (["song.js"], ["engine/render.js", "video", "2", "--format", fmt], ["engine/render.js", "mux", "--format", fmt]):
        r = studio.node(proj, *langkah)
        if r.returncode != 0:
            return None, f"`node {' '.join(langkah)}` gagal:\n{(r.stderr or r.stdout)[-2000:]}"
    mp4s = sorted((proj / "out").glob("*.mp4"), key=lambda f: f.stat().st_mtime)
    return (mp4s[-1] if mp4s else None), ("" if mp4s else "mux selesai tapi video tidak ditemukan")


def catatan_qc(video: Path, simpan: Path) -> list[str]:
    """Pemeriksaan LONGGAR (tidak memicu render ulang — keputusan Bos 2026-11-21): bagian sepi 3–5 dtk & bingkai pertama gelap
    dicatat di <produksi>/catatan-qc.json untuk bahan perbaikan mingguan Tari & Bos."""
    cat = []
    try:
        r = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(video), "-vf", "freezedetect=n=0.002:d=3", "-map", "0:v", "-f", "null", "-"],
                           capture_output=True, text=True, timeout=900)
        sepi = [float(x.split("freeze_start: ")[1].split()[0]) for x in r.stderr.splitlines() if "freeze_start" in x]
        if sepi:
            cat.append("bagian sepi 3–5 dtk di detik " + ", ".join(f"{m:.1f}" for m in sepi[:6]))
        r = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(video), "-frames:v", "1", "-vf", "signalstats,metadata=print", "-f", "null", "-"],
                           capture_output=True, text=True, timeout=120)
        yavg = [float(x.split("YAVG=")[1]) for x in r.stderr.splitlines() if "YAVG=" in x]
        if yavg and yavg[0] < 25:
            cat.append("bingkai pertama gelap/kosong (thumbnail Short bisa buruk)")
    except Exception as e:
        cat.append(f"pemeriksaan catatan dilewati ({e})")
    try:
        lama = json.loads(simpan.read_text(encoding="utf-8")) if simpan.is_file() else {}
        lama[video.name] = cat
        simpan.write_text(json.dumps(lama, ensure_ascii=False, indent=1), encoding="utf-8")
    except Exception:
        pass
    return cat


def cek_video(video: Path) -> list[str]:
    """Pemeriksa otomatis Laras (v3) — HANYA yang FATAL: adegan diam > 5 dtk."""
    masalah = []
    try:
        r = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(video), "-vf", "freezedetect=n=0.002:d=5", "-map", "0:v", "-f", "null", "-"],
                           capture_output=True, text=True, timeout=900)
        mulai = [float(x.split("freeze_start: ")[1].split()[0]) for x in r.stderr.splitlines() if "freeze_start" in x]
        if mulai:
            masalah.append("adegan diam > 5 detik mulai di detik " + ", ".join(f"{m:.1f}" for m in mulai[:5]))
    except Exception as e:
        log(f"   cek gerak dilewati ({e})")
    return masalah


def rapikan_suara(video: Path) -> None:
    """Pastikan kekerasan suara akhir ≈ -14 LUFS (standar YouTube); diperbaiki langsung tanpa render ulang gambar."""
    try:
        r = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(video), "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True, timeout=600)
        nilai = [float(x.split("I:")[1].split("LUFS")[0]) for x in r.stderr.splitlines() if " I:" in x and "LUFS" in x]
        if nilai and abs(nilai[-1] + 14) > 1.5:
            tmp = video.with_suffix(".lufs.mp4")
            subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(video), "-c:v", "copy", "-af",
                            "loudnorm=I=-14:TP=-1.5", "-c:a", "aac", "-b:a", "192k", str(tmp)], check=True, timeout=600)
            tmp.replace(video)
            log(f"   suara dirapikan: {nilai[-1]:.1f} → -14 LUFS")
    except Exception as e:
        log(f"   cek kekerasan suara dilewati ({e})")


def pasang_isyarat(proj: Path, n: dict, bag: str, d: Path) -> int:
    """isyarat.json tulisan Nadia (waktu tiap benda/gerak di film) → efek pustaka Bayu → suara.wav dicampur ulang."""
    f = proj / "isyarat.json"
    if not f.is_file():
        return 0
    try:
        mentah = json.loads(f.read_text(encoding="utf-8"))
    except Exception as e:
        log(f"   isyarat suara tidak terbaca ({e}) — dilewati")
        return 0
    idx = efek.index_layak()   # Bos 2026-12-09: hanya efek realistis
    ada = {k: efek.SFX_DIR / v["file"] for k, v in idx.items() if (efek.SFX_DIR / v["file"]).is_file()}
    for w in efek.SFX_DIR.glob("whoosh-cepat-*.mp3"):
        ada.setdefault(w.stem, w)
    isyarat = []
    for x in mentah if isinstance(mentah, list) else []:
        sid = efek.slug(str(x.get("sfx", "")))
        if not efek.layak(sid):
            continue
        file = ada.get(sid)
        if not file:  # id salah tulis → kata yang paling mirip
            kata = set(re.findall(r"[a-z]{3,}", sid))
            skor = sorted(((len(kata & set(k.split("-"))), k) for k in ada), reverse=True)
            file = ada[skor[0][1]] if skor and skor[0][0] else None
        try:
            t = float(x.get("t"))
        except Exception:
            continue
        if file:
            isyarat.append({"file": file.name, "t": t, "volume": max(0.08, min(efek.VOLUME_MAKS, float(x.get("kuat", 0.25)) * 0.6)),
                            "geser": round(-panggung.puncak(file), 3) if "whoosh" in file.name else 0.0})
    sk = skenario_audio(n, bag, d)
    sk["isyarat"] = sorted(isyarat, key=lambda i: i["t"])[:40]
    panggung.campur_audio(sk, d, proj / "assets/suara.wav")
    return len(sk["isyarat"])


def uji_cepat(proj: Path, fmt: str, dur: float) -> tuple[bool, str]:
    """Render 6 bingkai contoh (± 20 dtk) sebelum render penuh: galat kode ketahuan cepat & murah (Bos: maksimalkan tidak gagal)."""
    titik = [0.1] + [round(dur * f, 2) for f in (0.2, 0.4, 0.6, 0.8)] + [round(max(0.2, dur - 0.3), 2)]
    r = studio.node(proj, "engine/render.js", "stills", *[str(x) for x in titik], "--format", fmt)
    return r.returncode == 0, (r.stderr or r.stdout)[-1500:]


MODE_FILM = "kode"   # "panggung" = Nadia menulis skenario.json, mesin kit/panggung.js menggambar (konsep Bos 2026-11-22)


def film_panggung(prof: dict, slug: str, n: dict, bag: str, d: Path, keluar: Path, bukti: dict | None, folder_bukti: Path | None) -> Path:
    import panggung_film as pf
    fmt = "16:9" if bag == "panjang" else "9:16"
    proj = proyek(f"{slug}-{bag}", fmt, gaya_studio(prof), d, n.get("musik", "misterius"), sk=skenario_audio(n, bag, d))
    if bukti and folder_bukti:
        pasang_bukti(proj, bukti, folder_bukti, bag)
    (proj / "film.js").write_text(pf.FILM_JS, encoding="utf-8")
    data = pf.data_film(n, bag, bukti or {}, visual_baris)
    (proj / "data.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    rel = f"catatan/studio/{proj.name}"
    garis = garis_waktu(n, bag, d, bukti)
    working("nadia", f"Menulis skenario film {bag} ({fmt}) dari pustaka panggung")
    galat = ""
    for putaran in range(4):
        if not (proj / "skenario.json").is_file() or galat:
            ask("nadia", pf.perintah_skenario(prof, rel, n, bag, garis, galat), [studio.SKILL, TEAM / "sekar/catatan"])
        galat = "; ".join(pf.periksa_skenario(proj, n, bag))
        if galat:
            log(f"   skenario {bag}: {galat[:300]}")
            continue
        studio.pasang_kit(proj)   # khusus.js (bila ada) ikut dimuat
        voice = p.load_json(d / "voice.json")
        isy = pf.isyarat_dari_skenario(p.load_json(proj / "skenario.json"), voice, data)
        (proj / "isyarat.json").write_text(json.dumps(isy, ensure_ascii=False), encoding="utf-8")
        try:
            jml = pasang_isyarat(proj, n, bag, d)
            log(f"   isyarat suara otomatis: {jml} efek dari skenario")
        except Exception as e:
            log(f"   isyarat suara dilewati ({str(e)[:120]})")
        ok, keluaran = uji_cepat(proj, fmt, float(p.load_json(d / "dialog.json").get("durasi") or 30))
        if not ok:
            galat = "Uji cepat bingkai contoh gagal (perbaiki skenario.json / khusus.js):" + chr(10) + keluaran
            log(f"   skenario {bag}: uji cepat gagal")
            continue
        mp4, galat = render_film(proj, fmt)
        if mp4:
            shutil.copy(mp4, keluar)
            rapikan_suara(keluar)
            pf.simpan_ke_pustaka(proj, log)
            catatan_qc(keluar, keluar.parent / "catatan-qc.json")
            done("nadia", f"Film {bag} selesai (mode panggung)")
            return keluar
        log(f"   film panggung {bag}: render gagal {galat[:200]}")
    raise p.StageError(f"film panggung {bag} gagal: {galat[:300]}")


def film(prof: dict, slug: str, n: dict, bag: str, d: Path, keluar: Path, rujukan: Path | None = None, bukti: dict | None = None,
         folder_bukti: Path | None = None) -> Path:
    if keluar.is_file():
        return keluar
    if MODE_FILM == "panggung" or (atur(prof).get("mode_film") == "panggung"):
        return film_panggung(prof, slug, n, bag, d, keluar, bukti, folder_bukti)
    fmt = "16:9" if bag == "panjang" else "9:16"
    proj = proyek(f"{slug}-{bag}", fmt, gaya_studio(prof), d, n.get("musik", "misterius"), sk=skenario_audio(n, bag, d))
    if bukti and folder_bukti:
        pasang_bukti(proj, bukti, folder_bukti, bag)
    tiga = gaya_animasi(prof) == "25d"
    if tiga:
        studio.pasang_3d(proj)
    working("nadia", f"Menggambar film {bag} ({'2.5D' if tiga else gaya_studio(prof)}, {fmt})")
    galat = ""
    if "Nadia menulis film di sini" in (proj / "film.js").read_text(encoding="utf-8"):
        tugas_film(prof, proj, n, bag, d, rujukan, bukti=bukti)
    for putaran in range(3):
        try:
            jml = pasang_isyarat(proj, n, bag, d)
            if jml:
                log(f"   isyarat suara: {jml} efek dipasang sesuai gerak film")
        except Exception as e:
            log(f"   isyarat suara dilewati ({str(e)[:120]})")
        err = studio.periksa_kode(proj)
        if tiga and not err:   # 2.5D: model Sculta → glTF dulu; galat bahasa model kembali ke Nadia (maks 2×)
            for coba in range(2):
                gm = studio.kompilasi_model(proj)
                if not gm:
                    break
                log(f"   film {bag}: model 3D gagal dikompilasi — Nadia memperbaiki")
                tugas_film(prof, proj, n, bag, d, rujukan, "Model 3D (Forma-Pipe) gagal dikompilasi:" + chr(10) + gm, bukti)
            else:
                gm = studio.kompilasi_model(proj)
            if gm:
                err = ["model 3D: " + gm[:400]]
        if not err:  # uji cepat bingkai contoh → perbaiki dulu (maks 3×) sebelum render penuh yang lama
            try:
                dur_ = float(p.load_json(d / "dialog.json").get("durasi") or 30)
            except Exception:
                dur_ = 30.0
            for cepat in range(3):
                ok, keluaran = uji_cepat(proj, fmt, dur_)
                if ok:
                    break
                log(f"   film {bag}: uji cepat bingkai contoh gagal ({cepat + 1}) — Nadia memperbaiki sebelum render penuh")
                tugas_film(prof, proj, n, bag, d, rujukan, "Uji cepat (render bingkai contoh) gagal:" + chr(10) + keluaran, bukti)
                err = studio.periksa_kode(proj)
                if err:
                    break
        mp4, galat = (None, "Pemeriksaan keamanan kode: " + "; ".join(err)) if err else render_film(proj, fmt)
        if mp4:
            diam = cek_video(mp4)
            if diam and putaran < 1:  # FATAL saja (diam > 5 dtk) → kembali ke Nadia MAKS 1× (Bos: QC jangan boros render)
                galat = "Pemeriksa otomatis: " + "; ".join(diam) + ". Tambahkan gerak/ganti sudut di bagian itu."
                log(f"   film {bag}: {galat}")
                tugas_film(prof, proj, n, bag, d, rujukan, galat, bukti)
                continue
            shutil.copy(mp4, keluar)
            rapikan_suara(keluar)
            cat = catatan_qc(keluar, keluar.parent / "catatan-qc.json") + diam
            if (keluar.parent / "mode-aman.json").is_file():  # bahan perbandingan Tari: mode aman vs kamera berjalan
                cat.append("mode aman (kamera versi lama, gagal 2× dengan kamera berjalan)")
                try:
                    q = keluar.parent / "catatan-qc.json"
                    lama = json.loads(q.read_text(encoding="utf-8")) if q.is_file() else {}
                    lama[keluar.name] = list(dict.fromkeys((lama.get(keluar.name) or []) + [cat[-1]]))
                    q.write_text(json.dumps(lama, ensure_ascii=False, indent=1), encoding="utf-8")
                except Exception:
                    pass
            done("nadia", f"Film {bag} selesai" + (f" (catatan QC, tidak dirender ulang: {'; '.join(cat)})" if cat else ""))
            return keluar
        log(f"   film {bag} putaran {putaran + 1}: {galat[:300]}")
        if putaran == 1:  # sudah 2× gagal → MODE AMAN: tulis ulang dengan cara sederhana yang terbukti jalan
            try:
                (keluar.parent / "mode-aman.json").write_text(json.dumps({"waktu": dt.datetime.now().isoformat(timespec="seconds"),
                                                                           "bagian": bag, "galat": galat[:300]}, ensure_ascii=False))
                say("raka", f"Bos, film {prof['nama']} gagal 2× dengan kamera berjalan — dibuat ulang dengan **mode aman** "
                            "(potongan biasa, gaya kamera versi lama). Video tetap jadi & tayang sesuai jadwal.")
            except Exception:
                pass
            galat += (chr(10) * 2 + "MODE AMAN (sudah 2× gagal): TULIS ULANG film.js dengan cara paling sederhana & terbukti: SHOTS per baris "
                      "lewat Stick.adegan (tr 'whip'), kamera `Stick.goyang` + dorong pelan, TANPA kode rumit. Muat semua gambar di "
                      "init dan cek `img && img.width` sebelum drawImage. Yang penting video jadi; isyarat.json tetap ditulis.")
        if putaran < 2:
            tugas_film(prof, proj, n, bag, d, rujukan, galat, bukti)
    raise p.StageError(f"film {bag} gagal dirender: {galat[:300]}")


# ───────────────────────── 4. thumbnail (digambar khusus) ─────────────────────────
def thumbnail(prof: dict, slug: str, n: dict, k: dict, out: Path, proj_panjang: Path, bukti: dict | None = None,
              folder_bukti: Path | None = None) -> Path | None:
    f = out / "thumbnail.jpg"
    if f.is_file():
        return f
    try:
        proj = proyek(f"{slug}-thumb", "16:9", gaya_studio(prof), None, "", 6.0)
        rel = f"catatan/studio/{proj.name}"
        foto = []
        if bukti and folder_bukti:
            pasang_bukti(proj, bukti, folder_bukti, "panjang")
            foto = [f"assets/bukti/{x}.jpg" for x, v in bukti.items() if v and x.startswith("panjang")]
        working("nadia", "Menggambar thumbnail video panjang")
        if "Nadia menulis film di sini" in (proj / "film.js").read_text(encoding="utf-8"):
            ask("nadia", f"""TUGAS PRODUKSI — THUMBNAIL VIDEO PANJANG 1280×720 — {prof['nama']}
Skill `animation-studio`. Tulis HANYA `{rel}/film.js`: SATU gambar diam (sama di semua t), gaya {gaya_studio(prof)}, format 16:9.
Pakai ulang tokoh/benda/latar dari film video panjang `catatan/studio/{proj_panjang.name}/film.js` (salin fungsinya).
Brief Yoga (skill yt-package): {json.dumps(k.get('brief_thumbnail') or {}, ensure_ascii=False)}
Teks thumbnail (WAJIB, persis): "{k.get('teks_thumbnail') or ''}" — huruf sangat tebal, besar (± 1/5 tinggi gambar), warna terang
dengan garis tepi gelap tebal, maks 2 baris, di sisi yang kosong. Judul video (jangan diulang di gambar): "{k.get('judul_panjang')}".
Komposisi: WAJAH tokoh utama BESAR dengan ekspresi kuat (kaget/takut/penasaran) di satu sisi, benda kunci besar & jelas, latar
kontras sederhana, satu penanda (panah/lingkaran merah) ke bagian penting. Harus tetap terbaca di ukuran kecil HP (± 170 px).
Ciri channel: {'cat air hangat Konon' if gaya_studio(prof) == 'watercolor' else 'kartun hangat — tokoh stick figure dari kit/stick.js (Stick.tokoh) dengan ekspresi BESAR, garis tinta tebal; teks di overlay agar tajam'}.
{MEREK.get(atur(prof).get('gaya', ''), '')}
{('KONSEP v3: pilih SATU foto asli paling kuat dari ' + json.dumps(foto) + ' sebagai latar/separuh gambar (beri tekstur agar menyatu), tokoh kita di depan dengan ekspresi kuat, + teks besar. Foto asli + tokoh + 2–4 kata.') if foto else ''}
Baris terakhir persis:
THUMBNAIL: {rel}""", [studio.SKILL])
        r = studio.node(proj, "engine/render.js", "stills", "2.0", "--format", "16:9")  # detik 2: bebas efek gelap awal/akhir
        png = sorted((proj / "out/stills").glob("*.png"))
        if r.returncode != 0 or not png:
            raise RuntimeError((r.stderr or r.stdout)[-400:])
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(png[-1]), "-vf", "scale=1280:720",
                        "-q:v", "2", str(f)], check=True)
        done("nadia", "Thumbnail selesai")
        return f
    except Exception as e:
        log(f"   thumbnail khusus gagal ({e}) — memakai bingkai video + teks")
        try:  # cadangan tanpa PIL: bingkai detik ke-3 + teks ffmpeg
            teks = (k.get("teks_thumbnail") or "").upper().replace("'", "").replace(":", "")
            fon = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
            subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", "3", "-i", str(out / "panjang.mp4"), "-frames:v", "1",
                            "-vf", f"scale=1280:720,drawtext=fontfile={fon}:text='{teks}':fontsize=110:fontcolor=#FFE14D:borderw=10:"
                                   "bordercolor=#1B1A22:x=(w-text_w)/2:y=h-text_h-60", str(f)], check=True)
            return f
        except Exception as e2:
            log(f"   thumbnail cadangan gagal: {e2}")
            return None


# ───────────────────────── 5. kemasan (Yoga) ─────────────────────────
def kemas(prof: dict, slug: str, n: dict, naskah_rel: str, panjang: bool = True) -> dict:
    """Yoga (yt-package + yt-seo): judul video panjang & Short, teks + brief thumbnail, deskripsi, tag."""
    t1.KEMAS_DIR.mkdir(parents=True, exist_ok=True)
    f = t1.KEMAS_DIR / f"{slug}.json"
    en = prof["bahasa"] == "en"
    temuan = ""
    for putaran in range(2):
        if not f.is_file() or temuan:
            working("yoga", f"Kemasan judul & thumbnail {prof['nama']}")
            ask("yoga", f"""TUGAS PRODUKSI — KEMASAN ({'REVISI' if temuan else 'baru'}) — {prof['nama']} ({p.TODAY}), bahasa {'Inggris' if en else 'Indonesia'}
Skill `yt-package` + `yt-seo`. Baca naskah `{naskah_rel}` (bagian "{'panjang' if panjang else 'short'}" — video ini {'video panjang' if panjang else 'Short'} yang berdiri sendiri).
Bila video ini Short, isi "judul_panjang" sama dengan "judul_short". Deskripsi mengajak mengikuti channel, BUKAN menonton video lain.
Buat: judul video panjang (≤ 60 karakter, 40 karakter pertama memuat tokoh/kejadian, WAJIB nama legenda/tokoh untuk pencarian),
teks thumbnail ≤ 3 kata yang TIDAK mengulang kata judul, brief thumbnail (emosi tokoh, benda kunci, komposisi, penanda), judul Short
(pertanyaan/keanehan yang memancing, ≤ 60 karakter, boleh 1 emoji di akhir — seperti "Kenapa Gajah Nggak Pernah Kabur? 😥"),
deskripsi (2–3 kalimat + nama legenda/tokoh + asal cerita), 8–15 tag. Kata paling umum, tanpa kata hampa.
{('MASALAH DARI PEMERIKSA JUDUL:' + chr(10) + temuan) if temuan else ''}
Tulis `catatan/kemasan/{slug}.json`: {{"judul_panjang", "teks_thumbnail", "brief_thumbnail": {{"emosi", "benda", "komposisi", "penanda"}},
"judul_short", "deskripsi", "tags": [...], "nama": "<nama legenda/tokoh>"}}
Baris terakhir persis:
KEMASAN: catatan/kemasan/{slug}.json""", [TEAM / "sekar/catatan"])
        try:
            k = p.load_json(f)
        except Exception as e:
            temuan = f"file kemasan tidak terbaca: {e}"
            continue
        masalah = (t1.cek_judul(k.get("judul_panjang", ""), k.get("teks_thumbnail"), k.get("nama")) if panjang else []) + \
            t1.cek_judul(k.get("judul_short", ""), None, None)
        if not masalah or putaran == 1:
            done("yoga", "Kemasan")
            return k
        temuan = "\n".join(masalah)
    return p.load_json(f)


# ───────────────────────── 6. QC & paket ─────────────────────────
def qc(prof: dict, slug_q: str, n: dict, bag: str, video: Path) -> str:
    import slot
    sb = {"judul": n[bag].get("judul") or n.get("judul_kerja"), "naskah": [x["teks"] for x in n[bag]["baris"]],
          "scenes": [{"id": f"s{i + 1}", "kalimat": [i + 1], "aksi": x.get("gambar", "")} for i, x in enumerate(n[bag]["baris"])],
          "deskripsi": n.get("deskripsi", ""), "tags": n.get("tags", []), "teater": True}
    (NASKAH_DIR / f"{slug_q}.storyboard.json").write_text(json.dumps(sb, ensure_ascii=False, indent=1), encoding="utf-8")
    hasil, ringkas, _ = slot.qc(prof, slug_q, sb, video)
    return "LOLOS" if hasil == "LOLOS" else f"REVISI ({ringkas})"


def paket(prof: dict, slug: str, n: dict, k: dict, tgl: dt.date, v: dict[str, Path], sd: dict[str, Path], qa: str) -> None:
    """Pakai paket v1 (unggah berantai: ✅ video panjang → Short ikut, tautan disisipkan) dengan judul & deskripsi kemasan v2."""
    n1 = {"judul_panjang": k.get("judul_panjang") or (n.get("panjang") or {}).get("judul") or k.get("judul_short"),
          "judul_babak": [k.get("judul_short") or (n.get("short") or {}).get("judul") or k.get("judul_panjang"), ""],
          "deskripsi": (k.get("deskripsi") or n.get("deskripsi", "")) + bk.kredit(_bukti_dipakai(slug), prof.get("bahasa", "id")),
          "tags": k.get("tags") or n.get("tags", []),
          "babak": [{"judul": ""}, {"judul": ""}]}
    v1 = {}
    if "panjang" in v:
        v1["panjang"] = v["panjang"]
    if "short" in v:
        v1["short-1"] = v["short"]
    t1.bab = lambda suara_dir, n_, en: bab(n, sd, en)  # bab video panjang dari "bab" naskah v2
    t1.paket(prof, slug, n1, tgl, v1, sd, qa)


def _bukti_dipakai(slug: str) -> dict:
    """bukti.json produksi ini (turunan memakai milik induknya)."""
    for s_ in (slug, slug.rsplit("-", 1)[0]):
        f = OUT / s_ / "bukti.json"
        if f.is_file():
            return {k: v for k, v in p.load_json(f).items() if v}
    return {}


def bab(n: dict, sd: dict[str, Path], en: bool) -> str:
    sen = p.load_json(sd["panjang"] / "dialog.json")["sentences"]
    baris = []
    for x, s in zip(n["panjang"]["baris"], sen):
        if x.get("bab") and (not baris or s["start"] - baris[-1][0] >= 10):
            baris.append((0.0 if not baris else s["start"], x["bab"]))
    if len(baris) < 3:
        return ""
    return "\n".join(f"{int(t // 60)}:{int(t % 60):02d} {j}" for t, j in baris)


# ───────────────────────── alur ─────────────────────────
def bagian_hari_ini(prof: dict, tgl: dt.date) -> str:
    """Channel Indonesia: video panjang hanya hari Minggu, selain itu Short (keputusan Bos 2026-11-24)."""
    return "panjang" if t1.induk_panjang(prof, tgl) else "short"


TURUNAN_TERPISAH = True   # keputusan Bos 2026-11-22: induk di jendela kuota pertama (00:00), turunan EN di jendela kedua (05:00)


def produksi_cerita(prof: dict, tgl: dt.date, kering: bool = False) -> str:
    import slot
    import kendali
    p.TODAY = tgl.isoformat()  # riset & catatan memakai tanggal produksi (bukan tanggal mesin saat uji malam sebelumnya)
    slug = f"{tgl.isoformat()}-{kanal.kode(prof)}-v2"
    out = OUT / slug
    out.mkdir(exist_ok=True)
    rc = slot.rencana_hari(prof, tgl)
    if prof.get("utama") and not rc.get("Topik"):
        rc = dict(rc, **t1.riset_dimas(prof))
    bag = bagian_hari_ini(prof, tgl)
    (out / "run.json").write_text(json.dumps({"label": f"Produksi {prof['nama']} {tgl.isoformat()}", "topik": rc.get("Topik"),
                                              "fmt": f"studio-{gaya_studio(prof)}-v2-{bag}", "kanal": prof["id"], "bahasa": prof["bahasa"]},
                                             ensure_ascii=False))
    t0 = time.time()
    kendali.mulai_kerja(slug, "slot-service.log")
    log(f"===== V2 {prof['nama']} {tgl} ({'video panjang' if bag == 'panjang' else 'Short'}) dimulai =====")
    say("raka", f"Tim, produksi **{prof['nama']}** hari ini: **{'video panjang' if bag == 'panjang' else 'Short'}**"
                f"{(' — ' + str(rc['Topik'])) if rc.get('Topik') else ''}. Sekar → Laras → Bayu → Nadia → Yoga → Laras QC.")
    n = naskah_lolos(prof, slug, rc, bag)
    _catat_topik(out, rc, n)
    sd, bkt = suara_dan_bukti(prof, slug, n, out, bag)
    v = {bag: film(prof, slug, n, bag, sd[bag], out / f"{bag}.mp4", bukti=bkt, folder_bukti=out / "bukti")}
    k = kemas(prof, slug, n, f"../sekar/catatan/naskah/{slug}.v2.json", bag == "panjang")
    if bag == "panjang":
        thumbnail(prof, slug, n, k, out, studio.STUDIO_DIR / f"{slug}-panjang", bkt, out / "bukti")
    qa = qc(prof, f"{slug}-{'panjang' if bag == 'panjang' else 'b1'}", n, bag, v[bag])
    done("laras", f"QC {prof['nama']}: {qa}")
    if not kering:
        paket(prof, slug, n, k, tgl, v, sd, qa)
    log(f"SELESAI v2 {prof['nama']} dalam {(time.time() - t0) / 60:.1f} menit → {out}")
    if TURUNAN_TERPISAH:   # channel bahasa lain diproduksi slot di jam produksinya sendiri (jendela kuota Claude kedua)
        return slug
    gagal_turunan: list[str] = []
    for tp in kanal.turunan_dari(prof["id"]):
        if tp["status"] == "aktif":
            try:  # keputusan Bos 2026-11-22: channel bahasa lain = konten SENDIRI (topik & naskah sendiri), bukan terjemahan
                produksi_mandiri(prof, tp, slug, tgl, kering)
            except Exception as e:
                log(f"GAGAL {tp['nama']}: {e}")
                dc.error(f"Produksi {tp['nama']} gagal: {str(e)[:300]}")
                gagal_turunan.append(f"{tp['nama']}: {str(e)[:200]}")
    if gagal_turunan:  # → slot menandai gagal & mencoba lagi otomatis (lanjut dari tahap terakhir; induk tidak diulang)
        raise p.StageError("channel turunan gagal — dicoba lagi otomatis: " + "; ".join(gagal_turunan))
    return slug


def suara_dan_bukti(prof: dict, slug: str, n: dict, out: Path, bag: str) -> tuple[dict, dict]:
    """Foto asli dicari (Dimas + Wikimedia, kadang lambat karena dibatasi) BERSAMAAN dengan suara Bayu → lebih cepat."""
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=1) as ex:
        fut = ex.submit(cari_bukti, prof, slug, n, out)
        sd = suara(n, prof, out, (bag,))
        try:
            bkt = fut.result()
        except Exception as e:
            log(f"   bukti: gagal ({e}) — baris foto digambar sebagai adegan")
            bkt = {}
    return sd, bkt


def _catat_topik(out: Path, rc: dict, n: dict) -> None:
    """Topik nyata produksi ini masuk run.json (dipakai riwayat topik lintas channel agar tidak diulang)."""
    f = out / "run.json"
    try:
        rj = json.loads(f.read_text(encoding="utf-8")) if f.is_file() else {}
        if not rj.get("topik") or rj.get("topik") != rc.get("Topik"):
            rj["topik"] = rc.get("Topik") or n.get("judul_kerja")
        rj["judul_kerja"] = n.get("judul_kerja")
        f.write_text(json.dumps(rj, ensure_ascii=False), encoding="utf-8")
    except Exception as e:
        log(f"   catat topik gagal: {e}")


def profil_mandiri(induk: dict, tp: dict) -> dict:
    """Profil channel bahasa lain untuk produksi mandiri: gaya, merek & niche ikut channel induknya bila kosong."""
    konten = dict(induk.get("konten") or {})
    konten.update({k: v for k, v in (tp.get("konten") or {}).items() if v})
    return dict(tp, konten=konten, teater=dict(induk.get("teater") or {}), utama=False)


def produksi_mandiri(induk: dict, tp: dict, slug_induk: str, tgl: dt.date, kering: bool = False) -> str:
    """Channel bahasa lain (turunan berbahasa asing): topik & naskah SENDIRI dalam bahasanya, satu format per hari (video panjang
    hanya Sabtu, hari lain Short). Tidak menerjemahkan & tidak mengarahkan ke video lain."""
    import slot
    pr = profil_mandiri(induk, tp)
    slug = f"{slug_induk}-{tp['bahasa']}"
    out = OUT / slug
    out.mkdir(exist_ok=True)
    if TURUNAN_TERPISAH:   # proses sendiri → penanda kerja & jejak alur sendiri (panel melihat channel ini hidup)
        import kendali
        kendali.mulai_kerja(slug, "slot-service.log")
    rc = slot.rencana_hari(tp, tgl)
    if rc.get("_lewati"):
        log(f"   {tp['nama']} dilewati hari ini (kalender)")
        return slug
    bag = "panjang" if t1.giliran_panjang(induk, tgl) else "short"
    if not (out / "run.json").is_file():
        (out / "run.json").write_text(json.dumps({"label": f"Produksi {tp['nama']} {tgl.isoformat()}", "topik": rc.get("Topik"),
                                                  "fmt": f"studio-{gaya_studio(pr)}-v2-{bag}", "kanal": tp["id"], "bahasa": tp["bahasa"]},
                                                 ensure_ascii=False))
    t0 = time.time()
    log(f"===== V2 {tp['nama']} {tgl} ({'video panjang' if bag == 'panjang' else 'Short'}, konten sendiri) dimulai =====")
    say("raka", f"Tim, produksi **{tp['nama']}** hari ini: **{'video panjang' if bag == 'panjang' else 'Short'}** dengan topik sendiri"
                f"{(' — ' + str(rc['Topik'])) if rc.get('Topik') else ''}. Sekar → Laras → Bayu → Nadia → Yoga → Laras QC.")
    n = naskah_lolos(pr, slug, rc, bag)
    _catat_topik(out, rc, n)
    sd, bkt = suara_dan_bukti(pr, slug, n, out, bag)
    v = {bag: film(pr, slug, n, bag, sd[bag], out / f"{bag}.mp4", bukti=bkt, folder_bukti=out / "bukti")}
    k = kemas(pr, slug, n, f"../sekar/catatan/naskah/{slug}.v2.json", bag == "panjang")
    if bag == "panjang":
        thumbnail(pr, slug, n, k, out, studio.STUDIO_DIR / f"{slug}-panjang", bkt, out / "bukti")
    qa = qc(pr, f"{slug}-{'panjang' if bag == 'panjang' else 'b1'}", n, bag, v[bag])
    done("laras", f"QC {tp['nama']}: {qa}")
    if not kering:
        paket(pr, slug, n, k, tgl, v, sd, qa)
    log(f"SELESAI v2 {tp['nama']} dalam {(time.time() - t0) / 60:.1f} menit → {out}")
    return slug


def adaptasi(induk: str, tp: dict, n: dict) -> dict:
    import turunan as tu
    path = NASKAH_DIR / f"{induk}.{tp['bahasa']}.v2.json"
    if path.is_file():
        return p.load_json(path)
    bhs = tu.NAMA_BAHASA.get(tp["bahasa"], tp["bahasa"])
    working("sekar", f"Adaptasi naskah ke bahasa {bhs}")
    ask("sekar", f"""TUGAS PRODUKSI TURUNAN — NASKAH v2 — channel {tp['nama']} ({p.TODAY})
Adaptasi `catatan/naskah/{induk}.v2.json` ke bahasa {bhs} untuk penonton {tp['target']['negara']}. Dialog natural, kata paling umum,
hook kuat. WAJIB SAMA: kunci `pemeran`, `aset_khusus`, `latar`, jumlah & urutan baris "short" dan "panjang", `siapa`, `gambar`,
`visual`, `cari`, `nada`, `hening`, `balik`, `musik`, `musik_balik` & `sfx[].id` tiap baris (film & foto dipakai ulang). Terjemahkan teks,
judul, "bab", `hook_teks`, `tekan` (kata yang sama dalam terjemahan), `grafik.isi`, `sfx[].kata`, deskripsi, tags; "bahasa": "{tp['bahasa']}".
Tulis `catatan/naskah/{path.name}`.
Baris terakhir persis:
NASKAH: catatan/naskah/{path.name}""")
    a = p.load_json(path)
    for bag in ("short", "panjang"):
        if [x["siapa"] for x in a[bag]["baris"]] != [x["siapa"] for x in n[bag]["baris"]]:
            raise p.StageError(f"adaptasi {tp['bahasa']}: baris {bag} tidak sama dengan induk")
    done("sekar", f"Naskah {tp['bahasa']}")
    return a


def turunan(prof: dict, tp: dict, induk: str, n: dict, tgl: dt.date, kering: bool = False) -> None:
    """Versi bahasa lain: film induk dipakai ulang (waktu dari voice.json), suara & teks diganti. Giliran panjang/Short."""
    slug = f"{induk}-{tp['bahasa']}"
    out = OUT / slug
    out.mkdir(exist_ok=True)
    a = adaptasi(induk, tp, n)
    panjang = t1.giliran_panjang(prof, tgl)
    bag = "panjang" if panjang else "short"
    sd = suara(a, tp, out, (bag,))
    log(f"   {tp['nama']} hari ini: {'video panjang' if panjang else 'Short'} (giliran)")
    keluar = out / f"{bag}.mp4"
    if not keluar.is_file():
        fmt = "16:9" if panjang else "9:16"
        src = studio.STUDIO_DIR / f"{induk}-{bag}"
        lain = studio.STUDIO_DIR / f"{induk}-{'short' if panjang else 'panjang'}"
        proj = proyek(f"{slug}-{bag}", fmt, gaya_studio(prof), sd[bag], a.get("musik", "misterius"), sk=skenario_audio(a, bag, sd[bag]))
        bkt = p.load_json(OUT / induk / "bukti.json") if (OUT / induk / "bukti.json").is_file() else {}
        pasang_bukti(proj, bkt, OUT / induk / "bukti", bag)
        if (src / "film.js").is_file() and "Nadia menulis film di sini" not in (src / "film.js").read_text(encoding="utf-8"):
            shutil.copy(src / "film.js", proj / "film.js")
            mp4, galat = render_film(proj, fmt)
        else:  # induk hari ini membuat format lain → Nadia menggambar film ini, memakai ulang tokoh/benda film induk
            working("nadia", f"Menggambar film {bag} {tp['nama']}")
            if "Nadia menulis film di sini" in (proj / "film.js").read_text(encoding="utf-8"):
                tugas_film(tp, proj, a, bag, sd[bag], lain if (lain / "film.js").is_file() else None, bukti=bkt)
            mp4, galat = render_film(proj, fmt)
        for _ in range(2):  # galat render → Nadia memperbaiki (maks 2 kali)
            if mp4:
                break
            tugas_film(tp, proj, a, bag, sd[bag], lain if (lain / "film.js").is_file() else None, "Render gagal: " + galat, bkt)
            mp4, galat = render_film(proj, fmt)
        if not mp4:
            raise p.StageError(f"film turunan {bag} gagal: {galat[:200]}")
        shutil.copy(mp4, keluar)
        rapikan_suara(keluar)
    k = kemas(tp, slug, a, f"../sekar/catatan/naskah/{induk}.{tp['bahasa']}.v2.json", panjang)
    if panjang:
        thumbnail(tp, slug, a, k, out, studio.STUDIO_DIR / f"{slug}-panjang", _bukti_dipakai(slug), OUT / induk / "bukti")
    qa = qc(tp, f"{slug}-{'panjang' if panjang else 'b1'}", a, bag, keluar)
    if not kering:
        paket(tp, slug, a, k, tgl, {bag: keluar}, sd, qa)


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
