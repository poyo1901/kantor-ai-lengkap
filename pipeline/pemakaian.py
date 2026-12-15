"""pemakaian.py — catatan pemakaian kuota (Claude, Gemini, YouTube) untuk halaman Kuota & Kesehatan.

Paket Claude Pro tidak punya API sisa kuota, jadi setiap panggilan karyawan dicatat sendiri (token, model, biaya setara
API, siapa) beserta kejadian "kena limit". File: ~/kantor-output/pemakaian-YYYY-MM.jsonl (satu baris per kejadian).
Pencatatan TIDAK boleh mengganggu pekerjaan — semua galat ditelan.
"""
from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

import konfigurasi as konf  # noqa: E402

OUT = konf.OUTPUT


def _file(t: dt.datetime | None = None) -> Path:
    return OUT / f"pemakaian-{(t or dt.datetime.now()):%Y-%m}.jsonl"


def catat(jenis: str, **data) -> None:
    try:
        baris = {"waktu": dt.datetime.now().isoformat(timespec="seconds"), "jenis": jenis, **data}
        with _file().open("a", encoding="utf-8") as f:
            f.write(json.dumps(baris, ensure_ascii=False) + "\n")
    except Exception:
        pass


def catat_claude(staf: str, data: dict, sumber: str = "") -> None:
    """Dari keluaran JSON `claude -p` (usage, total_cost_usd, modelUsage)."""
    try:
        u = data.get("usage") or {}
        catat("claude", staf=staf, sumber=sumber, model=",".join((data.get("modelUsage") or {}).keys()) or None,
              masuk=int(u.get("input_tokens") or 0), keluar=int(u.get("output_tokens") or 0),
              cache=int(u.get("cache_read_input_tokens") or 0) + int(u.get("cache_creation_input_tokens") or 0),
              biaya=round(float(data.get("total_cost_usd") or 0), 4), detik=round((data.get("duration_ms") or 0) / 1000),
              langkah=data.get("num_turns"), galat=bool(data.get("is_error")))
    except Exception:
        pass


def baca(sejak: dt.datetime) -> list[dict]:
    hasil = []
    bulan = {sejak.strftime("%Y-%m"), dt.datetime.now().strftime("%Y-%m")}
    for b in sorted(bulan):
        f = OUT / f"pemakaian-{b}.jsonl"
        if not f.is_file():
            continue
        for baris in f.read_text(encoding="utf-8", errors="replace").splitlines():
            try:
                r = json.loads(baris)
                if dt.datetime.fromisoformat(r["waktu"]) >= sejak:
                    hasil.append(r)
            except Exception:
                continue
    return hasil
