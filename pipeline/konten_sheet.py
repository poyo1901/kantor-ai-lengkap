"""konten_sheet.py — alur konten dari Google Sheet milik Bos (perubahan pemilik, 2026-12-15).

Google Sheet "Content Pipeline - Riset Hook Caption" punya 3 tab:
  Input_Brief     brief konten (niche, platform, audience, tone, product_or_offer, extra_context, status)
  Prompt_Library  3 agen berurutan: riset_tren_naskah → spesialis_hook → caption_seo (system_prompt, user_prompt_template)
  Output          hasil: satu baris per brief per hari

Untuk setiap brief berstatus `ready`, ketiga agen dijalankan memakai Claude (langganan yang sama dengan tim) dan hasilnya
ditulis ke tab Output dengan status `draft`. Satu brief dijalankan paling banyak sekali sehari; status brief tidak diubah,
jadi brief `ready` terus berjalan tiap hari sampai Bos menggantinya (mis. `jeda`).

Membaca sheet: lewat Apps Script milik Bos (bila sudah dipasang), atau langsung bila sheet dibagikan "siapa saja yang punya link".
Menulis ke sheet: HANYA lewat Apps Script (templat/konten-sheet/Kode.gs). Tanpa Apps Script, hasil disimpan di
<output>/konten-sheet/ saja.

  python konten_sheet.py                 jalankan semua brief `ready` yang belum dijalankan hari ini (dipakai jadwal 07:00)
  python konten_sheet.py --kering        uji coba: jalankan agen, tampilkan hasil, JANGAN tulis ke sheet
  python konten_sheet.py --paksa         jalankan lagi walau hari ini sudah
  python konten_sheet.py --cek           hanya baca sheet & tampilkan brief/prompt (tanpa Claude)
  python konten_sheet.py --sheet <id>    pakai spreadsheet lain dari yang di kantor.toml

Pengaturan di kantor.toml:
  [konten_sheet]
  spreadsheet_id = "1A_9Ok…"     # dari tautan docs.google.com/spreadsheets/d/<id>/edit
  model = "sonnet"               # (opsional)
  # jam diatur di [jadwal] konten_sheet = "07:00"
URL Apps Script disimpan di <data>/.kantor-sheets/webapp.txt (tidak ikut git).
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import io
import json
import re
import subprocess
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

import konfigurasi as konf

RAHASIA = konf.rahasia("sheets")
WEBAPP = RAHASIA / "webapp.txt"
KERJA = konf.OUTPUT / "konten-sheet"
TERAKHIR = KERJA / "terakhir.json"
MODEL = str(konf.nilai("konten_sheet.model", "sonnet"))
URUTAN_AGEN = ["riset_tren_naskah", "spesialis_hook", "caption_seo"]
ALAT_AGEN = {"riset_tren_naskah": "WebSearch,WebFetch"}  # hanya agen riset yang boleh mencari di web
DILARANG = "Bash,Edit,Write,NotebookEdit,Task"
BATAS_DETIK = 20 * 60
NAMA_AGEN = {"riset_tren_naskah": "Agen riset", "spesialis_hook": "Agen hook", "caption_seo": "Agen caption"}


class Galat(Exception):
    pass


def log(teks: str) -> None:
    print(f"[{konf.sekarang():%H:%M:%S}] {teks}", flush=True)


# ---------- membaca & menulis sheet

def url_webapp() -> str | None:
    try:
        u = WEBAPP.read_text(encoding="utf-8").strip()
        return u if u.startswith("https://script.google.com/") else None
    except OSError:
        return None


def _ambil(url: str, data: bytes | None = None) -> bytes:
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"} if data else {})
    with urllib.request.urlopen(req, timeout=60) as r:  # Apps Script membalas 302 → urllib mengikuti dengan GET (memang begitu polanya)
        return r.read()


def _baris_ke_dict(baris: list[list[str]]) -> list[dict]:
    if not baris:
        return []
    kepala = [str(k).strip() for k in baris[0]]
    hasil = []
    for i, b in enumerate(baris[1:], start=2):
        d = {k: (str(b[j]).strip() if j < len(b) else "") for j, k in enumerate(kepala) if k}
        if any(d.values()):
            d["_baris"] = i
            hasil.append(d)
    return hasil


def _tab_publik(sheet_id: str, tab: str) -> list[dict]:
    url = (f"https://docs.google.com/spreadsheets/d/{sheet_id}/gviz/tq?tqx=out:csv&headers=1&sheet="
           f"{urllib.parse.quote(tab)}")
    try:
        teks = _ambil(url).decode("utf-8")
    except Exception as e:
        raise Galat(f"tab {tab} tidak bisa dibaca ({e}). Bagikan sheet sebagai 'siapa saja yang punya link' "
                    f"atau pasang Apps Script.") from e
    if teks.lstrip().startswith("<"):
        raise Galat(f"tab {tab} tidak bisa dibaca: sheet tidak dibagikan lewat link. Pasang Apps Script.")
    return _baris_ke_dict(list(csv.reader(io.StringIO(teks))))


def baca_sheet(sheet_id: str) -> tuple[list[dict], dict[str, dict]]:
    """→ (daftar brief, {nama agen: baris prompt})."""
    web = url_webapp()
    if web:
        data = json.loads(_ambil(web + "?aksi=baca").decode("utf-8"))
        if not data.get("ok"):
            raise Galat(f"Apps Script menolak: {data.get('pesan')}")
        brief, prompt = _baris_ke_dict(data["Input_Brief"]), _baris_ke_dict(data["Prompt_Library"])
    else:
        brief, prompt = _tab_publik(sheet_id, "Input_Brief"), _tab_publik(sheet_id, "Prompt_Library")
    pustaka = {p.get("agent", "").strip(): p for p in prompt if p.get("agent")}
    kurang = [a for a in URUTAN_AGEN if a not in pustaka]
    if kurang:
        raise Galat(f"Prompt_Library belum punya agen: {', '.join(kurang)}")
    return brief, pustaka


def tulis_output(baris: dict) -> bool:
    """Tambah satu baris di tab Output lewat Apps Script. False bila Apps Script belum dipasang."""
    web = url_webapp()
    if not web:
        return False
    data = json.loads(_ambil(web, json.dumps({"aksi": "tulis", "baris": baris}, ensure_ascii=False).encode("utf-8")))
    if not data.get("ok"):
        raise Galat(f"gagal menulis ke sheet: {data.get('pesan')}")
    return True


# ---------- agen

def isi_templat(templat: str, nilai: dict) -> str:
    return re.sub(r"\{\{\s*(\w+)\s*\}\}", lambda m: str(nilai.get(m.group(1), "")), templat)


def ambil_json(teks: str) -> dict:
    t = re.sub(r"^```(?:json)?\s*|\s*```$", "", teks.strip())
    try:
        return json.loads(t)
    except json.JSONDecodeError:
        a, b = t.find("{"), t.rfind("}")
        if a >= 0 and b > a:
            return json.loads(t[a:b + 1])
        raise


def jalankan_claude(agen: str, system: str, prompt: str) -> dict:
    import kuota
    import pemakaian
    cmd = [konf.CLAUDE_BIN, "-p", "--model", MODEL, "--output-format", "json", "--append-system-prompt", system,
           "--disallowedTools", DILARANG]
    if agen in ALAT_AGEN:
        cmd += ["--allowedTools", ALAT_AGEN[agen]]
    KERJA.mkdir(parents=True, exist_ok=True)
    for _ in range(4):
        p = subprocess.run(cmd, input=prompt, cwd=KERJA, capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=BATAS_DETIK)
        try:
            data = json.loads(p.stdout)
        except json.JSONDecodeError:
            teks = (p.stderr or p.stdout)[-300:]
            if kuota.adalah_limit(teks) and kuota.tunggu(teks, NAMA_AGEN[agen], log):
                continue
            raise Galat(f"{NAMA_AGEN[agen]}: keluaran claude tidak valid (exit {p.returncode}) {teks}")
        pemakaian.catat_claude(NAMA_AGEN[agen], data, "konten-sheet")
        if data.get("is_error"):
            teks = str(data.get("result") or data.get("subtype"))
            if kuota.adalah_limit(teks) and kuota.tunggu(teks, NAMA_AGEN[agen], log):
                continue
            raise Galat(f"{NAMA_AGEN[agen]}: {teks[:300]}")
        return data
    raise Galat("kuota Claude masih habis setelah beberapa kali menunggu")


def jalankan_agen(agen: str, baris_prompt: dict, nilai: dict) -> dict:
    system = baris_prompt.get("system_prompt", "")
    prompt = isi_templat(baris_prompt.get("user_prompt_template", ""), nilai)
    kunci = [k.strip() for k in baris_prompt.get("expected_json_keys", "").split(",") if k.strip()]
    for coba in range(2):
        t0 = time.time()
        data = jalankan_claude(agen, system, prompt)
        try:
            hasil = ambil_json(data.get("result") or "")
        except (json.JSONDecodeError, ValueError):
            hasil = None
        hilang = [k for k in kunci if not (hasil or {}).get(k)]
        if hasil is not None and not hilang:
            log(f"   {NAMA_AGEN[agen]} selesai ({time.time() - t0:.0f} dtk)")
            return {k: (v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)) for k, v in hasil.items()}
        log(f"   {NAMA_AGEN[agen]}: jawaban belum lengkap ({', '.join(hilang) or 'bukan JSON'}) — ulangi")
        prompt += "\n\nPENTING: jawab HANYA satu objek JSON valid dengan semua kunci: " + ", ".join(kunci)
    raise Galat(f"{NAMA_AGEN[agen]}: jawaban tetap bukan JSON lengkap")


def proses_brief(brief: dict, pustaka: dict) -> dict:
    nilai = {k: v for k, v in brief.items() if not k.startswith("_")}
    for agen in URUTAN_AGEN:
        nilai.update(jalankan_agen(agen, pustaka[agen], nilai))
    return nilai


# ---------- utama

def kunci_brief(b: dict) -> str:
    return f"{b.get('timestamp', '')}|{b.get('niche', '')}|{b.get('platform', '')}"


def baca_terakhir() -> dict:
    try:
        return json.loads(TERAKHIR.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}


def main() -> int:
    a = argparse.ArgumentParser(description="Alur konten dari Google Sheet: riset → hook → caption")
    a.add_argument("--sheet", help="ID spreadsheet (bawaan: [konten_sheet] spreadsheet_id di kantor.toml)")
    a.add_argument("--kering", action="store_true", help="jalankan agen tanpa menulis ke sheet")
    a.add_argument("--paksa", action="store_true", help="jalankan walau brief sudah dijalankan hari ini")
    a.add_argument("--cek", action="store_true", help="hanya baca sheet")
    x = a.parse_args()

    sheet_id = x.sheet or str(konf.nilai("konten_sheet.spreadsheet_id", "") or "")
    if not sheet_id:
        log("konten-sheet belum diatur ([konten_sheet] spreadsheet_id di kantor.toml) — tidak ada yang dikerjakan")
        return 0
    try:
        brief, pustaka = baca_sheet(sheet_id)
    except Galat as e:
        log(f"❌ {e}")
        return 2
    siap = [b for b in brief if b.get("status", "").strip().lower() == "ready"]
    log(f"Sheet terbaca: {len(brief)} brief ({len(siap)} ready), agen: {', '.join(pustaka)} · "
        f"penulisan: {'Apps Script' if url_webapp() else 'BELUM (hasil hanya disimpan lokal)'}")
    if x.cek:
        for b in siap:
            log(f"   baris {b['_baris']}: {b.get('niche')} · {b.get('platform')} · {b.get('audience')}")
        return 0

    hari = konf.sekarang().date().isoformat()
    terakhir = baca_terakhir()
    gagal = 0
    for b in siap:
        k = kunci_brief(b)
        if terakhir.get(k) == hari and not (x.paksa or x.kering):
            log(f"Brief baris {b['_baris']} sudah dijalankan hari ini — dilewati")
            continue
        run_id = f"{konf.sekarang():%Y%m%d-%H%M}-b{b['_baris']}"
        log(f"Brief baris {b['_baris']} ({b.get('niche')}) → run {run_id}")
        try:
            hasil = proses_brief(b, pustaka)
        except (Galat, subprocess.TimeoutExpired) as e:
            log(f"❌ {e}")
            gagal += 1
            continue
        baris = {**hasil, "timestamp": f"{konf.sekarang():%Y-%m-%d %H:%M}", "run_id": run_id, "status": "draft",
                 "notes": f"brief baris {b['_baris']} · model {MODEL}" + (" · uji coba" if x.kering else "")}
        KERJA.mkdir(parents=True, exist_ok=True)
        (KERJA / f"{run_id}.json").write_text(json.dumps(baris, ensure_ascii=False, indent=2), encoding="utf-8")
        if x.kering:
            log(f"Uji coba selesai — hasil di {KERJA / (run_id + '.json')} (tidak ditulis ke sheet)")
            print(json.dumps(baris, ensure_ascii=False, indent=2))
            continue
        try:
            ditulis = tulis_output(baris)
        except Exception as e:
            log(f"❌ hasil tersimpan lokal, tetapi gagal ditulis ke sheet: {e}")
            gagal += 1
            continue
        log("✅ ditulis ke tab Output" if ditulis else f"⚠️ Apps Script belum dipasang — hasil hanya di {KERJA}")
        terakhir[k] = hari
        TERAKHIR.write_text(json.dumps(terakhir, ensure_ascii=False), encoding="utf-8")
    return 1 if gagal else 0


if __name__ == "__main__":
    sys.exit(main())
