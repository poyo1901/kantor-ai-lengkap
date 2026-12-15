"""panggung_film.py — FILM DARI SKENARIO (konsep "Panggung siap pakai + skenario", keputusan Bos 2026-11-22).

Nadia tidak lagi menulis ±90 KB kode film. Ia menulis `skenario.json` singkat (panggung, tokoh, aksi & arah kamera per
kalimat); mesin `kit/panggung.js` menggambar panggung dari pustaka & menggerakkan kamera seperti kameramen. Efek suara
dibuat OTOMATIS dari skenario (aksi, benda muncul, pindah panggung, foto, grafik). Panggung baru yang dibuat Nadia
disimpan ke pustaka (`nadia/catatan/pustaka-panggung/`) sehingga makin lama makin hemat.

Dipakai teater2.film() bila MODE_FILM == "panggung".
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import produksi as p

TEAM = p.TEAM
PUSTAKA = TEAM / "nadia/catatan/pustaka-panggung"
KIT = TEAM / "nadia/.claude/skills/animation-studio/kit"

FILM_JS = """// DIBUAT OTOMATIS oleh pipeline (panggung_film.py) — film digambar mesin panggung dari skenario.json + data.json.
Panggung.film();
"""

# aksi → efek suara otomatis (id pustaka Bayu; variasi dipilih bergiliran)
SFX_AKSI = {
    "kaget": ["pop-kartun", "napas-kaget"], "takut": ["getar-kartun"], "lompat": ["boing-pegas"], "jatuh": ["jatuh-kartun", "dentum-kartun"],
    "senang": ["ding-terang"], "menang": ["benar-ding"], "tertawa": ["pop-kartun"], "sedih": ["peluit-turun"], "menangis": ["peluit-turun"],
    "marah": ["dentum-kartun"], "pikir": ["klik-kecil"], "tunjuk": ["swish-cepat"], "terbang": ["peluit-naik"], "lari": ["langkah-kartun"],
    "jalan": ["langkah-kartun"], "licik": ["kilau-bintang"],
}


def pustaka_panggung() -> dict[str, dict]:
    """Panggung yang tersedia: {nama: {"titik": [...], "sumber": berkas}} dari kit + pustaka Nadia."""
    hasil: dict[str, dict] = {}
    for f in sorted(list(KIT.glob("pg-*.js")) + list(PUSTAKA.glob("pg-*.js"))):
        teks = f.read_text(encoding="utf-8", errors="replace")
        for m in re.finditer(r"Panggung\.daftar\('([\w-]+)'", teks):
            titik = re.search(r"titik:\s*\{([^}]*)\}", teks[m.end():m.end() + 1500])
            ket = teks.split("\n", 1)[0].lstrip("/ ").strip()
            hasil[m.group(1)] = {"titik": re.findall(r"([\w-]+)\s*:", titik.group(1)) if titik else [], "ket": ket[:200], "sumber": f.name}
    return hasil


def data_film(n: dict, bag: str, bukti: dict, visual_baris) -> dict:
    """data.json untuk mesin: hook, foto asli, dan visual tiap baris (sama dengan lapisan atas cara lama)."""
    baris, foto = [], []
    for i, x in enumerate(n[bag]["baris"]):
        kunci = f"{bag}-{i + 1:02d}"
        v = visual_baris(x, kunci, bukti or {})
        if v.get("visual") == "bukti":
            foto.append({"kunci": kunci, "file": v["foto"]})
            v["foto"] = kunci
        if x.get("bab"):
            v["bab"] = x["bab"]
        v["siapa"] = x.get("siapa")
        baris.append(v)
    return {"bahasa": n.get("bahasa", "id"), "hook": n[bag].get("hook_teks") or "", "foto": foto, "baris": baris}


def isyarat_dari_skenario(sk: dict, voice: dict, data: dict) -> list[dict]:
    """Efek suara otomatis tepat waktu: aksi tokoh, benda muncul, pindah panggung, foto asli, grafik + `sfx` tambahan Nadia."""
    L = voice.get("lines") or []
    mulai = lambda no: 0.0 if no <= 1 else float((L[no - 1] if no - 1 < len(L) else L[-1])["t"])  # noqa: E731
    keluar, giliran = [], {}
    def tambah(t, sid, kuat):
        k = giliran.get(sid, 0)
        giliran[sid] = k + 1
        keluar.append({"t": round(max(0.0, t), 2), "sfx": f"{sid}-{k % 3 + 1}" if sid in SINTETIS else sid, "kuat": kuat})
    for a, ad in enumerate(sk.get("adegan") or []):
        if a > 0:
            tambah(mulai(ad.get("dari", 1)) - 0.02, "whoosh-cepat-" + str(a % 4 + 1), 0.45)
    for b in sk.get("baris") or []:
        t0 = mulai(b.get("no", 1))
        for _, aksi in (b.get("aksi") or {}).items():
            for i, sid in enumerate(SFX_AKSI.get(aksi, [])[:1]):
                tambah(t0 + 0.12 + i * 0.1, sid, 0.32)
        for _ in (b.get("pindah") or {}):
            tambah(t0 + 0.05, "langkah-kartun", 0.22)
        for x in b.get("sfx") or []:
            if isinstance(x, dict) and x.get("id"):
                tambah(t0 + float(x.get("dt", 0.1)), x["id"], float(x.get("kuat", 0.35)))
    for _, bd in (sk.get("benda") or {}).items():
        if bd.get("muncul"):
            tambah(mulai(bd["muncul"]) + 0.02, "pop-kartun", 0.3)
    for i, b in enumerate(data.get("baris") or []):
        if b.get("visual") == "bukti":
            tambah(mulai(i + 1) + 0.02, "swish-cepat", 0.25)
        if b.get("visual") == "grafik":
            tambah(mulai(i + 1) + 0.15, "ding-terang", 0.28)
    return sorted(keluar, key=lambda x: x["t"])[:70]


SINTETIS = {"pop-kartun", "ding-terang", "boing-pegas", "klik-kecil", "tuk-kayu", "dentum-kartun", "kilau-bintang", "langkah-kartun",
            "gelembung-pop", "peluit-naik", "peluit-turun", "getar-kartun", "salah-buzzer", "benar-ding", "jatuh-kartun", "swish-cepat"}


def perintah_skenario(prof: dict, rel: str, n: dict, bag: str, garis: list[dict], galat: str = "") -> str:
    """Tugas Nadia: tulis skenario.json (BUKAN kode film). Boleh khusus.js untuk benda/makhluk khas & panggung baru."""
    pg = pustaka_panggung()
    daftar_pg = "\n".join(f"- `{k}` — titik: {', '.join(v['titik']) or '-'} · {v['ket']}" for k, v in pg.items())
    lebar = bag == "panjang"
    contoh = {
        "tokoh": {"taro": {"warna": "teal", "topi": "ikat", "aksesori": "rambut"},
                  "putri": {"warna": "plum", "topi": "sanggul", "pipiMerah": True},
                  "penyu": {"jenis": "penyu", "warna": "#8fb36a", "ukuran": 0.7}},
        "benda": {"kotak": {"jenis": "kotak", "x": 1500, "skala": 160, "muncul": 6, "ikut": "taro", "warna": "#c0392b"}},
        "adegan": [{"panggung": "sungai", "waktu": "pagi", "dari": 1, "tokoh": {"taro": {"x": 1200, "hadap": 1}, "penyu": {"x": 1600, "hadap": -1}}},
                   {"panggung": "istana", "waktu": "malam", "dari": 4, "tokoh": {"taro": {"x": 1500}, "putri": {"x": 2000, "hadap": -1}}}],
        "baris": [{"no": 1, "kamera": "taro", "jarak": "dekat", "aksi": {"taro": "kaget"}},
                  {"no": 2, "kamera": "lebar"},
                  {"no": 3, "kamera": "penyu", "jarak": "sedang", "aksi": {"taro": "tunjuk"}, "pindah": {"taro": 1450}},
                  {"no": 4, "kamera": "putri", "jarak": "sedang", "aksi": {"putri": "senang"}, "sfx": [{"id": "kilau-bintang-1", "dt": 0.3}]}],
    }
    return f"""TUGAS PRODUKSI — SKENARIO FILM {'VIDEO PANJANG 16:9' if lebar else 'SHORT 9:16'} ({'PERBAIKAN' if galat else 'baru'}) — {prof['nama']}
CARA BARU (keputusan Bos 2026-11-22: "Panggung siap pakai + skenario"): JANGAN menulis film.js. Mesin `kit/panggung.js`
menggambar panggung dari PUSTAKA, menaruh tokoh & benda, menjalankan aksi, menggerakkan kamera seperti kameramen
(1 titik kamera per kalimat, goyang tangan, whip saat pindah panggung) dan memasang efek suara OTOMATIS dari aksi.
Tulis HANYA `{rel}/skenario.json` (± 3–8 KB). Opsional `{rel}/khusus.js` untuk benda/makhluk khas cerita.

PUSTAKA PANGGUNG (pakai sebanyak mungkin — hemat):
{daftar_pg}
Waktu: pagi | siang | senja | malam. Cuaca: cerah | hujan. Satu panggung boleh dipakai lagi dengan waktu berbeda.
{'Video panjang: maksimal 4 adegan (pindah panggung).' if lebar else 'Short: 2–3 adegan.'}

TOKOH manusia: warna = terakota|mustard|teal|biru|plum|hijau|krem|coklat|merahGaris|biruGaris; topi = caping|mahkota|ikat|kerudung|
sorban|topiTinggi|penyihir|sanggul|kopiah (pakaian budaya asal cerita); aksesori = janggut|kumis|rambut (+aksesoriWarna);
pipiMerah; kulit (warna). HEWAN: "jenis" = kucing|tikus|anjing|kerbau|sapi|kelinci|harimau|kuda|kambing|babi|ayam|burung|penyu|ikan|
ular|naga|monyet|gajah|rusa|laba (+warna, ukuran). Id tokoh = id pembicara di naskah (gerak bibir otomatis).
AKSI per kalimat: diam|bicara|senang|tertawa|sedih|menangis|kaget|takut|marah|pikir|tunjuk|licik|tidur|duduk|lompat|jalan|lari|jatuh|
terbang|menang|tua. Aksi bertahan sampai diganti. "pindah": {{id: x_baru}} = tokoh berjalan ke x itu selama kalimat.
KAMERA per kalimat: id tokoh | id benda | nama titik panggung | "lebar" | [x, y]; "jarak": dekat|sedang|lebar. Gantilah sasaran
kamera hampir tiap kalimat (dekat ke yang sedang bicara/disebut, lebar saat suasana) — itulah gerak kameramen.
BENDA: jenis bawaan kotak|bola|bintang|hati|batu|pohon|bunga|api|kendi|buku|koin|lentera|perahu|surat|mahkota, atau benda khusus
yang kamu daftarkan di khusus.js: `Panggung.benda('nama', (ctx, s, t, warna) => {{ ... }})` (gambar di (0,0), tinggi ± s, garis tinta tebal
Stick.INK, gaya kartun Stick). Kunci: x, skala, tinggi (dari tanah), muncul/hilang (no kalimat), gerak melayang|goyang|berputar,
ikut (id tokoh, dibawa tangan), depan (true = di depan tokoh), adegan (indeks) atau panggung (nama).
PANGGUNG BARU (hanya bila cerita butuh tempat yang belum ada): daftarkan di khusus.js `Panggung.daftar('nama', {{ lebar, titik, gambar(c, cam, t, o) }})`
meniru pola `kit/pg-desa.js` (Panggung.langit, lapisan Stick.kamera 0.12/0.25/0.55/1, Panggung.tanahDasar). Panggung baru otomatis masuk pustaka.
Foto asli, grafik, bab, hook & subtitle satu kata DIGAMBAR OTOMATIS dari naskah — kamu cukup mengatur dunia kartunnya.
`sfx` tambahan per kalimat boleh (id pustaka Bayu + "dt" detik dari awal kalimat), selain efek otomatis.

PEMERAN: {json.dumps(n['pemeran'], ensure_ascii=False)}
BENDA/MAKHLUK KHUSUS CERITA: {json.dumps(n.get('aset_khusus', []), ensure_ascii=False)}
LATAR NASKAH: {json.dumps(n.get('latar', []), ensure_ascii=False)}
GARIS WAKTU (no kalimat, siapa, teks, gambar yang diminta, visual):
{json.dumps([{"no": g["baris"], "siapa": g["siapa"], "teks": g["teks"], "gambar": g.get("gambar", ""), "visual": g.get("visual")} for g in garis], ensure_ascii=False)}
CONTOH FORMAT skenario.json:
{json.dumps(contoh, ensure_ascii=False)}
{('GALAT/TEMUAN YANG HARUS DIPERBAIKI:' + chr(10) + galat) if galat else ''}
Baris terakhir persis:
SKENARIO: {rel}/skenario.json | ADEGAN: <jumlah> | CATATAN: <ringkas>"""


def periksa_skenario(proj: Path, n: dict, bag: str) -> list[str]:
    """Pemeriksaan murah sebelum render: JSON terbaca, panggung ada di pustaka (atau didaftarkan di khusus.js), nomor kalimat sah."""
    f = proj / "skenario.json"
    try:
        sk = json.loads(f.read_text(encoding="utf-8"))
    except Exception as e:
        return [f"skenario.json tidak terbaca: {e}"]
    err, pg = [], set(pustaka_panggung())
    khusus = (proj / "khusus.js").read_text(encoding="utf-8") if (proj / "khusus.js").is_file() else ""
    pg |= set(re.findall(r"Panggung\.daftar\('([\w-]+)'", khusus))
    nb = len(n[bag]["baris"])
    if not sk.get("adegan"):
        err.append("skenario tanpa adegan")
    for a in sk.get("adegan") or []:
        if a.get("panggung") not in pg:
            err.append(f"panggung '{a.get('panggung')}' tidak ada di pustaka (pilih: {', '.join(sorted(pg))}) atau daftarkan di khusus.js")
        if not 1 <= int(a.get("dari", 1)) <= nb:
            err.append(f"adegan dari kalimat {a.get('dari')} di luar 1–{nb}")
    for b in sk.get("baris") or []:
        if not 1 <= int(b.get("no", 0)) <= nb:
            err.append(f"baris no {b.get('no')} di luar 1–{nb}")
    return err[:10]


def simpan_ke_pustaka(proj: Path, log=print) -> list[str]:
    """Panggung baru di khusus.js → pustaka Nadia (dipakai lagi di video berikutnya)."""
    f = proj / "khusus.js"
    if not f.is_file():
        return []
    teks = f.read_text(encoding="utf-8")
    nama = re.findall(r"Panggung\.daftar\('([\w-]+)'", teks)
    if not nama:
        return []
    PUSTAKA.mkdir(parents=True, exist_ok=True)
    ada = set(pustaka_panggung())
    baru = [x for x in nama if x not in ada]
    if baru:
        (PUSTAKA / f"pg-{baru[0]}.js").write_text(f"// Panggung dari produksi {proj.name} (disimpan otomatis ke pustaka)\n" + teks, encoding="utf-8")
        log(f"   pustaka panggung bertambah: {', '.join(baru)}")
    return baru
