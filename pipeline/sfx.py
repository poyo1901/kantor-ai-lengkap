"""sfx.py — pustaka efek suara (ElevenLabs Sound Effects) & musik latar untuk tahap Bayu.

- Efek suara dibuat SEKALI lalu disimpan di pustaka Bayu (`bayu/catatan/sfx/`) dan dipakai ulang di video berikutnya
  (semua channel). Kolom `paket` mencatat paket ElevenLabs saat efek dibuat: `free` = non-komersial & wajib kredit;
  paket berbayar (starter dst.) = berlisensi komersial.
- Paket Starter berbayar (2026-10-20, keputusan Bos: "jangan irit, simpan sebanyak-banyaknya"): efek lengkap per video,
  efek versi gratis otomatis dibuat ulang saat dipakai, dan `python sfx.py --perbarui-gratis` membuat ulang semuanya.
- Musik latar diambil dari `bayu/catatan/musik/<suasana>/*.mp3` (generator musik sendiri / lagu bebas royalti).

  python sfx.py --perbarui-gratis      buat ulang semua efek berpaket `free` dengan paket berbayar yang aktif
  python sfx.py --isi <file.json>      isi pustaka dari daftar [{"id","jenis","prompt"}, ...] (efek yang belum ada)
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

import konfigurasi as konf  # noqa: E402

HOME = konf.DATA
KEY_FILE = konf.rahasia("elevenlabs") / "api_key"
BAYU = konf.TIM / "bayu/catatan"
SFX_DIR = BAYU / "sfx"
MUSIK_DIR = BAYU / "musik"
SUASANA = ["tegang", "sedih", "ceria", "misterius", "heroik", "tenang"]
CREDITS_PER_SEC = 40           # perkiraan aman (terukur ±25 kredit/detik di akun Bos)
MAX_NEW_PER_RUN = 16           # efek baru per video (paket berbayar: lengkap, tidak diirit)
MAX_PER_SCENE = 4              # 1 latar + hingga 3 bunyi sekali per adegan
MIN_CREDITS_LEFT = 3000        # cadangan untuk revisi & keperluan lain bulan ini
DUR = {"latar": 6.0, "sekali": 3.0}


def slug(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:40] or "efek"


def index() -> dict:
    f = SFX_DIR / "index.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.is_file() else {}


def save_index(idx: dict) -> None:
    SFX_DIR.mkdir(parents=True, exist_ok=True)
    (SFX_DIR / "index.json").write_text(json.dumps(idx, ensure_ascii=False, indent=1), encoding="utf-8")
    rows = "\n".join(f"| {k} | {v['jenis']} | {v['durasi']} dtk | {v['prompt']} | {v['paket']} | {v['dibuat']} |" for k, v in sorted(idx.items()))
    (SFX_DIR / "DAFTAR.md").write_text(
        "# Pustaka Efek Suara\n\nDibuat pipeline lewat ElevenLabs Sound Effects. `paket: free` = non-komersial & wajib kredit "
        "ElevenLabs; paket berbayar (starter dst.) = berlisensi komersial, tanpa kewajiban kredit.\n\n"
        "| id | jenis | durasi | prompt | paket | dibuat |\n|---|---|---|---|---|---|\n" + rows + "\n", encoding="utf-8")


# Bos 2026-12-09: efek suara HANYA perpindahan kamera (whoosh/swish) + suara benda & suasana yang REALISTIS, pelan.
# Dilarang: bunyi kartun/komedi & bunyi emosi orang (sedih, sial, kecewa, kaget, tawa, tepuk tangan), ding/kilau ajaib, dentum dramatis.
TERLARANG_ID = re.compile(r"boing|kartun|buzzer|peluit|desah|dengus|menguap|perut|jilat|kantong-kosong|debat|gumam|kerumunan|tawa|"
                          r"tepuk|napas|detak-jantung|ding-ide|ding-terang|kilau|sinar-memancar|dentum|mesin-kasir|ufo|bebek|teriak|getar-kartun|sedih|sial|gagal|"
                          r"kecewa|seruput|kerucut-digigit|benar-")
TERLARANG_PROMPT = re.compile(r"comedic|sigh|laugh|groan|gasp|yawn|\bsad\b|trombone|\bfail|boing|slide whistle|jaw-drop|"
                              r"cheer|applau|heartbeat|magical|sparkle|eureka|whimsical|silly|grunt|slurp|wah-wah|buzzer|ka-ching", re.I)
VOLUME_MAKS = 0.3        # efek selalu jauh di bawah suara narator
VOLUME_LATAR = 0.18


def layak(cid: str, prompt: str = "") -> bool:
    """Efek boleh dipakai? (realistis: perpindahan kamera atau suara benda/suasana nyata)"""
    return not TERLARANG_ID.search(slug(cid)) and not TERLARANG_PROMPT.search(prompt or "")


def index_layak() -> dict:
    return {k: v for k, v in index().items() if layak(k, v.get("prompt", ""))}


def library_summary() -> str:
    """Daftar singkat untuk Sekar agar memakai ulang efek yang sudah ada (hanya efek realistis)."""
    idx = index_layak()
    return ", ".join(f"{k} ({v['jenis']})" for k, v in sorted(idx.items())) or "(masih kosong)"


def _api(path: str, body: dict | None = None) -> bytes:
    key = KEY_FILE.read_text().strip()
    req = urllib.request.Request(f"https://api.elevenlabs.io{path}", method="POST" if body is not None else "GET",
                                 data=json.dumps(body).encode() if body is not None else None,
                                 headers={"xi-api-key": key, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return r.read()
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"ElevenLabs HTTP {e.code}: {e.read().decode(errors='replace')[:200]}")


def subscription() -> dict:
    return json.loads(_api("/v1/user/subscription"))


class _Kuota:
    """Sisa kredit & paket aktif, dibaca sekali per pemanggilan."""
    def __init__(self):
        s = subscription()
        self.left = s["character_limit"] - s["character_count"]
        self.tier = s.get("tier", "?")

    @property
    def berbayar(self) -> bool:
        return self.tier not in ("free", "?")


def _buat(cid: str, jenis: str, prompt: str, tier: str, idx: dict) -> Path:
    audio = _api("/v1/sound-generation", {"text": prompt[:300], "duration_seconds": DUR[jenis], "prompt_influence": 0.45})
    SFX_DIR.mkdir(parents=True, exist_ok=True)
    f = SFX_DIR / f"{cid}.mp3"
    f.write_bytes(audio)
    idx[cid] = {"file": f.name, "prompt": prompt[:300], "jenis": jenis, "durasi": DUR[jenis], "paket": tier,
                "dibuat": dt.date.today().isoformat()}
    save_index(idx)
    return f


def ensure(cues: list[dict], log=print, batas_baru: int = MAX_NEW_PER_RUN) -> tuple[dict[str, Path], list[str]]:
    """Pastikan setiap efek ada di pustaka; buat yang belum ada (dan versi `free` dibuat ulang bila paket berbayar).
    Kembalikan (id → file, catatan)."""
    idx, notes, made = index(), [], 0
    out: dict[str, Path] = {}
    kuota: _Kuota | None = None
    for c in cues:
        cid = slug(c.get("id") or c.get("prompt", ""))
        ada = cid in idx and (SFX_DIR / idx[cid]["file"]).is_file()
        if ada and idx[cid].get("paket") != "free":
            out[cid] = SFX_DIR / idx[cid]["file"]
            continue
        if not KEY_FILE.is_file():
            if ada:
                out[cid] = SFX_DIR / idx[cid]["file"]
            else:
                notes.append(f"{cid}: API key ElevenLabs belum ada — dilewati")
            continue
        try:
            kuota = kuota or _Kuota()
        except Exception as e:
            notes.append(f"cek kuota gagal: {e}")
            if ada:
                out[cid] = SFX_DIR / idx[cid]["file"]
            continue
        if ada and not kuota.berbayar:  # versi gratis & masih paket gratis → pakai yang ada
            out[cid] = SFX_DIR / idx[cid]["file"]
            continue
        jenis = c.get("jenis") or (idx[cid]["jenis"] if ada else None)
        jenis = jenis if jenis in DUR else "latar"
        cost = int(DUR[jenis] * CREDITS_PER_SEC)
        if made >= batas_baru or kuota.left - cost < MIN_CREDITS_LEFT:
            if ada:
                out[cid] = SFX_DIR / idx[cid]["file"]
            notes.append(f"{cid}: {'versi lama dipakai' if ada else 'dilewati'} (batas efek baru per video / sisa kuota {kuota.left})")
            continue
        prompt = c.get("prompt") or (idx[cid]["prompt"] if ada else cid.replace("-", " "))
        try:
            out[cid] = _buat(cid, jenis, prompt, kuota.tier, idx)
        except Exception as e:
            notes.append(f"{cid}: gagal dibuat ({e})")
            if ada:
                out[cid] = SFX_DIR / idx[cid]["file"]
            continue
        made += 1
        kuota.left -= cost
        log(f"   efek suara {'diperbarui (berlisensi)' if ada else 'baru'}: {cid} ({jenis}, {DUR[jenis]:g} dtk)")
    return out, notes


def waktu_bunyi(scene: dict, words: list[dict], sentences: list[dict], kata: str | None, ke: int, jumlah: int) -> dict:
    """Waktu bunyi `sekali` dalam adegan: tepat di `kata` pemicu bila ditemukan, atau disebar merata (tidak menumpuk).
    Kembalikan {"t": detik dari awal video, "rel": posisi 0–1 dalam adegan (dipakai versi bahasa lain)}."""
    a = sentences[scene["kalimat"][0] - 1]["start"]
    b = sentences[scene["kalimat"][-1] - 1]["end"]
    t = None
    if kata:
        bersih = lambda s: re.sub(r"[^\w]", "", s.casefold())
        target = bersih(kata)
        for w in words:
            if a - 0.05 <= w["start"] <= b and target and bersih(w["text"]).startswith(target):
                t = max(a, w["start"] - 0.05)
                break
    if t is None:
        t = a + (b - a) * (ke / max(1, jumlah)) + (0.15 if ke == 0 else 0)
    return {"t": round(t, 2), "rel": round((t - a) / max(0.01, b - a), 3)}


def pick_music(mood: str, seed: str) -> Path | None:
    """Lagu untuk suasana (stabil per produksi). Cadangan: suasana 'tenang'."""
    for m in [mood, "tenang"]:
        files = sorted((MUSIK_DIR / m).glob("*.mp3")) if m else []
        if files:
            return files[int(hashlib.md5(seed.encode()).hexdigest(), 16) % len(files)]
    return None


def any_free(files: list[Path]) -> bool:
    idx = index()
    return any(idx.get(f.stem, {}).get("paket") == "free" for f in files)


if __name__ == "__main__":
    if len(sys.argv) >= 2 and sys.argv[1] == "--perbarui-gratis":
        lama = [{"id": k} for k, v in index().items() if v.get("paket") == "free"]
        print(f"{len(lama)} efek versi gratis akan dibuat ulang")
        hasil, cat = ensure(lama, batas_baru=len(lama) + 1)
        print("\n".join(cat) or "semua berhasil")
    elif len(sys.argv) == 3 and sys.argv[1] == "--isi":
        daftar = json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))
        hasil, cat = ensure(daftar, batas_baru=len(daftar) + 1)
        print(f"{len(hasil)} efek tersedia di pustaka")
        print("\n".join(cat))
    else:
        print(__doc__)
