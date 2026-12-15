"""pengaturan.py — pengaturan kantor yang diatur dari panel (bukan dari kode): model AI per karyawan, suara cadangan.

Disimpan di ~/kantor-ai/docs/pengaturan.json. Dibaca langsung oleh kantor_chat.py (model saat chat & bekerja) dan
tts.py (cadangan ElevenLabs) — tanpa restart layanan.
"""
from __future__ import annotations

import copy
import datetime as dt
import json
from pathlib import Path

import konfigurasi as konf  # noqa: E402

HOME = konf.DATA
FILE = konf.TIM / "docs/pengaturan.json"
MODEL = {"haiku": "Hemat (Haiku)", "sonnet": "Seimbang (Sonnet)", "opus": "Terbaik (Opus)"}
DASAR = {
    "tim": {},  # {"<staff_id>": {"model": "sonnet"}}
    "umum": {"persetujuan": "manual",   # manual = Bos menekan ✅ tiap video · otomatis = lolos QC Laras → langsung dijadwalkan
             "hapus_hari": 7},          # video yang sudah tayang dihapus dari server setelah N hari (0 = tidak pernah)
    "suara": {"cadangan_elevenlabs": True,
              "eleven_en": ["nPczCjzI2devNBz1zQrb", "Brian, American"],
              "eleven_id": ["ns6yZ71lNARqZPl46Ccn", "Olish, Indonesia"]},
}


def baca() -> dict:
    try:
        isi = json.loads(FILE.read_text(encoding="utf-8"))
    except Exception:
        isi = {}
    out = copy.deepcopy(DASAR)
    for k, v in isi.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k].update(v)
        else:
            out[k] = v
    return out


def simpan(isi: dict) -> None:
    FILE.parent.mkdir(parents=True, exist_ok=True)
    isi = dict(isi, diubah=dt.datetime.now().isoformat(timespec="seconds"))
    tmp = FILE.with_suffix(".baru")
    tmp.write_text(json.dumps(isi, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(FILE)


def model_staf(staff_id: str, bawaan: str) -> str:
    return (baca()["tim"].get(staff_id) or {}).get("model") or bawaan


def atur_model(staff_id: str, model: str) -> None:
    if model not in MODEL and not model.startswith("claude-"):
        raise ValueError(f"model tidak dikenal (pilih: {', '.join(MODEL)})")
    isi = baca()
    isi["tim"].setdefault(staff_id, {})["model"] = model
    simpan(isi)


def atur_umum(data: dict) -> None:
    isi = baca()
    u = isi["umum"]
    if "persetujuan" in data:
        if data["persetujuan"] not in ("manual", "otomatis"):
            raise ValueError("persetujuan harus 'manual' atau 'otomatis'")
        u["persetujuan"] = data["persetujuan"]
    if "hapus_hari" in data:
        n = int(data["hapus_hari"])
        if not 0 <= n <= 365:
            raise ValueError("hapus_hari harus 0–365")
        u["hapus_hari"] = n
    simpan(isi)


def akan_otomatis(qa: str) -> bool:
    """Apakah video dengan hasil QC ini akan disetujui otomatis (tanpa menunggu ✅ Bos)?"""
    return baca()["umum"].get("persetujuan") == "otomatis" and qa == "LOLOS"


def persetujuan_otomatis(slug: str, qa: str, log=print) -> bool:
    """Mode otomatis + QC Laras LOLOS → disetujui atas nama Bos & dijadwalkan tayang (jalur sama dengan tombol ✅)."""
    import os
    if not akan_otomatis(qa):
        return False
    import subprocess
    pipe = Path(__file__).resolve().parent
    # Ditunggu sampai unggahan selesai (bukan proses latar): pemanggilnya layanan systemd oneshot (slot/harian) yang
    # mematikan semua proses anaknya begitu skrip utama selesai — unggahan latar dulu ikut terbunuh.
    log(f"   persetujuan otomatis: {slug} lolos QC → disetujui, mengunggah ke YouTube…")
    try:
        with (konf.OUTPUT / slug / "persetujuan-otomatis.log").open("a", encoding="utf-8") as lf:
            r = subprocess.run([konf.PYTHON, "-u", str(pipe / "putuskan.py"), slug, "setuju"], cwd=pipe, stdout=lf,
                               stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, timeout=1800,
                               env=dict(os.environ, KANTOR_LEWAT="persetujuan otomatis (QC Laras lolos)", KANTOR_TUNGGU="1"))
        log(f"   persetujuan otomatis: {slug} selesai (kode {r.returncode})")
    except Exception as e:
        log(f"   persetujuan otomatis: {slug} GAGAL ({e}) — lihat persetujuan-otomatis.log")
    return True


def cadangan_suara(bahasa: str) -> tuple[str, str] | None:
    """(voice_id, nama) ElevenLabs untuk bahasa itu, atau None bila cadangan dimatikan."""
    s = baca()["suara"]
    if not s.get("cadangan_elevenlabs", True):
        return None
    v = s.get(f"eleven_{bahasa}") or s.get("eleven_en")
    return (v[0], v[1]) if v else None


def atur_suara(data: dict) -> None:
    isi = baca()
    s = isi["suara"]
    if "cadangan_elevenlabs" in data:
        s["cadangan_elevenlabs"] = bool(data["cadangan_elevenlabs"])
    for k in ("eleven_en", "eleven_id"):
        if data.get(k):
            v = data[k]
            if not (isinstance(v, list) and len(v) == 2 and all(isinstance(x, str) and x for x in v)):
                raise ValueError(f"{k} harus [voice_id, nama]")
            s[k] = v
    simpan(isi)
