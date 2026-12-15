# 24 — Panel dan Server: Pantau dari Browser, Pulih dari Galat

> **Setelah bab ini kamu bisa:**
> - memasang **panel kendali** di browser: status channel, tonton video, setujui atau tolak, dan log;
> - memasang pembersih disk otomatis dan tahu cara **pulih** saat ada yang gagal.
>
> **Kenapa penting:** Setelah bab ini kantormu lengkap dan siap berjalan lama.
>
> **Untuk AI yang memandu:** setelah bab ini kantor pemakai sudah lengkap. Akhiri dengan ringkasan apa yang sudah ia
> bangun dan ingatkan cara pulih dari galat di bagian terakhir bab ini.

## Langkah

### 1. Panel kantor: `panel.py` dan `panel.html`

Panel adalah situs kecil di komputer kantor kamu sendiri. Dari satu halaman, kamu bisa melihat **setiap agen sedang
mengerjakan apa**, menonton dan menyetujui video, menyetujui usulan, mengubah pedoman dan topik, memulai produksi,
membaca laporan, dan melihat log. Tanpa terminal.

Panel hanya bisa dibuka dari komputer itu sendiri (alamat `127.0.0.1`). Tidak ada orang lain di internet yang bisa
membukanya.

Panel terdiri dari dua file: `panel.py` (program yang mengambil data dan menjalankan tombol) dan `panel.html`
(tampilannya). Tidak perlu memasang apa pun lagi.

::: jalur windows
```powershell
cd $HOME\kantor-mini
```
:::

::: jalur mac
```mac
cd ~/kantor-mini
```
:::

::: jalur vps
```bash
cd ~/kantor-mini
```
:::

::: jalur windows
```powershell
notepad panel.py
```
:::

::: jalur mac vps
```laptop
nano panel.py
```
:::

<!-- sisip: panel.py -->
```buat panel.py
"""panel.py — panel kantor di browser: dasbor semua channel, status setiap agen, tonton & setujui video, usulan,
pedoman, topik, mulai produksi, laporan, dan log. Tampilannya ada di panel.html.

Hanya bisa dibuka dari komputer ini (127.0.0.1). Dari laptop ke VPS: buka terowongan dulu
    ssh -i ~/.ssh/kantor_mini -L 8765:localhost:8765 ubuntu@1.2.3.4
lalu buka http://localhost:8765 di browser laptop.

    python panel.py
"""
import datetime as dt
import json
import mimetypes
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from agen import DIR
from persetujuan import opsi_kanal, semua_folder, setujui, status, tolak

PORT = 8765
KUNCI = DIR / "hasil" / ".produksi.lock"        # sama dengan jadwal.py: satu produksi pada satu waktu
AGEN = ["riset", "penulis", "suara", "video", "qc", "publisher", "analis", "manajer"]
# tahap produksi → file hasilnya, dan agen yang mengerjakannya
TAHAP = [("riset.md", "Riset", "mencari topik & fakta"), ("naskah.json", "Penulis", "menulis naskah"),
         ("kata.json", "Pengisi suara", "membuat suara"), ("visual.json", "Editor video", "merancang adegan"),
         ("video.mp4", "Editor video", "merender video"), ("qc.json", "Quality control", "memeriksa video"),
         ("publikasi.json", "Publisher", "menulis judul & deskripsi")]
ULANG = ["naskah", "suara", "video", "qc", "publikasi"]
berjalan: dict[str, subprocess.Popen] = {}     # produksi yang dimulai dari panel: {channel: proses}


def baca(f: Path, bawaan=None):
    try:
        return json.loads(f.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return bawaan


def teks(f: Path) -> str:
    return f.read_text(encoding="utf-8", errors="replace") if f.exists() else ""


def daftar_channel() -> list[tuple[str, Path]]:
    """[(nama, akar)] — 'utama' = channel di folder kantor-mini, lainnya = kanal/<nama>/."""
    k = [("utama", DIR)] + [(p.name, p) for p in sorted((DIR / "kanal").glob("*")) if (p / "config.json").exists()]
    return [(n, a) for n, a in k if (a / "config.json").exists()]


def akar(nama: str) -> Path | None:
    return dict(daftar_channel()).get(nama)


def rel(f: Path) -> str:
    return f.resolve().relative_to(DIR).as_posix()


def sedang_jalan(nama: str, folder: Path) -> bool:
    p = berjalan.get(nama)
    if p and p.poll() is None:
        return True
    if KUNCI.exists() and teks(KUNCI).strip() == nama and time.time() - KUNCI.stat().st_mtime < 5 * 3600:
        return True
    # dijalankan manual dari terminal: ada file yang berubah < 10 menit lalu dan belum selesai
    berkas = [f for f in folder.iterdir() if f.is_file()] if folder.exists() else []
    baru = berkas and time.time() - max(f.stat().st_mtime for f in berkas) < 600
    return bool(baru) and status(folder) == "diproduksi" and not (folder / "publikasi.json").exists()


def ringkas_folder(nama: str, f: Path) -> dict:
    pub, n, q = baca(f / "publikasi.json", {}), baca(f / "naskah.json", {}), baca(f / "qc.json", {})
    selesai = [(f / b).exists() for b, _, _ in TAHAP]
    aktif = None
    if sedang_jalan(nama, f):
        i = selesai.index(False) if False in selesai else len(TAHAP) - 1
        aktif = {"agen": TAHAP[i][1], "kerja": TAHAP[i][2]}
    return {"f": rel(f), "tanggal": f.name, "judul": pub.get("judul") or n.get("judul") or teks(f / "topik.txt").strip()[:80],
            "status": status(f), "tahap": selesai, "qc": q.get("hasil"), "putaran_qc": len(baca(f / "qc-riwayat.json", [])),
            "aktif": aktif, "youtube": baca(f / "youtube.json")}


def ringkasan() -> dict:
    hari = dt.date.today().isoformat()
    kanal = []
    for nama, a in daftar_channel():
        cfg = baca(a / "config.json", {})
        folder = sorted([f for f in (a / "hasil").glob("20*") if f.is_dir()], key=lambda f: f.name)[-8:] if (a / "hasil").exists() else []
        kanal.append({"nama": nama, "channel": cfg.get("channel", nama), "bahasa": cfg.get("bahasa", "Indonesia"),
                      "induk": cfg.get("induk", ""), "jam_produksi": cfg.get("jam_produksi", ""), "jam_tayang": cfg.get("jam_tayang", ""),
                      "persetujuan": cfg.get("persetujuan", "manual"), "jalan": sedang_jalan(nama, a / "hasil" / hari),
                      "hari_ini": ringkas_folder(nama, a / "hasil" / hari) if (a / "hasil" / hari).exists() else None,
                      "riwayat": [ringkas_folder(nama, f) for f in reversed(folder)]})
    usulan = [u for u in baca(DIR / "hasil" / "usulan.json", []) if u.get("status") == "menunggu"]
    lap = lambda pola: (sorted(DIR.glob(pola)) or [None])[-1]
    harian, analis = lap("hasil/laporan/harian-*.md"), lap("hasil/laporan/analis-*.md")
    return {"waktu": dt.datetime.now().strftime("%H:%M"), "kanal": kanal, "usulan": usulan,
            "menunggu": [rel(f) for f in semua_folder() if status(f) == "menunggu"],
            "laporan": {"harian": teks(harian) if harian else "", "analis": teks(analis) if analis else ""}}


def detail(f: Path) -> dict:
    return {"f": rel(f), "tanggal": f.name, "status": status(f), "channel": (opsi_kanal(f) or ["", "utama"])[1],
            "naskah": baca(f / "naskah.json", {}), "visual": baca(f / "visual.json", {}), "qc": baca(f / "qc.json", {}),
            "qc_riwayat": baca(f / "qc-riwayat.json", []), "publikasi": baca(f / "publikasi.json", {}),
            "youtube": baca(f / "youtube.json"), "keputusan": baca(f / "keputusan.json"), "riset": teks(f / "riset.md"),
            "video": (f / "video.mp4").exists(), "cuplikan": [rel(g) for g in sorted(f.glob("qc-*.jpg"))]}


def mulai_produksi(nama: str, ulang: str = "") -> str:
    a = akar(nama)
    if not a:
        return "Channel tidak ditemukan."
    if any(p.poll() is None for p in berjalan.values()) or (KUNCI.exists() and time.time() - KUNCI.stat().st_mtime < 5 * 3600):
        return "Masih ada produksi yang berjalan. Tunggu sampai selesai."
    KUNCI.parent.mkdir(exist_ok=True)
    KUNCI.write_text(nama, encoding="utf-8")
    perintah = [sys.executable, "produksi.py", *(["--kanal", nama] if nama != "utama" else []), *(["--ulang", ulang] if ulang else [])]
    (a / "hasil").mkdir(exist_ok=True)
    log = open(a / "hasil" / "log.txt", "a", encoding="utf-8")
    berjalan[nama] = subprocess.Popen(perintah, cwd=DIR, stdout=log, stderr=subprocess.STDOUT)

    def tunggu():
        berjalan[nama].wait()
        log.close()
        KUNCI.unlink(missing_ok=True)
    threading.Thread(target=tunggu, daemon=True).start()
    return f"Produksi {nama} dimulai" + (f" (ulang dari tahap {ulang})" if ulang else "") + ". Pantau di dasbor."


class Panel(BaseHTTPRequestHandler):
    def folder(self, r: str) -> Path | None:
        """Folder hasil dari parameter f — hanya folder hasil di dalam kantor-mini (mencegah membuka file lain)."""
        f = (DIR / r).resolve()
        return f if f in semua_folder() else None

    def kirim(self, isi, jenis: str = "application/json; charset=utf-8", kode: int = 200) -> None:
        data = isi if isinstance(isi, bytes) else (isi if isinstance(isi, str) else json.dumps(isi, ensure_ascii=False)).encode("utf-8")
        self.send_response(kode)
        self.send_header("Content-Type", jenis)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        u = urlparse(self.path)
        q = {k: v[0] for k, v in parse_qs(u.query).items()}
        if u.path == "/":
            return self.kirim((DIR / "panel.html").read_bytes(), "text/html; charset=utf-8")
        if u.path == "/api/ringkasan":
            return self.kirim(ringkasan())
        if u.path == "/api/video" and (f := self.folder(q.get("f", ""))):
            return self.kirim(detail(f))
        if u.path == "/api/topik" and (a := akar(q.get("k", ""))):
            return self.kirim({"isi": teks(a / "topik.txt")})
        if u.path == "/api/pedoman":
            return self.kirim({x: teks(DIR / "tim" / x / "pedoman.md") for x in AGEN})
        if u.path == "/api/log" and (a := akar(q.get("k", ""))):
            return self.kirim({"isi": "\n".join(teks(a / "hasil" / "log.txt").splitlines()[-150:])})
        if u.path == "/berkas":
            f = (DIR / q.get("f", "")).resolve()
            if f.is_file() and f.parent in semua_folder() and f.suffix in (".mp4", ".jpg", ".mp3"):
                return self.kirim(f.read_bytes(), mimetypes.guess_type(f.name)[0] or "application/octet-stream")
        self.kirim({"galat": "tidak ditemukan"}, kode=404)

    def do_POST(self):
        asal = urlparse(self.headers.get("Origin") or "")
        if asal.hostname not in ("localhost", "127.0.0.1") or asal.port != PORT:   # tolak kiriman dari situs lain
            return self.kirim({"galat": "ditolak"}, kode=403)
        u = urlparse(self.path)
        d = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
        if u.path == "/api/putuskan" and (f := self.folder(d.get("f", ""))):
            if d.get("aksi") == "setuju":
                return self.kirim({"pesan": setujui(f, "panel")})
            alasan = (d.get("alasan") or "").strip()
            return self.kirim({"pesan": tolak(f, "panel", alasan) if alasan else "Tulis alasan penolakan dulu."})
        if u.path == "/api/usulan":
            from manajer import putuskan
            return self.kirim({"pesan": putuskan(int(d["id"]), bool(d.get("setuju")))})
        if u.path == "/api/topik" and (a := akar(d.get("k", ""))):
            (a / "topik.txt").write_text(d.get("isi", ""), encoding="utf-8")
            return self.kirim({"pesan": "Daftar topik disimpan."})
        if u.path == "/api/pedoman" and d.get("agen") in AGEN:
            (DIR / "tim" / d["agen"] / "pedoman.md").write_text(d.get("isi", ""), encoding="utf-8")
            return self.kirim({"pesan": f"Pedoman {d['agen']} disimpan. Berlaku di tugas berikutnya."})
        if u.path == "/api/produksi":
            ulang = d.get("ulang", "")
            return self.kirim({"pesan": mulai_produksi(d.get("k", ""), ulang if ulang in ULANG else "")})
        self.kirim({"galat": "tidak ditemukan"}, kode=404)

    def log_message(self, *a):  # jangan memenuhi terminal dengan log setiap permintaan
        pass


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    print(f"Panel kantor: http://localhost:{PORT}  (tekan Ctrl + C untuk berhenti)")
    ThreadingHTTPServer(("127.0.0.1", PORT), Panel).serve_forever()
```
<!-- /sisip -->

::: jalur windows
```powershell
notepad panel.html
```
:::

::: jalur mac vps
```laptop
nano panel.html
```
:::

<!-- sisip: panel.html -->
```buat panel.html
<!doctype html>
<html lang="id">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Kantor AI · Panel</title>
<style>
:root { --latar: #090B0F; --kartu: #12151B; --kartu2: #181C24; --garis: #232A35; --teks: #E3EAEE; --redup: #8D98A5;
  --aksen: #F2A93B; --ok: #3DD68C; --buruk: #FF7A6B; --biru: #6EA8FE; }
* { box-sizing: border-box; }
body { margin: 0; background: var(--latar); color: var(--teks); font: 15px/1.5 system-ui, -apple-system, "Segoe UI", sans-serif; }
header { position: sticky; top: 0; z-index: 5; display: flex; align-items: center; gap: 16px; flex-wrap: wrap; padding: 12px 20px;
  background: rgba(9,11,15,.92); backdrop-filter: blur(8px); border-bottom: 1px solid var(--garis); }
header b { font-size: 17px; } header b span { color: var(--aksen); }
nav { display: flex; gap: 4px; flex-wrap: wrap; }
nav button { border: 0; background: none; color: var(--redup); font: inherit; font-weight: 600; padding: 7px 12px; border-radius: 999px; cursor: pointer; }
nav button.aktif { background: var(--kartu2); color: var(--teks); }
nav .angka { background: var(--aksen); color: #000; border-radius: 999px; padding: 0 7px; margin-left: 6px; font-size: 12px; }
#jam { margin-left: auto; color: var(--redup); font-size: 13px; }
main { max-width: 1200px; margin: 0 auto; padding: 20px; }
h2 { font-size: 20px; margin: 8px 0 14px; } h3 { font-size: 15px; margin: 18px 0 8px; }
.grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(330px, 1fr)); gap: 14px; }
.kartu { background: var(--kartu); border: 1px solid var(--garis); border-radius: 18px; padding: 18px; min-width: 0; }
.kecil { color: var(--redup); font-size: 13px; }
.lencana { display: inline-block; padding: 2px 10px; border-radius: 999px; font-size: 12px; font-weight: 700; background: var(--kartu2); }
.lencana.terunggah { color: var(--ok); } .lencana.menunggu { color: var(--aksen); } .lencana.tolak { color: var(--buruk); }
.lencana.diproduksi { color: var(--biru); }
.tahap { display: flex; gap: 4px; margin: 12px 0 6px; } .tahap i { flex: 1; height: 6px; border-radius: 3px; background: var(--garis); }
.tahap i.ok { background: var(--ok); }
.agen { display: flex; align-items: center; gap: 8px; margin-top: 10px; padding: 8px 12px; border-radius: 12px; background: rgba(110,168,254,.1); color: var(--biru); font-weight: 600; }
.agen::before { content: ""; width: 8px; height: 8px; border-radius: 50%; background: currentColor; animation: denyut 1.2s infinite; }
@keyframes denyut { 50% { opacity: .2; } }
.baris { display: flex; gap: 8px; align-items: center; flex-wrap: wrap; }
.riwayat { margin: 12px 0 0; padding: 0; list-style: none; }
.riwayat li { display: flex; gap: 10px; align-items: center; padding: 6px 0; border-top: 1px solid var(--garis); cursor: pointer; font-size: 14px; }
.riwayat li span:nth-child(2) { flex: 1; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
button.t { border: 0; border-radius: 10px; padding: 8px 14px; font: inherit; font-weight: 700; cursor: pointer; background: var(--kartu2); color: var(--teks); }
button.t:hover { outline: 1px solid var(--redup); } button.ok { background: var(--ok); color: #000; } button.buruk { background: var(--buruk); color: #000; }
button.aksen { background: var(--aksen); color: #000; } button:disabled { opacity: .5; cursor: default; }
select, textarea { font: inherit; color: var(--teks); background: var(--latar); border: 1px solid var(--garis); border-radius: 10px; padding: 8px; }
textarea { width: 100%; min-height: 90px; resize: vertical; }
.video { display: grid; grid-template-columns: 320px 1fr; gap: 20px; align-items: start; }
video { width: 100%; border-radius: 16px; background: #000; aspect-ratio: 9/16; }
pre { white-space: pre-wrap; word-break: break-word; background: var(--latar); border: 1px solid var(--garis); border-radius: 12px; padding: 12px; font-size: 13px; max-height: 520px; overflow: auto; }
.masalah { margin: 6px 0; padding: 8px 12px; border-left: 3px solid var(--buruk); background: var(--kartu2); border-radius: 0 10px 10px 0; font-size: 14px; }
.cuplikan { display: flex; gap: 6px; overflow-x: auto; } .cuplikan img { height: 150px; border-radius: 8px; }
ol.naskah li { margin: 4px 0; }
#pesan { position: fixed; bottom: 20px; left: 50%; transform: translateX(-50%); background: var(--kartu2); border: 1px solid var(--aksen);
  padding: 12px 18px; border-radius: 14px; max-width: 90vw; display: none; z-index: 9; }
.kosong { color: var(--redup); padding: 30px; text-align: center; }
@media (max-width: 760px) { .video { grid-template-columns: 1fr; } main { padding: 14px; } .grid { grid-template-columns: 1fr; } }
</style>
</head>
<body>
<header>
  <b>Kantor <span>AI</span></b>
  <nav id="tab"></nav>
  <span id="jam"></span>
</header>
<main id="isi"><p class="kosong">Memuat…</p></main>
<div id="pesan"></div>
<script>
const TAB = [['dasbor', 'Dasbor'], ['setuju', 'Persetujuan'], ['tim', 'Tim'], ['topik', 'Topik'], ['laporan', 'Laporan'], ['log', 'Log']]
const TAHAP = ['riset', 'naskah', 'suara', 'visual', 'video', 'QC', 'publikasi']
const STATUS = { terunggah: '✅ terunggah', menunggu: '⏳ menunggu Anda', tolak: '🔁 diperbaiki', setuju: '⬆️ mengunggah', diproduksi: '⚙️ diproduksi' }
const AGEN = { riset: 'Riset', penulis: 'Penulis', suara: 'Pengisi suara', video: 'Editor video', qc: 'Quality control',
  publisher: 'Publisher', analis: 'Analis', manajer: 'Manajer' }
let kini = 'dasbor', data = null, buka = null
const $ = s => document.querySelector(s)
const e = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]))
const ambil = u => fetch(u).then(r => r.json())
const kirim = (u, d) => fetch(u, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(d) }).then(r => r.json())
function kabar(t) { const p = $('#pesan'); p.textContent = t; p.style.display = 'block'; clearTimeout(p.t); p.t = setTimeout(() => p.style.display = 'none', 6000) }
const lencana = s => `<span class="lencana ${e(s)}">${STATUS[s] || e(s)}</span>`

function tabs() {
  const n = data ? data.menunggu.length : 0, u = data ? data.usulan.length : 0
  $('#tab').innerHTML = TAB.map(([k, t]) => `<button class="${k === kini ? 'aktif' : ''}" data-tab="${k}">${t}` +
    (k === 'setuju' && n ? `<span class="angka">${n}</span>` : '') + (k === 'tim' && u ? `<span class="angka">${u}</span>` : '') + '</button>').join('')
}

function kartuChannel(k) {
  const h = k.hari_ini
  const tahap = h ? h.tahap.map(x => `<i class="${x ? 'ok' : ''}"></i>`).join('') : TAHAP.map(() => '<i></i>').join('')
  const jenis = k.induk ? `turunan dari ${e(k.induk)} · ${e(k.bahasa)}` : e(k.bahasa)
  return `<div class="kartu">
    <div class="baris"><b style="font-size:17px">${e(k.channel)}</b>${h ? lencana(h.status) : '<span class="lencana">💤 belum jalan</span>'}</div>
    <div class="kecil">${e(k.nama)} · ${jenis} · produksi ${e(k.jam_produksi || '—')} · tayang ${e(k.jam_tayang || '—')} · persetujuan ${e(k.persetujuan)}</div>
    <div class="tahap" title="${TAHAP.join(' → ')}">${tahap}</div>
    <div class="kecil">${TAHAP.join(' → ')}</div>
    ${h && h.aktif ? `<div class="agen">${e(h.aktif.agen)} sedang ${e(h.aktif.kerja)}…</div>` : ''}
    ${h ? `<p style="margin:10px 0 0"><a href="#" data-video="${e(h.f)}" style="color:var(--teks)">${e(h.judul || '(belum ada judul)')}</a>
      ${h.qc ? `<span class="kecil"> · QC ${e(h.qc)} (${h.putaran_qc} putaran)</span>` : ''}</p>` : ''}
    <div class="baris" style="margin-top:12px">
      <button class="t aksen" data-mulai="${e(k.nama)}" ${k.jalan ? 'disabled' : ''}>${k.jalan ? 'Sedang berjalan' : '▶ Mulai / lanjutkan'}</button>
      <select data-ulang="${e(k.nama)}"><option value="">Ulang dari tahap…</option>${['naskah', 'suara', 'video', 'qc', 'publikasi'].map(t => `<option>${t}</option>`).join('')}</select>
    </div>
    <ul class="riwayat">${k.riwayat.map(r => `<li data-video="${e(r.f)}"><span class="kecil">${e(r.tanggal.slice(5))}</span><span>${e(r.judul || '—')}</span>${lencana(r.status)}</li>`).join('')}</ul>
  </div>`
}

const HALAMAN = {
  dasbor: () => `<h2>Dasbor</h2>${data.menunggu.length ? `<div class="kartu" style="border-color:var(--aksen);margin-bottom:14px">⏳ <b>${data.menunggu.length} video menunggu persetujuan Anda.</b> <a href="#" data-tab="setuju" style="color:var(--aksen)">Periksa sekarang →</a></div>` : ''}
    <div class="grid">${data.kanal.map(kartuChannel).join('')}</div>
    ${data.laporan.harian ? `<h3>Laporan manajer terbaru</h3><pre>${e(data.laporan.harian)}</pre>` : ''}`,
  setuju: () => data.menunggu.length ? `<h2>Menunggu persetujuan</h2><div class="grid">${data.menunggu.map(f => `<div class="kartu" data-video="${e(f)}" style="cursor:pointer"><b>${e(f)}</b><p class="kecil">Klik untuk menonton dan memutuskan.</p></div>`).join('')}</div>`
    : '<h2>Menunggu persetujuan</h2><p class="kosong">Tidak ada video yang menunggu. 🎉</p>',
  tim: async () => {
    const p = await ambil('/api/pedoman')
    return `<h2>Usulan perbaikan</h2>${data.usulan.length ? data.usulan.map(u => `<div class="kartu" style="margin-bottom:10px">
        <div class="baris"><span class="lencana">#${u.id} · ${e(AGEN[u.agen] || u.agen)}</span><b>${e(u.aturan)}</b></div>
        <p class="kecil">${e(u.alasan)}</p><div class="baris"><button class="t ok" data-usul="${u.id}" data-setuju="1">Setujui</button><button class="t" data-usul="${u.id}">Tolak</button></div></div>`).join('')
      : '<p class="kosong">Belum ada usulan. Jalankan analis (bab 20) lalu manajer.py usulan (bab 21).</p>'}
      <h2 style="margin-top:28px">Pedoman setiap agen</h2><p class="kecil">Aturan tambahan yang selalu dikirim ke agen itu. Boleh Anda ubah langsung.</p>
      <div class="grid">${Object.keys(AGEN).map(a => `<div class="kartu"><b>${AGEN[a]}</b><textarea data-pedoman="${a}">${e(p[a])}</textarea>
        <button class="t" data-simpan-pedoman="${a}">Simpan</button></div>`).join('')}</div>`
  },
  topik: async () => {
    const isi = await Promise.all(data.kanal.map(k => ambil('/api/topik?k=' + encodeURIComponent(k.nama))))
    return `<h2>Daftar topik</h2><p class="kecil">Produksi memakai baris teratas yang belum bertanda [selesai …] atau [ditolak …]. Daftar kosong = agen riset menyusun topik sendiri.</p>
      <div class="grid">${data.kanal.filter(k => !k.induk).map(k => `<div class="kartu"><b>${e(k.channel)}</b><textarea style="min-height:260px" data-topik="${e(k.nama)}">${e(isi[data.kanal.indexOf(k)].isi)}</textarea>
        <button class="t" data-simpan-topik="${e(k.nama)}">Simpan</button></div>`).join('')}</div>`
  },
  laporan: () => `<h2>Laporan</h2><div class="grid"><div class="kartu"><b>Harian (manajer)</b><pre>${e(data.laporan.harian || 'Belum ada.')}</pre></div>
    <div class="kartu"><b>Mingguan (analis)</b><pre>${e(data.laporan.analis || 'Belum ada. Analis butuh minimal 3 video yang sudah tayang.')}</pre></div></div>`,
  log: async () => {
    const isi = await Promise.all(data.kanal.map(k => ambil('/api/log?k=' + encodeURIComponent(k.nama))))
    return '<h2>Log</h2>' + data.kanal.map((k, i) => `<h3>${e(k.channel)}</h3><pre>${e(isi[i].isi || 'Belum ada log.')}</pre>`).join('')
  },
}

async function tampilVideo(f) {
  buka = f
  const d = await ambil('/api/video?f=' + encodeURIComponent(f))
  const n = d.naskah, q = d.qc, p = d.publikasi
  const putaran = d.qc_riwayat.map((r, i) => `<div class="kecil" style="margin-top:8px">Putaran ${i + 1}: <b>${e(r.hasil)}</b></div>` +
    (r.masalah || []).map(m => `<div class="masalah">[${e(m.bagian)}] ${e(m.apa)}</div>`).join('')).join('')
  $('#isi').innerHTML = `<p><a href="#" data-tab="${kini}" style="color:var(--aksen)">← kembali</a></p>
    <h2>${e(p.judul || n.judul || d.f)}</h2><p class="kecil">${e(d.channel)} · ${e(d.tanggal)} · ${lencana(d.status)}
      ${d.youtube ? ` · <a style="color:var(--ok)" href="${e(d.youtube.url)}" target="_blank">${e(d.youtube.url)}</a> tayang ${e(d.youtube.tayang)}` : ''}</p>
    <div class="video"><div>${d.video ? `<video controls preload="metadata" src="/berkas?f=${encodeURIComponent(d.f + '/video.mp4')}"></video>` : '<p class="kosong">Video belum ada.</p>'}</div>
    <div>
      ${d.status === 'menunggu' ? `<div class="kartu" style="border-color:var(--aksen)"><b>Keputusan Anda</b>
        <div class="baris" style="margin:10px 0"><button class="t ok" id="setuju">✅ Setujui & unggah</button></div>
        <textarea id="alasan" placeholder="Bila ditolak: apa yang harus diperbaiki? Contoh: hook kurang jelas; tokoh di adegan 3 harusnya ilmuwan"></textarea>
        <button class="t buruk" id="tolak">❌ Tolak & perbaiki</button></div>` : ''}
      ${d.keputusan ? `<p class="kecil">Keputusan: ${e(d.keputusan.keputusan)} oleh ${e(d.keputusan.oleh)} ${d.keputusan.alasan ? '· alasan: ' + e(d.keputusan.alasan) : ''}</p>` : ''}
      <h3>QC: ${e(q.hasil || '—')} ${q.nilai ? '<span class="kecil">' + Object.entries(q.nilai).map(([k, v]) => e(k) + ' ' + e(v)).join(' · ') + '</span>' : ''}</h3>${putaran}
      ${q.saran ? `<p class="kecil">Saran: ${e(q.saran)}</p>` : ''}
      ${d.cuplikan.length ? `<div class="cuplikan">${d.cuplikan.map(c => `<img loading="lazy" src="/berkas?f=${encodeURIComponent(c)}">`).join('')}</div>` : ''}
      <h3>Naskah ${n.nilai ? '<span class="kecil">nilai cerita ' + Object.values(n.nilai).reduce((a, b) => a + b, 0) + '/25</span>' : ''}</h3>
      <ol class="naskah">${(n.kalimat || []).map(k => `<li>${e(k)}</li>`).join('')}</ol>
      <h3>Deskripsi</h3><pre>${e(p.deskripsi || '—')}</pre>
      <details><summary class="kecil">Paket riset</summary><pre>${e(d.riset)}</pre></details>
    </div></div>`
}

async function gambar() {
  if (buka) return
  tabs()
  const h = HALAMAN[kini]
  $('#isi').innerHTML = await h()
}

let terakhir = ''
async function segarkan(paksa) {
  let baru
  try { baru = await ambil('/api/ringkasan'); $('#jam').textContent = 'diperbarui ' + baru.waktu } catch { $('#jam').textContent = '⚠️ panel tidak terhubung'; return }
  const sidik = JSON.stringify({ ...baru, waktu: '' })
  if (sidik === terakhir && !paksa) return              // tidak ada yang berubah: jangan gambar ulang (dropdown tetap terbuka)
  terakhir = sidik
  data = baru
  if (kini === 'dasbor' || kini === 'setuju') gambar(); else tabs()
}

document.addEventListener('click', async ev => {
  const t = ev.target.closest('[data-tab],[data-video],[data-mulai],[data-usul],[data-simpan-pedoman],[data-simpan-topik],#setuju,#tolak')
  if (!t) return
  ev.preventDefault()
  if (t.dataset.tab) { kini = t.dataset.tab; buka = null; return gambar() }
  if (t.dataset.video) return tampilVideo(t.dataset.video)
  if (t.dataset.mulai) { kabar((await kirim('/api/produksi', { k: t.dataset.mulai })).pesan); return segarkan(true) }
  if (t.dataset.usul) { kabar((await kirim('/api/usulan', { id: t.dataset.usul, setuju: !!t.dataset.setuju })).pesan); await segarkan(true); return gambar() }
  if (t.dataset.simpanPedoman) return kabar((await kirim('/api/pedoman', { agen: t.dataset.simpanPedoman, isi: $(`[data-pedoman="${t.dataset.simpanPedoman}"]`).value })).pesan)
  if (t.dataset.simpanTopik) return kabar((await kirim('/api/topik', { k: t.dataset.simpanTopik, isi: $(`[data-topik="${t.dataset.simpanTopik}"]`).value })).pesan)
  if (t.id === 'setuju') { t.disabled = true; kabar('Mengunggah… (bisa 1–2 menit)'); kabar((await kirim('/api/putuskan', { f: buka, aksi: 'setuju' })).pesan); return tampilVideo(buka) }
  if (t.id === 'tolak') { kabar((await kirim('/api/putuskan', { f: buka, aksi: 'tolak', alasan: $('#alasan').value })).pesan); return tampilVideo(buka) }
})
document.addEventListener('change', async ev => {
  const s = ev.target.closest('[data-ulang]')
  if (!s || !s.value) return
  if (confirm(`Ulang produksi hari ini (${s.dataset.ulang}) mulai dari tahap "${s.value}"? File tahap itu dan sesudahnya dibuat ulang.`))
    kabar((await kirim('/api/produksi', { k: s.dataset.ulang, ulang: s.value })).pesan)
  s.value = ''
  segarkan(true)
})

segarkan()
setInterval(segarkan, 10000)
</script>
</body>
</html>
```
<!-- /sisip -->


### 2. Buka panelnya

::: jalur windows
```powershell
.venv\Scripts\python.exe panel.py
```
:::

::: jalur mac
```mac
.venv/bin/python panel.py
```
:::

::: jalur vps
```bash
.venv/bin/python panel.py
```
:::

```hasil
Panel kantor: http://localhost:8765  (tekan Ctrl + C untuk berhenti)
```

::: jalur windows mac
Buka **http://localhost:8765** di browser laptop.
:::

::: jalur vps
Panel berjalan di server. Untuk membukanya dari laptop, buka terowongan di terminal **laptop** (jendela baru):

```powershell
ssh -i "$HOME\.ssh\kantor_mini" -L 8765:localhost:8765 ubuntu@1.2.3.4
```

```mac
ssh -i ~/.ssh/kantor_mini -L 8765:localhost:8765 ubuntu@1.2.3.4
```

Ganti `ubuntu@1.2.3.4` dengan pengguna dan alamat server kamu (sama seperti di bab 04).

Lalu buka **http://localhost:8765** di browser laptop. Selama jendela terowongan terbuka, panel bisa diakses.
:::

Isi panel (diperbarui sendiri setiap 10 detik):

| Tab | Isinya |
|---|---|
| **Dasbor** | Satu kartu per channel: status hari ini, bilah 7 tahap (riset → publikasi), **agen yang sedang bekerja** ("Pengisi suara sedang membuat suara…"), hasil QC, riwayat 8 hari, tombol **▶ Mulai / lanjutkan** dan **Ulang dari tahap…**. Di bawahnya laporan manajer terbaru |
| **Persetujuan** | Video yang menunggu kamu. Klik untuk menonton, membaca naskah, riwayat QC tiap putaran, gambar cuplikan, dan paket riset, lalu **✅ Setujui & unggah** atau **❌ Tolak & perbaiki** dengan alasan |
| **Tim** | Usulan perbaikan dari manajer, dengan tombol **Setujui/Tolak**. Pedoman setiap agen, yang bisa kamu ubah dan simpan langsung |
| **Topik** | Daftar topik setiap channel, bisa diubah dan disimpan |
| **Laporan** | Laporan harian manajer dan laporan mingguan analis |
| **Log** | 150 baris terakhir log setiap channel |

Panel dan bot Discord memakai `persetujuan.py` yang sama. Video yang sudah kamu setujui di HP langsung tampil
"terunggah" di panel, dan sebaliknya.

### 3. Pembersih disk: `bersih.py`

Satu video beserta suaranya bisa 5–15 MB. Dalam setahun dengan beberapa video sehari, itu puluhan GB. `bersih.py` menghapus
file besar dari video yang sudah diunggah atau ditolak lebih dari 7 hari. File teks (naskah, riset, QC) tetap disimpan
untuk agen analis.

::: jalur windows
```powershell
notepad bersih.py
```
:::

::: jalur mac vps
```laptop
nano bersih.py
```
:::

<!-- sisip: bersih.py -->
```buat bersih.py
"""bersih.py — hemat ruang disk: hapus file besar (video, suara, gambar QC) dari hasil yang sudah selesai.

Yang dihapus hanya dari folder yang sudah TERUNGGAH atau DITOLAK dan berumur lebih dari "hapus_hari" hari
(config.json, bawaan 7). Naskah, riset, QC, dan publikasi (file teks kecil) tetap disimpan untuk agen analis.

    python bersih.py
"""
import datetime as dt
import sys

from persetujuan import semua_folder, status
from pengaturan import CONFIG

BESAR = ["video.mp4", "pratinjau.mp4", "narasi.mp3", "props.json"]


def main() -> int:
    batas = (dt.date.today() - dt.timedelta(days=int(CONFIG.get("hapus_hari", 7)))).isoformat()
    lega = 0
    for folder in semua_folder():
        if folder.name >= batas or status(folder) not in ("terunggah", "tolak"):
            continue
        for f in [folder / n for n in BESAR] + list(folder.glob("qc-*.jpg")):
            if f.exists():
                lega += f.stat().st_size
                f.unlink()
    print(f"Ruang dibebaskan: {lega / 1e6:.0f} MB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
```
<!-- /sisip -->

`jadwal.py` (bab 23) sudah memanggilnya setiap kali produksi selesai. Ingin menyimpan lebih lama? Tambahkan
`"hapus_hari": 30,` di `config.json`.

### 4. 🙋 Server: pindahkan jadwal ke systemd (khusus VPS)

::: jalur windows mac
Langkah ini khusus VPS. Di laptop, jadwal dari bab 23 sudah cukup. Ingat: laptop harus menyala (boleh layar mati) di
jam-jam produksi semua channel.
:::

::: jalur vps
**systemd** adalah pengatur layanan bawaan Ubuntu. Dibanding cron, ia mencatat setiap putaran, bisa dicek statusnya,
dan menjalankan putaran yang terlewat setelah server dinyalakan ulang.

Buat tiga file layanan di folder `layanan/` (cara membuat file sama seperti biasa):

```bash
mkdir -p layanan && nano layanan/kantor-jadwal.service
```

<!-- sisip: layanan/kantor-jadwal.service -->
```buat layanan/kantor-jadwal.service
# Penjadwal produksi semua channel (bab 24). Dipicu kantor-jadwal.timer setiap 5 menit.
[Unit]
Description=Kantor AI - jadwal produksi

[Service]
Type=oneshot
User=BOS
WorkingDirectory=/home/BOS/kantor-mini
Environment=PATH=/home/BOS/.local/bin:/usr/local/bin:/usr/bin:/bin
ExecStart=/home/BOS/kantor-mini/jadwal.sh
TimeoutStartSec=5h
```
<!-- /sisip -->

```bash
nano layanan/kantor-jadwal.timer
```

<!-- sisip: layanan/kantor-jadwal.timer -->
```buat layanan/kantor-jadwal.timer
# Menjalankan kantor-jadwal.service setiap 5 menit (bab 24).
[Unit]
Description=Kantor AI - jadwal produksi setiap 5 menit

[Timer]
OnCalendar=*:0/5
Persistent=true

[Install]
WantedBy=timers.target
```
<!-- /sisip -->

```bash
nano layanan/kantor-panel.service
```

<!-- sisip: layanan/kantor-panel.service -->
```buat layanan/kantor-panel.service
# Panel pemantauan di 127.0.0.1:8765 (bab 24). Dibuka dari laptop lewat: ssh -i ~/.ssh/kantor_mini -L 8765:localhost:8765 BOS@1.2.3.4
[Unit]
Description=Kantor AI - panel pemantauan
After=network-online.target

[Service]
User=BOS
WorkingDirectory=/home/BOS/kantor-mini
Environment=PATH=/home/BOS/.local/bin:/usr/local/bin:/usr/bin:/bin
ExecStart=/home/BOS/kantor-mini/.venv/bin/python panel.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```
<!-- /sisip -->

Pasang ketiganya, lalu hapus jadwal cron dari bab 23 supaya tidak berjalan dua kali:

```bash
for f in kantor-jadwal.service kantor-jadwal.timer kantor-panel.service; do
  sed "s/BOS/$USER/g" layanan/$f | sudo tee /etc/systemd/system/$f >/dev/null
done
sudo systemctl daemon-reload
sudo systemctl enable --now kantor-jadwal.timer kantor-panel
(crontab -l 2>/dev/null | grep -v jadwal.sh) | crontab -
systemctl list-timers kantor-jadwal.timer --no-pager
```

```hasil
NEXT                        LEFT     LAST  PASSED  UNIT                ACTIVATES
Tue 2026-11-10 09:05:00 WIB 3min 12s -     -       kantor-jadwal.timer kantor-jadwal.service
```

Perintah berguna:

| Perintah | Untuk |
|---|---|
| `systemctl status kantor-bot kantor-panel --no-pager` | Apakah bot dan panel menyala |
| `journalctl -u kantor-jadwal -n 50 --no-pager` | Catatan 50 putaran jadwal terakhir |
| `sudo systemctl restart kantor-bot` | Menyalakan ulang bot (misalnya setelah mengganti `discord.json`) |
:::

### 5. 🙋 Simpan cadangan otak kantor

Yang paling berharga di kantor kamu bukan kodenya, tapi **yang sudah dipelajari**: pedoman setiap agen, kamus
pelafalan, pengaturan channel, dan riwayat topik. Simpan cadangannya seminggu sekali ke laptop atau Google Drive.

::: jalur windows
```powershell
cd $HOME\kantor-mini
tar -a -cf "$HOME\Desktop\cadangan-kantor-$(Get-Date -Format yyyy-MM-dd).zip" --exclude=hasil tim kanal config.json topik.txt
```
:::

::: jalur mac
```mac
cd ~/kantor-mini && tar -czf ~/Desktop/cadangan-kantor-$(date +%F).tar.gz --exclude=hasil tim kanal config.json topik.txt
```
:::

::: jalur vps
```bash
cd ~/kantor-mini && tar -czf ~/cadangan-kantor-$(date +%F).tar.gz --exclude=hasil tim kanal config.json topik.txt
```

Lalu unduh ke folder Downloads laptop (jalankan di terminal **laptop**, ganti `ubuntu@1.2.3.4` dengan milik kamu):

```powershell
scp -i "$HOME\.ssh\kantor_mini" "ubuntu@1.2.3.4:cadangan-kantor-*.tar.gz" "$HOME\Downloads\"
```

```mac
scp -i ~/.ssh/kantor_mini 'ubuntu@1.2.3.4:cadangan-kantor-*.tar.gz' ~/Downloads/
```
:::

> Rahasia (`discord.json`, `yt-token.json`, `client_secret.json`) **sengaja tidak** ikut dicadangkan. Kalau perlu,
> buat ulang dari bab 11 dan bab 22.

## Pulih dari galat

Kantor ini dirancang untuk **melanjutkan, bukan mengulang**. Setiap tahap menyimpan hasilnya ke file, jadi produksi
yang terhenti cukup dijalankan lagi.

| Yang terjadi | Yang dilakukan |
|---|---|
| Panel menunjukkan video berhenti di satu tahap | Buka **Log**, baca galat terakhirnya. Lalu jalankan lagi: `produksi.py` (channel utama) atau `produksi.py --kanal <nama>`. Produksi melanjutkan dari tahap terakhir |
| Kuota Claude habis | Tunggu pulih (beberapa jam), lalu jalankan lagi seperti di atas |
| Hasil satu tahap jelek dan ingin diulang | `produksi.py --ulang naskah` (atau `suara`, `video`, `qc`, `publikasi`). File tahap itu dan sesudahnya dihapus lalu dibuat ulang |
| Jadwal tidak memulai channel hari ini | Hapus `hasil/<tanggal>/.dimulai` (atau `kanal/<nama>/hasil/<tanggal>/.dimulai`). `jadwal.py` memulainya dalam 5 menit |
| `jadwal.py` tidak memulai apa pun | Ada kunci `hasil/.produksi.lock` dari produksi yang terhenti paksa. Kunci berumur > 3 jam diabaikan otomatis, atau hapus sendiri |
| Disk penuh | Jalankan `bersih.py`, atau kecilkan `"hapus_hari"` |
| Unggahan gagal (`quotaExceeded`, internet putus) | Video tetap **menunggu**. Tekan ✅ lagi di Discord atau panel setelah masalahnya selesai |
| Semua kacau | Pulihkan folder `tim`, `kanal`, `config.json`, `topik.txt` dari cadangan (langkah 5) |

## Cek berhasil

- Panel terbuka di browser dan menampilkan video semua channel beserta tahapnya.
- Kamu bisa menonton dan menyetujui video dari panel.
- (VPS) `systemctl list-timers kantor-jadwal.timer` menunjukkan putaran berikutnya, dan `kantor-panel` menyala.
- Ada file cadangan `cadangan-kantor-<tanggal>` (.zip atau .tar.gz).

## Kalau gagal

- **`OSError: [Errno 98] Address already in use`**: panel sudah menyala (misalnya sebagai layanan). Buka saja
  http://localhost:8765.
- **Panel kosong**: belum ada folder hasil, atau panel dijalankan di luar folder `kantor-mini`.
- **Tombol di panel menjawab "Ditolak."**: halaman dibuka lewat alamat selain `localhost:8765`. Buka persis
  http://localhost:8765.
- **`systemctl status kantor-jadwal` menunjukkan `failed`**: lihat `journalctl -u kantor-jadwal -n 50 --no-pager` dan
  `hasil/jadwal.log`. Biasanya `jadwal.sh` belum bisa dijalankan: `chmod +x jadwal.sh`.

## Selesai: kantor AI kamu sudah lengkap

Selamat! Kamu sudah membangun dari nol, satu per satu:

| | Yang kamu bangun |
|---|---|
| Kantor mini | Terminal, Claude Code, agen penulis, suara, video, unggah YouTube, jadwal otomatis |
| Bab 14–21 | Tim 8 agen: riset, penulis, pengisi suara, editor video, QC, publisher, analis, manajer |
| Bab 22–24 | Persetujuan dari HP, banyak channel dan bahasa, panel, layanan server, cara pulih |

Inilah susunan yang sama dengan setup pribadi saya. Bedanya ada di **kedalaman**: jumlah keahlian per agen, mesin
animasi kartun, mesin suara, dan berbulan-bulan penyetelan aturan dari data nyata.

Ingin memasang kantor ini tanpa menyalin puluhan file satu per satu? **Paket Lengkap Kantor AI** berisi semua file
tutorial yang sudah jadi, pemeriksa pemasangan, dan `AGENTS.md` sehingga Claude Code kamu yang memasangnya. Lihat di
[halaman Paket Lengkap](https://sharealles.web.id/paket-lengkap/panduan).

Satu bab lagi sebelum kamu melepas kantor ini bekerja: **bab 25 — Sehari-hari**, berisi rutinitas harian, mingguan,
dan bulanan, cara mengubah kantor, serta tanda bahaya yang harus kamu kenali.
