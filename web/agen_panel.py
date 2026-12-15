"""Panel agen di halaman Alur Kerja (keputusan Bos 2026-11-21): Lihat hasil · Log · Chat langsung di halaman alur.

- hasil(simpul)  → keluaran nyata hari ini per channel (naskah, suara, film, foto, kemasan, QC, keputusan, unggahan)
- log(simpul)    → jurnal kerja pribadi agen / log sistem
- chat per agen  → percakapan tersimpan per agen (file jsonl) + SESI Claude sendiri per agen (--resume), jadi tiap agen
                   ingat obrolannya dengan Bos. "Sesi baru" mengarsipkan percakapan lama & memulai sesi baru.
"""
from __future__ import annotations

import datetime as dt
import json
import re
import threading
import time
from pathlib import Path

import konfigurasi as konf
import kantor_chat as kc

OUT = konf.OUTPUT
TEAM = konf.TIM
CHAT_DIR = konf.rahasia("chat") / "panel"
SIMPUL_WS = {"raka": "raka", "dimas": "dimas", "sekar": "sekar", "uji": "laras", "qc": "laras", "bayu": "bayu",
             "nadia": "nadia", "yoga": "yoga", "tari": "tari"}
MEDIA_EXT = {".mp4", ".wav", ".mp3", ".jpg", ".jpeg", ".png", ".webp"}
_kunci = threading.Lock()
_mengetik: dict[str, float] = {}


def _rj(p: Path, default=None):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return default


def _url(p: Path) -> str | None:
    try:
        rel = p.resolve().relative_to(OUT.resolve())
    except Exception:
        return None
    return "/kantor-api/berkas/" + str(rel).replace("\\", "/")


def berkas(rel: str) -> Path | None:
    """Berkas media di folder produksi (hanya jenis media, tidak boleh keluar dari folder output)."""
    p = (OUT / rel).resolve()
    try:
        p.relative_to(OUT.resolve())
    except ValueError:
        return None
    return p if p.is_file() and p.suffix.lower() in MEDIA_EXT else None


def _sub(d: Path) -> Path | None:
    return next((s for s in (d / "short", d / "panjang") if (s / "dialog.json").is_file()), None)


def _naskah(dlg: dict) -> str:
    """Susun ulang naskah dari waktu-per-kata: satu baris per kalimat, diawali nama tokoh bila berganti."""
    baris, kini, siapa = [], [], None
    for w in dlg.get("words") or []:
        if kini and (w.get("sentence") != kini[0].get("sentence")):
            baris.append((kini[0].get("siapa"), " ".join(x["text"] for x in kini)))
            kini = []
        kini.append(w)
    if kini:
        baris.append((kini[0].get("siapa"), " ".join(x["text"] for x in kini)))
    teks = []
    for s, t in baris:
        teks.append(f"{s.upper()}: {t}" if s and s != siapa and s != "narator" else t)
        siapa = s
    return "\n".join(teks)


def hasil(simpul: str, kanal: list[dict]) -> list[dict]:
    """Daftar kartu hasil per channel. Tiap item: {jenis: teks|audio|video|gambar|tautan|info, label, isi/url}."""
    keluar = []
    for k in kanal:
        slug, tgl = k["slug"], None
        if not (OUT / slug).is_dir():  # belum diproduksi hari ini → tampilkan hasil terakhir channel ini
            lama = sorted(d.name for d in OUT.glob(f"20*{slug[10:]}") if d.is_dir() and d.name < slug)
            if not lama:
                continue
            slug, tgl = lama[-1], lama[-1][8:10] + "/" + lama[-1][5:7]
        d = OUT / slug
        sub = _sub(d)
        pak = next((OUT / f"{slug}{a}" for a in ("-panjang", "-b1") if (OUT / f"{slug}{a}" / "publikasi.json").is_file()), None)
        pub = _rj(pak / "publikasi.json", {}) if pak else {}
        yt = _rj(pak / "youtube.json", {}) if pak else {}
        item: list[dict] = []
        if simpul == "sekar" and sub:
            item.append({"jenis": "teks", "label": "Naskah", "isi": _naskah(_rj(sub / "dialog.json", {}))})
        elif simpul == "uji":
            nl = _rj(d / "naskah-lolos.json")
            if nl:
                item.append({"jenis": "info", "label": "Uji baca", "isi": f"Lolos pada percobaan ke-{nl.get('uji')} · {str(nl.get('lolos', ''))[11:16]}"})
        elif simpul == "dimas":
            run = _rj(d / "run.json", {}) or {}
            if run.get("topik"):
                item.append({"jenis": "info", "label": "Topik", "isi": run["topik"]})
            for nama, b in (_rj(d / "bukti.json", {}) or {}).items():
                if not b:
                    continue
                f = next((p for p in (d / "bukti" / b.get("file", ""), d / b.get("file", "")) if b.get("file") and p.is_file()), None)
                item.append({"jenis": "gambar", "label": f"{b.get('label') or nama} · {b.get('lisensi', '')}"
                             + (" · ilustrasi" if b.get("jenis") == "ilustrasi" else ""), "url": _url(f) if f else b.get("url"),
                             "tautan": b.get("halaman")})
        elif simpul == "bayu" and sub:
            if (sub / "narasi.wav").is_file():
                item.append({"jenis": "audio", "label": "Suara lengkap", "url": _url(sub / "narasi.wav")})
            tokoh = sorted({f.stem.split("-")[1] for f in sub.glob("tokoh-*.wav")})
            if tokoh:
                item.append({"jenis": "info", "label": "Suara tokoh", "isi": ", ".join(tokoh)})
        elif simpul == "nadia":
            vid = next((p for p in (d / "short-pratinjau.mp4", d / "panjang-pratinjau.mp4", d / "short.mp4", d / "panjang.mp4") if p.is_file()), None) \
                or (pak / "video.mp4" if pak and (pak / "video.mp4").is_file() else None)
            if vid:
                item.append({"jenis": "video", "label": "Film", "url": _url(vid)})
            th = next((p for p in (d / "thumbnail.jpg", pak / "thumbnail.jpg" if pak else d / "-") if p.is_file()), None)
            if th:
                item.append({"jenis": "gambar", "label": "Thumbnail", "url": _url(th)})
        elif simpul == "yoga" and pub:
            item.append({"jenis": "info", "label": "Judul", "isi": pub.get("judul", "")})
            item.append({"jenis": "teks", "label": "Deskripsi", "isi": (pub.get("deskripsi") or "")[:1500]})
            if pub.get("tags"):
                item.append({"jenis": "info", "label": "Tags", "isi": ", ".join(pub["tags"])})
            if pak and (pak / "thumbnail.jpg").is_file():
                item.append({"jenis": "gambar", "label": "Thumbnail" + (f" · YouTube: {yt.get('thumbnail')}" if yt.get("thumbnail") else ""), "url": _url(pak / "thumbnail.jpg")})
        elif simpul == "qc":
            cq = _rj(d / "catatan-qc.json", {}) or {}
            catat = [str(c) for v in cq.values() for c in (v or [])]
            item.append({"jenis": "info", "label": "Hasil QC", "isi": (pub.get("catatan") or ("Lolos" if not catat else "Lolos dengan catatan")) if (pub or cq) else "Belum diperiksa"})
            for c in catat[:8]:
                item.append({"jenis": "info", "label": "Catatan", "isi": c})
        elif simpul == "setuju":
            kep = (k.get("persetujuan") or {}) if not tgl else {"keputusan": (_rj(pak / "keputusan.json", {}) or {}).get("keputusan") if pak else None,
                                                             "keputusan_waktu": (_rj(pak / "keputusan.json", {}) or {}).get("waktu") if pak else None,
                                                             "lewat": (_rj(pak / "keputusan.json", {}) or {}).get("lewat") if pak else None}
            item.append({"jenis": "info", "label": "Keputusan", "isi": (f"{kep.get('keputusan')} · {kep.get('keputusan_waktu') or ''}"
                         + (f" · {kep.get('lewat')}" if kep.get("lewat") else "")) if kep.get("keputusan") else "Belum ada keputusan"})
        elif simpul == "unggah":
            if yt.get("url"):
                item.append({"jenis": "tautan", "label": "YouTube", "isi": yt["url"], "url": yt["url"]})
                item.append({"jenis": "info", "label": "Status", "isi": f"{yt.get('status', '-')} · tayang {k.get('tayang') or '-'} · {yt.get('views', 0)} views"})
            else:
                item.append({"jenis": "info", "label": "Status", "isi": "Belum diunggah"})
        if item:
            keluar.append({"kanal": k["slot"], "nama": k["nama"] + (f" · hasil {tgl}" if tgl else ""),
                           "judul": (pub or {}).get("judul") or (None if tgl else k.get("judul") or k.get("topik")), "item": item})
    if simpul in ("raka", "tari", "jadwal"):
        if simpul == "raka":
            fs = sorted((TEAM / "raka/catatan/rencana").glob("*/jadwal-*.md"), key=lambda f: f.name)
            fs = [f for f in fs if f.name == fs[-1].name] if fs else []
        elif simpul == "tari":
            fs = sorted((TEAM / "tari/catatan/analisis").glob("*.md"), key=lambda f: f.stat().st_mtime)[-1:]
        else:
            fs = []
            log = OUT / f"harian-{dt.date.today().isoformat()}.log"
            keluar.append({"kanal": None, "nama": "Pemicu hari ini", "judul": None,
                           "item": [{"jenis": "teks", "label": "Log penjadwal", "isi": "\n".join(log.read_text(encoding="utf-8", errors="replace").splitlines()[-40:]) if log.is_file() else "Belum ada"}]})
        for f in fs:
            keluar.append({"kanal": None, "nama": f.parent.name if simpul == "raka" else f.stem, "judul": f.name,
                           "item": [{"jenis": "teks", "label": f.name, "isi": f.read_text(encoding="utf-8", errors="replace")[:4000]}]})
    return keluar


_EMOJI = re.compile("[🀀-🫿☀-➿⬀-⯿️‍]+")


def _bersih(l: str) -> str:
    """Panel tanpa emoji (aturan tampilan web)."""
    return " ".join(_EMOJI.sub("", l).split())


def log(simpul: str, n: int = 80) -> list[str]:
    ws = SIMPUL_WS.get(simpul)
    if ws:
        st = kc.BY_ID.get(ws)
        teks = kc._tail(kc.jurnal_file(st), n)
        return [_bersih(l[2:]) for l in reversed(teks.splitlines())] if teks else []
    kata = {"jadwal": ("produksi", "jadwal", "slot", "dijeda", "menjalankan"), "setuju": ("setuju", "tolak", "persetujuan", "keputusan"),
            "unggah": ("unggah", "youtube", "tayang", "thumbnail")}.get(simpul, ())
    semua = kc._tail(kc.JURNAL_TIM, 400).splitlines()
    return [_bersih(l[2:]) for l in reversed(semua) if any(x in l.lower() for x in kata)][:n]


# ------------------------------------------------------------------ chat per agen (sesi masing-masing)
def _f(ws: str) -> Path:
    return CHAT_DIR / f"{ws}.jsonl"


def _sesi(ws: str) -> Path:
    return CHAT_DIR / f"{ws}.sesi"


def _ws(simpul: str) -> str:
    ws = SIMPUL_WS.get(simpul)
    if not ws or ws not in kc.BY_ID:
        raise ValueError("agen ini tidak bisa diajak chat")
    return ws


def chat(simpul: str) -> dict:
    return _baca(_ws(simpul))


def _baca(ws: str) -> dict:
    pesan = []
    if _f(ws).is_file():
        for l in _f(ws).read_text(encoding="utf-8").splitlines()[-200:]:
            try:
                pesan.append(json.loads(l))
            except Exception:
                pass
    return {"agen": kc.BY_ID[ws].name, "pesan": pesan, "mengetik": time.time() - _mengetik.get(ws, 0) < 900 and ws in _mengetik,
            "sesi": _sesi(ws).is_file()}


def _tambah(ws: str, dari: str, teks: str) -> None:
    CHAT_DIR.mkdir(parents=True, exist_ok=True)
    with _kunci, _f(ws).open("a", encoding="utf-8") as f:
        f.write(json.dumps({"dari": dari, "teks": teks, "waktu": dt.datetime.now().isoformat(timespec="seconds")}, ensure_ascii=False) + "\n")


def _balas(ws: str, teks: str) -> None:
    st = kc.BY_ID[ws]
    try:
        riwayat = _baca(ws)["pesan"][-12:-1]
        hist = "\n".join(f"{'Bos' if p['dari'] == 'bos' else st.name}: {p['teks'][:600]}" for p in riwayat) or "(belum ada)"
        system, prompt = kc.build_prompt(st, hist, [teks])
        prompt = prompt.replace("Riwayat chat kantor terbaru", "Riwayat chat pribadimu dengan Bos di panel Alur Kerja")
        cmd, workdir = kc.build_cmd(st, system, prompt)
        sid = _sesi(ws).read_text().strip() if _sesi(ws).is_file() else ""
        batas = kc.MANAGER_TIMEOUT if ws == "raka" else kc.CLAUDE_TIMEOUT
        try:
            data = kc._jalankan(cmd + (["--resume", sid] if sid else []), workdir, [teks], batas, st.name)
        except RuntimeError as e:
            if not sid or "limit" in str(e).lower():
                raise
            data = kc._jalankan(cmd, workdir, [teks], batas, st.name)
        if data.get("session_id"):
            _sesi(ws).write_text(data["session_id"])
        jawab = (data.get("result") or "").strip() or "Siap Bos."
        _tambah(ws, "agen", jawab)
        kc.jurnal(st.name, f"(chat panel) Bos: {teks[:160]} → aku: {jawab[:220]}", pribadi_saja=True)
    except Exception as e:  # noqa: BLE001
        _tambah(ws, "agen", kc.friendly_error(e))
    finally:
        _mengetik.pop(ws, None)


def kirim(simpul: str, teks: str) -> dict:
    ws = _ws(simpul)
    teks = " ".join(str(teks).split()) if "\n" not in str(teks) else str(teks).strip()
    if not teks:
        raise ValueError("pesan kosong")
    if ws in _mengetik:
        raise ValueError(f"{kc.BY_ID[ws].name} masih membalas pesan sebelumnya")
    _tambah(ws, "bos", teks[:4000])
    _mengetik[ws] = time.time()
    threading.Thread(target=_balas, args=(ws, teks[:4000]), daemon=True).start()
    return {"ok": True}


def sesi_baru(simpul: str) -> dict:
    ws = _ws(simpul)
    if ws in _mengetik:
        raise ValueError("tunggu balasan selesai dulu")
    cap = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    if _f(ws).is_file():
        (CHAT_DIR / "arsip").mkdir(parents=True, exist_ok=True)
        _f(ws).rename(CHAT_DIR / "arsip" / f"{ws}-{cap}.jsonl")
    _sesi(ws).unlink(missing_ok=True)
    return {"ok": True, "pesan": f"Sesi baru dengan {kc.BY_ID[ws].name} dimulai — percakapan lama diarsipkan"}
