"""kanal.py — Profil Channel: satu "kartu brief" per channel YouTube yang dibaca seluruh kantor.

Siapa memakai:
- Panel web (Bos) dan perintah `kantor kanal …` (Raka) mengisi/mengubah profil.
- Tim AI membaca ringkasan semua profil di ~/kantor-ai/docs/channel.md (masuk ingatan chat & produksi).
- Kalender, rencana mingguan, dan pengatur produksi harian membaca jadwal/urutan/status dari sini.

Profil disimpan sebagai JSON di ~/kantor-ai/docs/kanal/<channel_id>.json (bukan rahasia — token ada di ~/.kantor-youtube).
Channel baru = status "draf": tim tidak mengerjakan apa pun sampai profil diaktifkan.
"""
from __future__ import annotations

import copy
import datetime as dt
import json
import re

import konfigurasi as konf  # noqa: E402

HOME = konf.DATA
DOCS = konf.TIM / "docs"
DIR = DOCS / "kanal"
RINGKASAN = DOCS / "channel.md"
YT = konf.rahasia("youtube")
HARI = ["sen", "sel", "rab", "kam", "jum", "sab", "min"]
NAMA_HARI = {"sen": "Senin", "sel": "Selasa", "rab": "Rabu", "kam": "Kamis", "jum": "Jumat", "sab": "Sabtu", "min": "Minggu"}
STATUS = ("draf", "aktif", "jeda")
ID_RE = re.compile(r"^UC[A-Za-z0-9_-]{22}$")

DASAR = {
    "status": "draf",
    "jenis": "baru",            # baru | turunan (versi bahasa lain dari channel induk)
    "induk": None,
    "bahasa": "id",
    "target": {"negara": "Indonesia", "zona": konf.ZONA_NAMA, "penonton": "umum, dewasa muda"},
    "konten": {"niche": "", "format": "kartun 2D bercerita", "durasi": "40–50 detik", "gaya_cerita": "", "gaya_visual": "",
               "hindari": "", "brief": "", "mesin": "kartun", "gaya_studio": "watercolor", "gaya_animasi": ""},
    "suara": {"mesin": "gemini", "voice": "Achird", "catatan": ""},
    "jadwal": {"hari": list(HARI), "jam_tayang": "17:00", "jam_produksi": "05:00", "urutan": 9, "persetujuan": "terpisah"},
    "riset_jam": {"rekomendasi": None, "jam_lokal": None, "alasan": "", "oleh": None, "tanggal": None},
    # Reels otomatis (pipeline/instagram.py): akun = id akun Instagram terhubung; waktu = jam_tayang | setelah_setuju
    "instagram": {"akun": None, "aktif": False, "waktu": "jam_tayang", "aktif_sejak": None},
    # Halaman Facebook (pipeline/facebook.py): akun = id Halaman terhubung; Short → Reels, video panjang → video Halaman
    "facebook": {"akun": None, "aktif": False, "waktu": "jam_tayang", "aktif_sejak": None},
}

# Bidang yang boleh diubah (panel web & `kantor kanal atur`) beserta pemeriksanya
JAM_RE = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")


def _jam(v: str) -> str:
    v = str(v).strip().replace(".", ":")
    if re.fullmatch(r"\d:\d\d", v):
        v = "0" + v
    if not JAM_RE.match(v):
        raise ValueError(f"jam '{v}' tidak valid (format HH:MM, WIB)")
    return v


def _hari(v) -> list[str]:
    if isinstance(v, str):
        t = v.strip().lower()
        if t in ("tiap hari", "setiap hari", "semua", "harian"):
            return list(HARI)
        v = re.split(r"[\s,;/]+", t)
    out = []
    for h in v:
        h = str(h).strip().lower()[:3]
        if h in ("", "-"):
            continue
        if h not in HARI:
            raise ValueError(f"hari '{h}' tidak dikenal (pakai: {', '.join(HARI)})")
        if h not in out:
            out.append(h)
    return [h for h in HARI if h in out]


def _teks(n: int):
    def f(v) -> str:
        return " ".join(str(v).split())[:n] if n <= 300 else str(v).strip()[:n]
    return f


def _pilih(*opsi):
    def f(v) -> str:
        v = str(v).strip().lower()
        if v not in opsi:
            raise ValueError(f"nilai '{v}' tidak dikenal (pilih: {', '.join(opsi)})")
        return v
    return f


def _induk(v):
    v = str(v or "").strip()
    if v in ("", "-", "none", "null", "tidak ada"):
        return None
    k = cari(v)
    if not k:
        raise ValueError(f"channel induk '{v}' tidak ditemukan")
    return k


def _ya(v) -> bool:
    if isinstance(v, bool):
        return v
    t = str(v).strip().lower()
    if t in ("1", "true", "ya", "aktif", "on", "yes"):
        return True
    if t in ("0", "false", "tidak", "mati", "off", "no", ""):
        return False
    raise ValueError(f"nilai '{v}' harus ya/tidak")


def _akun_ig(v):
    v = str(v or "").strip().lstrip("@")
    if v in ("", "-", "none", "null", "tidak ada"):
        return None
    import instagram
    akun = instagram.daftar_akun()
    hit = next((a["id"] for a in akun if v in (a["id"], (a.get("username") or "").lower(), a.get("username"))), None)
    if not hit:
        raise ValueError(f"akun Instagram '{v}' belum terhubung (hubungkan dulu di Konektor)")
    return hit


def _akun_fb(v):
    v = str(v or "").strip()
    if v in ("", "-", "none", "null", "tidak ada"):
        return None
    import facebook
    akun = facebook.daftar_akun()
    hit = next((a["id"] for a in akun if v in (a["id"], a.get("nama")) or v.lower() == (a.get("nama") or "").lower()), None)
    if not hit:
        raise ValueError(f"Halaman Facebook '{v}' belum terhubung (hubungkan dulu di Konektor)")
    return hit


def _urutan(v) -> int:
    n = int(str(v).strip())
    if not 1 <= n <= 99:
        raise ValueError("urutan harus 1–99")
    return n


BIDANG = {
    "status": _pilih(*STATUS), "jenis": _pilih("baru", "turunan"), "induk": _induk, "bahasa": _pilih("id", "en"),
    "target.negara": _teks(120), "target.zona": _teks(60), "target.penonton": _teks(200),
    "konten.niche": _teks(300), "konten.format": _teks(120), "konten.durasi": _teks(60), "konten.gaya_cerita": _teks(300),
    "konten.gaya_visual": _teks(300), "konten.hindari": _teks(300), "konten.brief": _teks(3000),
    "konten.mesin": _pilih("kartun", "studio"),
    "konten.gaya_animasi": _pilih("", "kartun", "25d"),   # Bos 2026-12-09: kartun 2D | 2.5D (latar & benda 3D, tokoh stickman)
    "konten.gaya_studio": _pilih("paper", "flat", "pixel", "chalk", "neon", "watercolor"),
    "suara.mesin": _pilih("gemini", "elevenlabs", "edge"), "suara.voice": _teks(80), "suara.catatan": _teks(300),
    "jadwal.hari": _hari, "jadwal.jam_tayang": _jam, "jadwal.jam_produksi": _jam, "jadwal.urutan": _urutan,
    "jadwal.persetujuan": _pilih("terpisah", "ikut_induk"),
    "riset_jam.rekomendasi": _jam, "riset_jam.jam_lokal": _teks(160), "riset_jam.alasan": _teks(1500), "riset_jam.oleh": _teks(40),
    "instagram.akun": _akun_ig, "instagram.aktif": _ya, "instagram.waktu": _pilih("jam_tayang", "setelah_setuju"),
    "facebook.akun": _akun_fb, "facebook.aktif": _ya, "facebook.waktu": _pilih("jam_tayang", "setelah_setuju"),
}


def _gabung(dasar: dict, isi: dict) -> dict:
    out = copy.deepcopy(dasar)
    for k, v in (isi or {}).items():
        out[k] = _gabung(out[k], v) if isinstance(out.get(k), dict) and isinstance(v, dict) else v
    return out


def _info(kid: str) -> dict:
    try:
        return json.loads((YT / "kanal" / kid / "info.json").read_text(encoding="utf-8"))
    except Exception:
        return {}


def _utama() -> str | None:
    try:
        return json.loads((YT / "channel.json").read_text())["id"]
    except Exception:
        return None


def terhubung() -> list[str]:
    # channel lokal: berkas lokal.json menggantikan token.json (lihat lokal.py)
    return [d.name for d in sorted((YT / "kanal").glob("*"))
            if ((d / "token.json").is_file() or (d / "lokal.json").is_file()) and ID_RE.match(d.name)]


def _profil_awal(kid: str) -> dict:
    """Profil pertama kali: draf kosong (diisi Bos di panel). Channel utama mendapat urutan produksi pertama."""
    p = copy.deepcopy(DASAR)
    if kid == _utama():
        p["jadwal"]["urutan"] = 1
    return p


def baca(kid: str) -> dict:
    f = DIR / f"{kid}.json"
    try:
        isi = json.loads(f.read_text(encoding="utf-8"))
    except Exception:
        isi = _profil_awal(kid)
        isi["dibuat"] = dt.datetime.now().isoformat(timespec="seconds")
        _tulis(kid, isi)
    info = _info(kid)
    p = _gabung(DASAR, isi)
    p.update(id=kid, nama=info.get("judul") or kid, handle=info.get("handle"), utama=kid == _utama())
    return p


def daftar() -> list[dict]:
    """Semua channel terhubung, urut menurut jadwal.urutan."""
    return sorted((baca(k) for k in terhubung()), key=lambda p: (p["jadwal"]["urutan"], p["nama"]))


def cari(teks: str) -> str | None:
    """Channel id dari id / nama / @handle (tidak peka huruf besar, boleh sebagian)."""
    t = teks.strip().lower().lstrip("@")
    ids = terhubung()
    if teks.strip() in ids:
        return teks.strip()
    calon = []
    for k in ids:
        info = _info(k)
        nama = (info.get("judul") or "").lower()
        handle = (info.get("handle") or "").lower().lstrip("@")
        rapat = re.sub(r"[^a-z0-9]", "", t)
        if t in (nama, handle) or (rapat and rapat in (re.sub(r"[^a-z0-9]", "", nama), handle)):
            return k
        if t and (t in nama or t in handle or (rapat and rapat in re.sub(r"[^a-z0-9]", "", nama))):
            calon.append(k)
    return calon[0] if len(calon) == 1 else None


def _tulis(kid: str, isi: dict) -> None:
    DIR.mkdir(parents=True, exist_ok=True)
    simpan_isi = {k: v for k, v in isi.items() if k not in ("id", "nama", "handle", "utama")}
    tmp = DIR / f".{kid}.json.baru"
    tmp.write_text(json.dumps(simpan_isi, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(DIR / f"{kid}.json")


def ubah(kid: str, perubahan: dict, oleh: str) -> tuple[dict, list[str]]:
    """Terapkan perubahan {"jadwal.jam_tayang": "06:00", ...}. Kembalikan (profil baru, daftar ringkasan perubahan)."""
    if kid not in terhubung():
        raise ValueError("channel tidak terhubung")
    p = baca(kid)
    catatan = []
    for kunci, nilai in perubahan.items():
        if kunci not in BIDANG:
            raise ValueError(f"bidang '{kunci}' tidak bisa diubah (pilihan: {', '.join(BIDANG)})")
        v = BIDANG[kunci](nilai)
        bag, _, sub = kunci.partition(".")
        lama = p[bag][sub] if sub else p[bag]
        if lama == v:
            continue
        if sub:
            p[bag][sub] = v
        else:
            p[bag] = v
        tampil = ", ".join(v) if isinstance(v, list) else (str(v)[:80] + ("…" if len(str(v)) > 80 else ""))
        catatan.append(f"{kunci} → {tampil}")
    if p["jenis"] == "turunan" and not p["induk"]:
        raise ValueError("channel turunan wajib punya induk (jenis=turunan butuh induk=<nama channel>)")
    if p["induk"] == kid:
        raise ValueError("channel tidak bisa menjadi induk dirinya sendiri")
    if p["status"] == "aktif":
        kurang = [b for b, ok in (("niche/brief", p["jenis"] == "turunan" or p["konten"]["niche"] or p["konten"]["brief"]),
                                   ("hari produksi", p["jadwal"]["hari"])) if not ok]
        if kurang:
            raise ValueError(f"belum bisa diaktifkan, lengkapi dulu: {', '.join(kurang)}")
    if any(k.startswith("riset_jam.") for k in perubahan):
        p["riset_jam"]["tanggal"] = dt.date.today().isoformat()
    ig = p["instagram"]
    if ig["aktif"] and not ig["akun"]:
        raise ValueError("pilih dulu akun Instagram sebelum mengaktifkan posting Instagram")
    # Bos 2026-11-26: satu akun Instagram boleh dipakai beberapa channel (fleksibel)
    if any(c.startswith("instagram.aktif") for c in catatan) and ig["aktif"]:
        ig["aktif_sejak"] = dt.datetime.now().isoformat(timespec="seconds")  # video yang disetujui sebelum ini tidak diposting
    fb = p["facebook"]   # satu Halaman boleh dipakai beberapa channel
    if fb["aktif"] and not fb["akun"]:
        raise ValueError("pilih dulu Halaman Facebook sebelum mengaktifkan posting Facebook")
    if any(c.startswith("facebook.aktif") for c in catatan) and fb["aktif"]:
        fb["aktif_sejak"] = dt.datetime.now().isoformat(timespec="seconds")
    if catatan:
        p["diubah"] = dt.datetime.now().isoformat(timespec="seconds")
        p["diubah_oleh"] = oleh
        _tulis(kid, p)
        tulis_ringkasan()
        try:  # semua karyawan tahu lewat jurnal tim (ingatan bersama chat & produksi)
            import importlib
            import sys
            sys.path.insert(0, str(konf.KODE_CHAT))
            importlib.import_module("kantor_chat").jurnal(
                "Raka", f"Profil channel {p['nama']} diubah oleh {oleh}: " + "; ".join(catatan))
        except Exception:
            pass
    return p, catatan


def _nama_ig(ig: str) -> str:
    try:
        return "@" + json.loads((konf.rahasia("instagram") / "akun" / ig / "info.json").read_text(encoding="utf-8"))["username"]
    except Exception:
        return ig


def _nama_fb(pid: str) -> str:
    try:
        return json.loads((konf.rahasia("facebook") / "akun" / pid / "info.json").read_text(encoding="utf-8"))["nama"]
    except Exception:
        return pid


def tulis_ringkasan() -> str:
    """docs/channel.md — dibaca semua karyawan (konteks chat & produksi)."""
    baris = ["# Channel Kantor (otomatis dari Profil Channel — JANGAN diedit manual)", "",
             "Sumber kebenaran tentang channel: status, isi video, target penonton, suara, dan jadwal. Diubah oleh Bos "
             "(panel web) atau Raka (`kantor kanal atur`). Channel berstatus draf/jeda TIDAK diproduksi.", ""]
    semua = daftar()
    nama = {p["id"]: p["nama"] for p in semua}
    for p in semua:
        j, k, t, s, r = p["jadwal"], p["konten"], p["target"], p["suara"], p["riset_jam"]
        hari = "setiap hari" if len(j["hari"]) == 7 else ", ".join(NAMA_HARI[h] for h in j["hari"]) or "-"
        baris += [
            f"## {p['nama']} ({p['handle'] or p['id']}){' — channel utama' if p['utama'] else ''}",
            f"- Status: **{p['status'].upper()}** · urutan produksi ke-{j['urutan']} · persetujuan: {j['persetujuan']}",
            f"- Jenis: {'turunan dari ' + nama.get(p['induk'], str(p['induk'])) + ' (topik & gambar ikut induk, naskah diadaptasi)' if p['jenis'] == 'turunan' else 'konten baru'}"
            f" · bahasa: {'Indonesia' if p['bahasa'] == 'id' else 'Inggris'}",
            f"- Target: {t['negara']} · zona {t['zona']} · penonton {t['penonton']}",
            f"- Jadwal: produksi {hari} mulai {j['jam_produksi']} WIB · tayang {j['jam_tayang']} WIB",
            f"- Riset jam tayang: {r['rekomendasi'] + ' WIB' if r['rekomendasi'] else 'belum ada'}"
            + (f" ({r['jam_lokal']}) oleh {r['oleh']} {r['tanggal'] or ''} — {r['alasan'][:300]}" if r["rekomendasi"] else ""),
            f"- Video: {k['format']} · mesin {'Animation Studio (' + k['gaya_studio'] + ')' if k['mesin'] == 'studio' else 'kartun Remotion'} · {k['durasi']} · niche: {k['niche'] or ('(ikut induk)' if p['jenis'] == 'turunan' else '(belum diisi)')}",
        ]
        for lbl, v in (("Gaya cerita", k["gaya_cerita"]), ("Gaya visual", k["gaya_visual"]), ("Hindari", k["hindari"])):
            if v:
                baris.append(f"- {lbl}: {v}")
        baris.append(f"- Suara: {s['mesin']} · {s['voice']}{' · ' + s['catatan'] if s['catatan'] else ''}")
        ig = p.get("instagram") or {}
        if ig.get("akun"):
            baris.append(f"- Instagram Reels: {'AKTIF' if ig.get('aktif') else 'nonaktif'} · akun {_nama_ig(ig['akun'])} · posting "
                         + ("di jam tayang" if ig.get("waktu") == "jam_tayang" else "langsung setelah ✅ Bos"))
        fb = p.get("facebook") or {}
        if fb.get("akun"):
            baris.append(f"- Facebook: {'AKTIF' if fb.get('aktif') else 'nonaktif'} · Halaman {_nama_fb(fb['akun'])} · posting "
                         + ("di jam tayang" if fb.get("waktu") == "jam_tayang" else "langsung setelah ✅ Bos"))
        baris.append("")
    teks = "\n".join(baris)
    DOCS.mkdir(parents=True, exist_ok=True)
    RINGKASAN.write_text(teks, encoding="utf-8")
    return teks


def jadwal_hari(tgl: dt.date) -> list[dict]:
    """Channel aktif yang diproduksi pada tanggal itu, sesuai urutan."""
    h = HARI[tgl.weekday()]
    return [p for p in daftar() if p["status"] == "aktif" and h in p["jadwal"]["hari"]]


if __name__ == "__main__":
    print(tulis_ringkasan())


def kode(prof: dict) -> str:
    """Kode pendek channel untuk nama file/slug (dari @handle), mis. 'channelkeduaid'."""
    return re.sub(r"[^a-z0-9]", "", (prof.get("handle") or prof["id"]).lower())[:24] or prof["id"].lower()


def turunan_dari(kid: str) -> list[dict]:
    """Channel turunan aktif dari channel induk ini (urut)."""
    return [p for p in daftar() if p["jenis"] == "turunan" and p["induk"] == kid and p["status"] == "aktif"]
