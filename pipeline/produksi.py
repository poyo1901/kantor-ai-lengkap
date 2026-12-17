"""produksi.py — alur produksi Kantor AI: 1 YouTube Short (+ post Threads bila THREADS_AKTIF).

Riset (Dimas) → Naskah + storyboard + bahan Threads (Sekar) → Suara (Bayu) → Render video & kartu (Nadia)
→ QC (Laras, maks 2 putaran revisi otomatis) → Paket publikasi (Yoga) → Laporan ke Bos (Raka). Belum mengunggah.

- Karyawan bekerja lewat `claude -p` di ruang kerjanya (skill, CLAUDE.md, pedoman); tahap teknis (TTS, render)
  dijalankan kode ini atas nama Bayu & Nadia.
- Kantor web: status bekerja/siaga/istirahat dari event. Discord: percakapan serah terima di #aktivitas
  (ditulis karyawannya sendiri) + kartu hasil berisi file & status di channel masing-masing.

Jalankan:  ~/kantor-tools/.venv/bin/python ~/kantor-pipeline/produksi.py ["Uji coba #2"]
           ~/kantor-tools/.venv/bin/python ~/kantor-pipeline/produksi.py --kartun ["Uji kartun #1"]  (video kartun 2D 20–25 dtk)
           ~/kantor-tools/.venv/bin/python ~/kantor-pipeline/produksi.py --resume <slug>   (lanjut dari QC)
           ~/kantor-tools/.venv/bin/python ~/kantor-pipeline/produksi.py --revisi <slug> "<alasan Bos>"
             (dipanggil bot Discord saat Bos menekan ❌ — Raka meneruskan ke tim, revisi, QC ulang, paket baru)
"""
from __future__ import annotations

import atexit
import datetime as dt
import html
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

import konfigurasi as konf  # noqa: E402

sys.path.insert(0, str(konf.KODE_CHAT))
import kantor_chat as kc  # noqa: E402

import discord_out as dc  # noqa: E402
import kuota  # noqa: E402
import kendali  # noqa: E402
import pemakaian  # noqa: E402
import sfx  # noqa: E402
from tts import make_narration  # noqa: E402

HOME = konf.DATA
TEAM = konf.TIM
PIPE = Path(__file__).resolve().parent
REMOTION = PIPE / "remotion"
OUTPUT = konf.OUTPUT
CHANNEL = "default"
CHANNEL_NAME = "@kantorai"
STAGE_TIMEOUT = 120 * 60  # batas mutlak (jaring pengaman terakhir)
DIAM_MAKS = 30 * 60       # Bos 2026-11-22: dihentikan hanya bila SEMUA tanda kerja diam 30 menit (peringatan di 15 menit)
# 2026-11-22 siang: catatan sesi saja TIDAK cukup — saat Nadia menulis film.js panjang dalam satu kali tulis (± 20 mnt) catatan
# sesi tidak bertambah, sehingga pengawas salah menghentikan 3×. Kemajuan kini juga dibaca dari data yang terus diterima
# proses claude dari internet (token yang sedang mengalir) lewat /proc/<pid>/io.
MAX_QA_ROUNDS = 2
WORDS_PER_SEC = 2.29  # Ardi +8% (profil default) — lihat bayu/catatan/profil-suara.md
THEME = {"bg": "#0F172A", "card": "#1E293B", "text": "#FFFFFF", "accent": "#FBBF24", "secondary": "#3B82F6", "muted": "#94A3B8"}
SCENE_TYPES = {"hook", "fact_card", "stat", "list", "quote", "outro"}
# Threads ditunda (keputusan Bos 2026-10-15: fokus YouTube dulu). True = Sekar menulis bahan Threads, Nadia merender kartu.
THREADS_AKTIF = False
# Format video: rentang durasi narasi (dtk) & target kata untuk revisi panjang
FORMATS = {
    "fakta": {"dur": (30, 60), "target_kata": int(45 * WORDS_PER_SEC)},
    "kartun": {"dur": (35, 55), "target_kata": int(45 * WORDS_PER_SEC)},
}
def profil_utama() -> dict | None:
    """Profil channel utama (panel → Channel & Kinerja → Profil & Jadwal)."""
    import kanal
    kid = kanal._utama()
    return kanal.baca(kid) if kid else None


def brief_utama() -> str:
    """Brief topik channel utama — dari Profil Channel (brief tertulis, atau disusun dari niche/gaya/hindari)."""
    prof = profil_utama()
    if not prof:
        return "Channel utama belum terhubung — pilih topik umum yang ringan, evergreen, dan tidak sensitif."
    k = prof["konten"]
    if k.get("brief"):
        return k["brief"]
    return (f"Channel: **{prof.get('nama') or 'channel utama'}** ({k['format']} {k['durasi']}, penonton {prof['target']['penonton']}). "
            f"Niche: {k['niche'] or '(belum diisi Bos — pilih topik umum yang ringan & evergreen)'}. "
            "Utamakan ide berstatus `baru` di `catatan/bank-ide.md` yang sesuai niche ini, atau cari ide baru yang sejenis. "
            + (f"Gaya cerita: {k['gaya_cerita']}. " if k.get("gaya_cerita") else "")
            + (f"Gaya visual: {k['gaya_visual']}. " if k.get("gaya_visual") else "")
            + (f"Hindari: {k['hindari']}. " if k.get("hindari") else "")
            + "Verifikasi fakta ke sumber tepercaya; kisah populer yang ternyata legenda wajib ditandai di 'Hati-hati'.")


def jam_tayang_utama() -> str:
    """'17.00 WIB' — jam tayang channel utama dari profil."""
    prof = profil_utama()
    return f"{((prof or {}).get('jadwal') or {}).get('jam_tayang', '17:00').replace(':', '.')} {konf.ZONA_LABEL}"

EPISODES_DIR = REMOTION / "src/cartoon/episodes"
EPISODE_IMPORTS = {"react", "remotion", "../parts", "../kit", "../bulat"}  # ../bulat = pustaka Kartun Bulat Penemu
EPISODE_FORBIDDEN = re.compile(r"\bfetch\s*\(|\brequire\s*\(|\bprocess\.|\bwindow\.|\bdocument\.|\bimport\s*\(|"
                               r"Math\.random|\beval\s*\(|new\s+Function|XMLHttpRequest|WebSocket|localStorage|<img|<Img|staticFile")

S = kc.BY_ID  # kunci = id karyawan (raka, dimas, …)
TODAY = dt.date.today().isoformat()

PESAN_RULE = ("Sebelum baris ringkasan, tulis SATU baris `PESAN: ...` — chat serah terima ke rekan kerja di grup kantor "
              "(1–3 kalimat, bahasa santai seperti rekan kerja manusia, sebut nama rekannya, sebut hal penting yang perlu "
              "mereka tahu). Jangan menyebut path file.")


# ---------------------------------------------------------------------------- utilitas
def log(msg: str) -> None:
    print(f"[{dt.datetime.now():%H:%M:%S}] {msg}", flush=True)


dc.set_logger(log)


def working(name: str, status: str) -> None:
    """Status di kantor web. `silent` → bot Discord tidak mengulang sebagai ⚡/✅ (percakapan dikirim terpisah)."""
    log(f"⚡ {name.title()}: {status}")
    kc.office_event({"type": "agent_working", "agentId": S[name].id, "status": status, "silent": True})
    kendali.tahap(name, status)


def done(name: str, result: str) -> None:
    log(f"✅ {name.title()}: {result}")
    kc.office_event({"type": "agent_completed", "agentId": S[name].id, "result": result, "silent": True})
    kc.jurnal(name, f"✅ selesai: {result}", pribadi_saja=True)  # hasil kerja → jurnal pribadi


def say(name: str, text: str, files: list[Path] | None = None) -> None:
    log(f"💬 {name.title()}: {text}")
    dc.say(name, text, files)
    kc.jurnal(name, re.sub(r"<#\d+>", "", text))  # percakapan #aktivitas → jurnal tim + pribadi


class StageError(RuntimeError):
    pass


def _kemajuan_terakhir(workdir: Path) -> float:
    """Waktu aktivitas terakhir di catatan sesi Claude (~/.claude/projects/<folder>/*.jsonl)."""
    d = Path.home() / ".claude" / "projects" / str(workdir).replace("/", "-").replace("\\", "-").replace(":", "-")
    try:
        return max((f.stat().st_mtime for f in d.glob("*.jsonl")), default=0.0)
    except OSError:
        return 0.0


def _pohon_proses(pid: int) -> list[int]:
    """pid + semua keturunannya (claude memanggil node, render, dsb.)."""
    semua, antre = [pid], [pid]
    while antre:
        try:
            anak = [int(x) for x in subprocess.run(["pgrep", "-P", str(antre.pop())], capture_output=True, text=True).stdout.split()]
        except Exception:
            anak = []
        semua += anak
        antre += anak
    return semua


def _tanda_kerja(pid: int) -> tuple[int, int, int]:
    """(byte dibaca, waktu CPU, jumlah proses) seluruh pohon proses. Salah satu berubah = MASIH BEKERJA."""
    baca = cpu = 0
    pohon = _pohon_proses(pid)
    for p_ in pohon:
        try:
            for baris in Path(f"/proc/{p_}/io").read_text().splitlines():
                if baris.startswith("rchar:"):
                    baca += int(baris.split()[1])
            st = Path(f"/proc/{p_}/stat").read_text().rsplit(")", 1)[1].split()
            cpu += int(st[11]) + int(st[12])  # utime + stime
        except Exception:
            continue
    return baca, cpu, len(pohon)


def _berkas_terbaru(workdir: Path, sejak: float) -> float:
    """Waktu ubah berkas terbaru di catatan karyawan (film.js, naskah, dsb.) — hanya yang berubah sejak tugas mulai."""
    terbaru = 0.0
    try:
        for f in (workdir / "catatan").rglob("*"):
            try:
                m = f.stat().st_mtime
            except OSError:
                continue
            if m > sejak and m > terbaru:
                terbaru = m
    except Exception:
        pass
    return terbaru


def _jalankan_diawasi(cmd: list[str], workdir: Path, siapa: str) -> subprocess.CompletedProcess:
    """claude -p dengan PENGAWAS PINTAR (Bos 2026-11-22: "pastikan pengawas tidak menghentikan proses"):
    tanda bekerja = SALAH SATU dari: data mengalir ke proses (token dari internet), waktu CPU bertambah, proses anak
    berganti (render/node), catatan sesi bertambah, atau berkas di catatan karyawan berubah. Tugas hanya dihentikan bila
    SEMUA tanda diam DIAM_MAKS (30 mnt) — sebelum itu hanya peringatan di log. Batas mutlak STAGE_TIMEOUT (2 jam) tetap ada."""
    proc = subprocess.Popen(cmd, cwd=workdir, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    t0 = time.time()
    lalu, aktif, diperingatkan = None, t0, False
    while True:
        try:
            out, err = proc.communicate(timeout=60)
            return subprocess.CompletedProcess(cmd, proc.returncode, out, err)
        except subprocess.TimeoutExpired:
            kini = time.time()
            tanda = _tanda_kerja(proc.pid)
            if tanda != lalu:
                aktif, lalu, diperingatkan = kini, tanda, False
            aktif = max(aktif, _kemajuan_terakhir(workdir), _berkas_terbaru(workdir, t0))
            diam = kini - aktif
            if diam > DIAM_MAKS / 2 and not diperingatkan:
                log(f"   pengawas: {siapa} tampak diam {int(diam / 60)} menit — diawasi, belum dihentikan")
                diperingatkan = True
            if diam > DIAM_MAKS or kini - t0 > STAGE_TIMEOUT:
                proc.kill()
                proc.communicate()
                alasan = (f"benar-benar diam {int(diam / 60)} menit (tidak ada data, CPU, maupun berkas baru)" if diam > DIAM_MAKS
                          else f"melewati batas mutlak {STAGE_TIMEOUT // 60} menit")
                raise StageError(f"{siapa}: tugas dihentikan — {alasan}")


def ask(name: str, task: str, extra_dirs: list[Path] | None = None) -> str:
    """Satu tugas untuk karyawan lewat claude -p di ruang kerjanya; kembalikan teks balasan akhir."""
    staff = S[name]
    system = kc.build_system(staff) + (
        "\n\n## MODE PRODUKSI\nKamu sedang menjalankan tugas produksi dari pipeline (bukan chat). Kerjakan sampai selesai "
        "dengan skill-mu, simpan hasil ke file sesuai prosedur, lalu tutup balasan dengan baris-baris yang diminta."
    )
    cmd, workdir = kc.build_cmd(staff, system, task)
    for d in extra_dirs or []:
        cmd += ["--add-dir", str(d)]
    for _ in range(4):  # kuota Claude habis → tunggu reset lalu ulangi LANGKAH INI saja (bukan seluruh tahap/produksi)
        t0 = time.time()
        proc = _jalankan_diawasi(cmd, workdir, staff.name)
        try:
            data = json.loads(proc.stdout)
            pemakaian.catat_claude(staff.name, data, "produksi")
        except json.JSONDecodeError:
            teks = proc.stderr[-300:] or proc.stdout[-300:]
            if kuota.adalah_limit(teks) and kuota.tunggu(teks, staff.name, log, lambda m: dc.say("raka", m, channel="raka｜manajer")):
                continue
            raise StageError(f"{staff.name}: keluaran claude tidak valid (exit {proc.returncode}) {proc.stderr[-300:]}")
        if data.get("is_error"):
            teks = str(data.get("result") or data.get("subtype"))
            if kuota.adalah_limit(teks) and kuota.tunggu(teks, staff.name, log, lambda m: dc.say("raka", m, channel="raka｜manajer")):
                continue
            raise StageError(f"{staff.name}: {teks[:300]}")
        break
    else:
        raise StageError(f"{staff.name}: kuota Claude masih habis setelah beberapa kali menunggu")
    log(f"   {staff.name} selesai dalam {time.time() - t0:.0f} dtk · {data.get('num_turns', '?')} langkah")
    return (data.get("result") or "").strip()


def field(text: str, key: str) -> str | None:
    m = re.search(rf"{key}:\s*([^|\n]+)", text)
    return m.group(1).strip().strip("`") if m else None


def pesan(reply: str, fallback: str) -> str:
    m = re.search(r"^\s*PESAN:\s*(.+)$", reply, re.M)
    return html.unescape(m.group(1).strip()) if m else fallback


def resolve(staff_dir: str, rel: str | None, pattern: str) -> Path:
    """Path file hasil karyawan: dari balasannya, atau file terbaru yang cocok."""
    base = TEAM / staff_dir
    if rel:
        p = Path(rel)
        p = p if p.is_absolute() else (base / p)
        if p.is_file():
            return p.resolve()
    files = sorted(base.glob(pattern), key=lambda f: f.stat().st_mtime)
    if not files:
        raise StageError(f"file hasil {staff_dir} tidak ditemukan ({pattern})")
    return files[-1]


def ffprobe(path: Path) -> dict:
    out = subprocess.run(["ffprobe", "-v", "error", "-print_format", "json", "-show_streams", "-show_format", str(path)],
                         capture_output=True, text=True, check=True).stdout
    return json.loads(out)


def load_json(p: Path) -> dict:
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        return {"_json_error": str(e)}


def validate_storyboard(sb: dict, fmt: str = "fakta") -> list[str]:
    if "_json_error" in sb:
        return ["JSON tidak valid: " + sb["_json_error"]]
    if fmt == "kartun":
        return validate_kartun(sb)
    errs = []
    naskah = sb.get("naskah") or []
    scenes = sb.get("scenes") or []
    if not naskah:
        errs.append("array `naskah` kosong")
    if not scenes:
        return errs + ["array `scenes` kosong"]
    if scenes[0].get("type") != "hook":
        errs.append("scene pertama harus `hook`")
    if scenes[-1].get("type") != "outro":
        errs.append("scene terakhir harus `outro`")
    seen = []
    for i, s in enumerate(scenes, 1):
        if s.get("type") not in SCENE_TYPES:
            errs.append(f"scene {i}: type `{s.get('type')}` tidak dikenal")
        seen += s.get("kalimat") or []
    if seen != list(range(1, len(naskah) + 1)):
        errs.append(f"`kalimat` harus mencakup 1..{len(naskah)} tepat sekali dan berurutan (sekarang {seen})")
    th = sb.get("threads") or {}
    if not THREADS_AKTIF:
        pass
    elif not th.get("teks") or len(th.get("kartu_poin") or []) != 3 or not th.get("kartu_judul"):
        errs.append("`threads` wajib berisi teks, kartu_judul, dan tepat 3 kartu_poin")
    elif len(th["teks"]) > 500:
        errs.append(f"`threads.teks` {len(th['teks'])} karakter (batas Threads 500)")
    return errs


def validate_kartun(sb: dict) -> list[str]:
    errs = []
    naskah = sb.get("naskah") or []
    scenes = sb.get("scenes") or []
    if not naskah:
        errs.append("array `naskah` kosong")
    if not 6 <= len(scenes) <= 11:
        errs.append(f"jumlah adegan {len(scenes)} (harus 7–10)")
    seen, ids = [], []
    for i, sc in enumerate(scenes, 1):
        if sc.get("id") != f"a{i}":
            errs.append(f"adegan {i}: `id` harus \"a{i}\"")
        ids.append(sc.get("id"))
        if not (sc.get("latar") and sc.get("aksi")):
            errs.append(f"adegan {i}: `latar` dan `aksi` wajib diisi")
        seen += sc.get("kalimat") or []
    if seen != list(range(1, len(naskah) + 1)):
        errs.append(f"`kalimat` harus mencakup 1..{len(naskah)} tepat sekali dan berurutan (sekarang {seen})")
    if not sb.get("tokoh"):
        errs.append("`tokoh` wajib diisi (ciri tokoh yang konsisten)")
    th = sb.get("threads") or {}
    if not THREADS_AKTIF:
        pass
    elif not th.get("teks") or len(th.get("kartu_poin") or []) != 3 or not th.get("kartu_judul"):
        errs.append("`threads` wajib berisi teks, kartu_judul, dan tepat 3 kartu_poin")
    elif len(th["teks"]) > 500:
        errs.append(f"`threads.teks` {len(th['teks'])} karakter (batas Threads 500)")
    return errs


# ---------------------------------------------------------------------------- konteks satu produksi
class Run:
    def __init__(self, label: str, fmt: str = "fakta"):
        self.label = label
        self.fmt = fmt
        self.t0 = time.time()
        self.topik = ""
        self.slug = ""
        self.riset: Path | None = None
        self.out: Path | None = None
        self.sb: dict = {}
        self.audio: dict = {}
        self.rend: dict = {}
        self.revisions: list[str] = []
        self.extra: dict = {}  # efek suara & musik (kartun)

    @property
    def naskah_md(self) -> Path:
        return TEAM / "sekar/catatan/naskah" / f"{self.slug}.md"

    @property
    def sb_path(self) -> Path:
        return TEAM / "sekar/catatan/naskah" / f"{self.slug}.storyboard.json"

    @property
    def judul(self) -> str:
        return self.sb.get("judul") or self.topik

    @property
    def kartun(self) -> bool:
        return self.fmt == "kartun"

    @property
    def episode_src(self) -> Path:
        return TEAM / "nadia/catatan/kartun" / self.slug / "episode.tsx"

    @property
    def render_dir(self) -> Path:
        return TEAM / "nadia/catatan/render" / self.slug


# ---------------------------------------------------------------------------- 1. riset (Dimas)
def stage_riset(run: Run, max_attempts: int = 2) -> None:
    """Skill riset-topik: fakta inti tanpa 2 sumber independen → ganti topik (1×), baru lapor."""
    rejected = [f"{p.stem} (perlu sumber tambahan)" for p in (TEAM / "dimas/catatan/riset").glob(f"{TODAY}-*.md")
                if "siap untuk sekar" not in p.read_text(encoding="utf-8")[:400].lower()]
    for attempt in range(1, max_attempts + 1):
        working("dimas", "Riset topik" + (" pengganti" if attempt > 1 else ""))
        ganti = ""
        if rejected:
            ganti = ("\n\nTOPIK INI SUDAH DITOLAK (syarat sumber tidak terpenuhi), jangan dipakai lagi:\n"
                     + "\n".join(f"- {r}" for r in rejected)
                     + "\nPilih topik LAIN yang ilmunya mapan dan dibahas banyak lembaga independen (NASA, NOAA, museum, "
                       "universitas), bukan hasil satu studi. Utamakan situs lembaga yang biasanya bisa dibuka.")
        brief = (brief_utama() if run.kartun else
                 "Niche channel fakta belum diputuskan Bos, jadi pilih satu topik **fakta sains/alam yang unik, ringan, "
                 "evergreen, dan tidak sensitif** (bukan politik, SARA, medis, keuangan, tragedi, tokoh hidup).")
        jadwal = ""
        # hanya rencana channel utama (rencana-YYYY-MM-DD.md); rencana channel lain bernama rencana-<tgl>-<kode>.md
        rencana = sorted(f for f in (TEAM / "dimas/catatan").glob("rencana-*.md") if re.fullmatch(r"rencana-\d{4}-\d{2}-\d{2}\.md", f.name))
        import jadwal as jdw
        import kanal
        ubah_bos = jdw.ambil(kanal._utama() or "", TODAY) if run.kartun else None
        if ubah_bos and ubah_bos.get("aksi") == "ganti" and not rejected:
            jadwal = (f"\n\nTOPIK HARI INI DITETAPKAN BOS (menang atas jadwal mingguan): **{ubah_bos.get('topik') or ubah_bos.get('judul')}**"
                      + (f" — judul kerja: {ubah_bos['judul']}" if ubah_bos.get("judul") else "")
                      + (f". Catatan Bos: {ubah_bos['catatan']}" if ubah_bos.get("catatan") else "")
                      + ". Bila topik ini gagal syarat sumber, laporkan di 'Hati-hati' lalu pilih yang paling dekat.")
        elif run.kartun and rencana and not rejected:
            jadwal = (f"\n\nJADWAL MINGGUAN: `catatan/{rencana[-1].name}` (disetujui lewat Raka). WAJIB pakai topik untuk "
                      f"tanggal hari ini ({TODAY}) dari jadwal itu. Bila tanggal hari ini tidak ada di jadwal, atau topiknya gagal syarat "
                      f"sumber, pakai topik cadangan pertama di file yang sama yang belum ada di riwayat-topik.md.")
        import riwayat_topik
        reply = ask("dimas", f"""TUGAS PRODUKSI — {run.label} ({TODAY})
{brief}{jadwal}{ganti}

{riwayat_topik.ATURAN}
{riwayat_topik.ringkas()}

Jalankan skill `riset-topik` lengkap (patuhi batas `deep-research` dan syarat ≥ 2 sumber independen yang benar-benar dibuka).
Simpan paket ke `catatan/riset/{TODAY}-<slug-topik>.md` (slug huruf kecil, tanda hubung, ≤ 4 kata).
Di `catatan/riwayat-topik.md` tandai entri ini dengan "({run.label.lower()})".

{PESAN_RULE} Jika paket siap: pesan untuk Sekar (inti cerita + hal yang jangan diklaim). Jika tidak siap: pesan untuk Raka
(kenapa topik ini dibatalkan).
Baris terakhir persis:
FILE: catatan/riset/<nama-file>.md | STATUS: <siap untuk Sekar/perlu sumber tambahan/perlu keputusan Bos> | TOPIK: <judul kerja> | FAKTA: <jumlah fakta inti>""")
        path = resolve("dimas", field(reply, "FILE"), f"catatan/riset/{TODAY}-*.md")
        status = field(reply, "STATUS") or "?"
        topik = field(reply, "TOPIK") or path.stem
        ok = "siap" in status.lower()
        dc.result("dimas", f"📚 Paket riset: {topik}", "ok" if ok else "ditolak",
                  f"Status Dimas: **{status}**" + ("" if ok else "\nTopik dibatalkan sesuai aturan sumber-tepercaya."),
                  [("Fakta inti", field(reply, "FAKTA") or "-"), ("Percobaan", f"{attempt}/{max_attempts}")], [path])
        if ok:
            say("dimas", pesan(reply, f"Sekar, paket riset '{topik}' sudah siap ya.") + f"\n📎 Paket riset: {dc.mention('dimas')}")
            done("dimas", f"Topik: {topik}")
            run.topik, run.riset, run.slug = topik, path, path.stem
            kendali.mulai_kerja(run.slug)  # penanda kerja → panel tahu produksi ini sedang berjalan
            return
        say("dimas", pesan(reply, f"Raka, topik '{topik}' kubatalkan karena sumbernya belum cukup."))
        rejected.append(f"{topik} ({status})")
        if attempt < max_attempts:
            done("dimas", f"Topik '{topik}' kurang sumber — ganti topik")
            say("raka", "Oke Dimas, aturan sumber memang nomor satu 👍 Coba cari topik lain yang sumbernya lebih mapan ya.")
    done("dimas", f"Paket riset belum siap: {status}")
    raise StageError(f"paket riset berstatus '{status}' setelah {max_attempts} topik")


# ---------------------------------------------------------------------------- 2. naskah (Sekar)
def ask_sekar(run: Run, revisi_dari: str | None = None, temuan: str | None = None) -> str:
    rel_riset = f"../dimas/catatan/riset/{run.riset.name}"
    if not temuan:
        working("sekar", "Menulis naskah + storyboard" + (" + bahan Threads" if THREADS_AKTIF else ""))
        if run.kartun:
            how = ("Format: **VIDEO KARTUN 2D BERCERITA, 40–50 detik**. Wajib skill `teknik-cerita` (alur 5 ketukan, 3 hook, 2 draf, "
                   "uji orang awam, rubrik) lalu skill `storyboard-kartun` (85–105 kata, 7–10 adegan, "
                   "brief animasi per adegan, field `tokoh`" + (" dan `threads`" if THREADS_AKTIF else "; field `threads` TIDAK perlu — Threads ditunda") + "). Tulis file naskah .md seperti skill `naskah-shorts` "
                   "(hook, naskah dibacakan, peta fakta, judul/deskripsi/tag) tetapi dengan panjang format kartun. "
                   "EFEK SUARA WAJIB LENGKAP di setiap adegan: 1 `latar` + 1–3 `sekali` dengan `kata` pemicunya (skill "
                   "storyboard-kartun butir 8) — jangan diirit, efek baru menambah pustaka. "
                   f"Pustaka efek suara yang sudah ada (pakai ulang id-nya bila cocok): {sfx.library_summary()}.")
        else:
            how = ("Jalankan skill `naskah-shorts` lengkap, termasuk storyboard (skill `storyboard-json`"
                   + (", **termasuk field `threads`**)." if THREADS_AKTIF else "; field `threads` TIDAK perlu — Threads ditunda)."))
        task = f"""TUGAS PRODUKSI — {run.label} ({TODAY})
Paket riset: `{rel_riset}`. Channel: `{CHANNEL}` (profil suara `default` di ../bayu/catatan/profil-suara.md).
{how}
Simpan: `catatan/naskah/{run.slug}.md` dan `catatan/naskah/{run.slug}.storyboard.json`.
{PESAN_RULE} Pesan untuk Bayu & Nadia (judul, panjang, hal yang perlu diperhatikan saat suara/visual)."""
    else:
        working("sekar", f"Revisi dari {revisi_dari.title()}")
        task = f"""REVISI — {run.label} ({TODAY})
File: `catatan/naskah/{run.slug}.md` dan `catatan/naskah/{run.slug}.storyboard.json` (paket riset `{rel_riset}`).
{revisi_dari.title()} mengembalikan pekerjaanmu dengan temuan berikut:
---
{temuan}
---
Perbaiki HANYA bagian yang ditujukan kepadamu (skill `naskah-shorts` bagian Revisi; format kartun: skill `storyboard-kartun`). Jangan mengubah fakta di luar paket riset.
Simpan ulang kedua file (naskah & storyboard harus tetap konsisten).
{PESAN_RULE} Pesan untuk {revisi_dari.title()} (apa yang sudah kamu ubah)."""
    return ask("sekar", task + "\nBaris terakhir persis:\nKATA: <jumlah kata naskah> | STATUS: <siap untuk Bayu & Nadia/perlu revisi>")


def stage_naskah(run: Run) -> None:
    reply = ask_sekar(run)
    run.sb = load_json(run.sb_path) if run.sb_path.is_file() else {"_json_error": "file storyboard tidak ada"}
    errs = validate_storyboard(run.sb, run.fmt)
    if errs:  # pemeriksaan format otomatis — atas nama Nadia (pemakai storyboard)
        temuan = "\n".join(f"- {e}" for e in errs)
        say("nadia", f"Sekar, storyboard-nya belum bisa dibaca template video: {'; '.join(errs)}. Tolong dibetulkan ya 🙏")
        dc.result("sekar", f"✍️ Naskah: {run.judul}", "revisi", "Storyboard tidak lolos pemeriksaan format template.",
                  [("Temuan", temuan)], [run.naskah_md, run.sb_path])
        reply = ask_sekar(run, "nadia", temuan)
        run.sb = load_json(run.sb_path)
        errs = validate_storyboard(run.sb, run.fmt)
        if errs:
            raise StageError("storyboard tetap tidak valid: " + "; ".join(errs))
    words = sum(len(k.split()) for k in run.sb["naskah"])
    dc.result("sekar", f"✍️ Naskah: {run.judul}", "ok", f"**Hook:** {run.sb['naskah'][0]}" + (f"\n\n**Post Threads:**\n{run.sb.get('threads', {}).get('teks', '-')}" if THREADS_AKTIF else ""),
              [("Kata", str(words)), ("Perkiraan durasi", f"±{words / WORDS_PER_SEC:.0f} dtk"), ("Scene", str(len(run.sb["scenes"])))],
              [run.naskah_md, run.sb_path])
    say("sekar", pesan(reply, f"Bayu, Nadia — naskah '{run.judul}' sudah siap ({words} kata).") + f"\n📎 Naskah & storyboard: {dc.mention('sekar')}")
    done("sekar", f"Naskah {words} kata, {len(run.sb['scenes'])} scene" + (" + bahan Threads" if THREADS_AKTIF else ""))


# ---------------------------------------------------------------------------- 3. suara (Bayu)
def make_audio(run: Run) -> dict:
    working("bayu", "Membuat narasi (Gemini Achird) + normalisasi -14 LUFS")
    res = make_narration(run.sb["naskah"], TEAM / "bayu", run.out, CHANNEL, dur_range=FORMATS[run.fmt]["dur"])
    r = res["report"]
    rep_md = TEAM / "bayu/catatan/audio" / f"{run.slug}.md"
    rep_md.parent.mkdir(exist_ok=True)
    rep_md.write_text(
        f"# Laporan Audio: {run.slug}\nTanggal: {TODAY} · dibuat pipeline (tts.py)\n\n"
        + "\n".join(f"- {k}: {v}" for k, v in r.items() if k != "masalah")
        + "\n\n## Hasil cek standar-audio\n" + ("\n".join(f"- ❌ {m}" for m in r["masalah"]) or "- ✅ semua butir lolos") + "\n",
        encoding="utf-8")
    mp3 = run.out / "narasi.mp3"
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(res["wav"]), "-b:a", "128k", str(mp3)], check=True)
    res["mp3"], res["report_md"] = mp3, rep_md
    return res


def stage_suara(run: Run) -> None:
    for attempt in (1, 2):
        run.audio = make_audio(run)
        r = run.audio["report"]
        fields = [("Durasi", f"{r['durasi_dtk']} dtk"), ("Kenyaringan", f"{r['loudness_lufs']} LUFS"),
                  ("True peak", f"{r['true_peak_dbtp']} dBTP"), ("Timestamp kata", f"{r['kata_bertimestamp']}/{r['kata_naskah']}"),
                  ("Suara", f"{r['profil']['voice'].split('-')[2].replace('Neural', '')} {r['profil']['rate']}")]
        files = [run.audio["mp3"], run.audio["report_md"]]
        dur_issue = [m for m in r["masalah"] if m.startswith("durasi")]
        if dur_issue and attempt == 1:
            lo, hi = FORMATS[run.fmt]["dur"]
            over = r["durasi_dtk"] > hi
            target = FORMATS[run.fmt]["target_kata"]
            msg = (f"Sekar, audionya jadi {r['durasi_dtk']} detik — {f'kepanjangan, maksimal {hi}' if over else f'kependekan, minimal {lo}'}. "
                   f"Tolong {'dipangkas' if over else 'ditambah'} jadi sekitar {target} kata ya 🙏")
            dc.result("bayu", f"🎙️ Narasi: {run.judul}", "revisi", f"Durasi di luar batas Shorts.\n{'; '.join(dur_issue)}", fields, files)
            say("bayu", msg + f"\n🎧 Dengar hasilnya: {dc.mention('bayu')}")
            done("bayu", f"Audio {r['durasi_dtk']} dtk — dikembalikan ke Sekar")
            old = dict(run.sb)
            reply = ask_sekar(run, "bayu", f"- {msg}\n- Sesuaikan juga `kalimat` di storyboard" + (" dan field threads" if THREADS_AKTIF else "") + " bila perlu.")
            run.sb = load_json(run.sb_path)
            if validate_storyboard(run.sb, run.fmt):
                raise StageError("storyboard revisi tidak valid")
            run.revisions.append("panjang naskah (Bayu)")
            say("sekar", pesan(reply, "Bayu, naskahnya sudah kusesuaikan panjangnya, coba lagi ya."))
            done("sekar", "Revisi panjang naskah selesai")
            if old.get("naskah") == run.sb.get("naskah"):
                raise StageError("naskah tidak berubah setelah revisi durasi")
            continue
        # Keputusan Bos 2026-10-15: audio di luar target (kenyaringan/puncak/jeda) TIDAK menghentikan produksi — hanya
        # catatan. Yang tetap memblokir: durasi (batas Shorts) dan timestamp kata (subtitle).
        blokir = [m for m in r["masalah"] if m.startswith("durasi") or m.startswith("timestamp")]
        catatan = [m for m in r["masalah"] if m not in blokir]
        if blokir:
            dc.result("bayu", f"🎙️ Narasi: {run.judul}", "ditolak", "Audio tidak bisa dipakai:\n" + "\n".join(blokir), fields, files)
            done("bayu", "Audio bermasalah: " + "; ".join(blokir))
            raise StageError("audio tidak bisa dipakai: " + "; ".join(blokir))
        dc.result("bayu", f"🎙️ Narasi: {run.judul}", "ok",
                  ("Catatan (tidak menghentikan produksi, keputusan Bos): " + "; ".join(catatan)) if catatan else "Semua butir standar-audio lolos.",
                  fields, files)
        say("bayu", f"Nadia, suaranya sudah jadi — {r['durasi_dtk']} detik, {r['loudness_lufs']} LUFS, dan semua "
                    f"{r['kata_naskah']} kata ada timestamp-nya buat subtitle. Silakan dirender 🎬\n🎧 Narasi: {dc.mention('bayu')}")
        done("bayu", f"Audio {r['durasi_dtk']} dtk · {r['loudness_lufs']} LUFS · {r['kata_bertimestamp']}/{r['kata_naskah']} kata")
        return


# ---------------------------------------------------------------------------- 4. render (Nadia)
def video_props(run: Run) -> dict:
    base = {"words": run.audio["words"], "sentences": run.audio["sentences"], "audio": "narasi.wav",
            "durationSec": round(run.audio["report"]["durasi_dtk"], 2), "theme": THEME}
    if run.kartun:
        return base | {"episode": run.slug, **({"sfx": run.extra["sfx"]} if run.extra.get("sfx") else {}),
                       **({"music": run.extra["music"]} if run.extra.get("music") else {}),
                       "scenes": [{"id": sc["id"], "kalimat": sc["kalimat"], **({"caption": sc["caption"]} if sc.get("caption") else {})}
                                  for sc in run.sb["scenes"]]}
    return base | {"scenes": run.sb["scenes"], "channelName": CHANNEL_NAME}


def copy_extra_audio(run: Run, pub: Path) -> None:
    for f in run.extra.get("_files", []):
        if Path(f).is_file():
            shutil.copy(f, pub / Path(f).name)


def render_video(run: Run) -> None:
    pub = run.out / "public"
    pub.mkdir(exist_ok=True)
    shutil.copy(run.audio["wav"], pub / "narasi.wav")
    copy_extra_audio(run, pub)
    props = video_props(run)
    (run.out / "props.json").write_text(json.dumps(props, ensure_ascii=False))
    video = run.out / "video.mp4"
    t0 = time.time()
    subprocess.run([konf.NPX, "remotion", "render", "src/index.ts", "Cartoon" if run.kartun else "Short", str(video), "--props", str(run.out / "props.json"),
                    "--concurrency", "2", "--crf", "20", "--public-dir", str(pub), "--log", "error"],
                   cwd=REMOTION, check=True, timeout=40 * 60)
    info = ffprobe(video)
    v = next(s for s in info["streams"] if s["codec_type"] == "video")
    num, den = v["r_frame_rate"].split("/")
    dur = float(info["format"]["duration"])
    run.rend = {"resolusi": f"{v['width']}×{v['height']}", "fps": round(int(num) / int(den), 2), "durasi_dtk": round(dur, 2),
                "ukuran_mb": round(video.stat().st_size / 1e6, 1), "waktu_render_dtk": round(time.time() - t0), "masalah": []}
    if (v["width"], v["height"]) != (1080, 1920):
        run.rend["masalah"].append("resolusi bukan 1080×1920")
    if abs(run.rend["fps"] - 30) > 0.1:
        run.rend["masalah"].append("fps bukan 30")
    if dur > 60:
        run.rend["masalah"].append("durasi > 60 dtk")
    fdir = TEAM / "nadia/catatan/render" / run.slug
    fdir.mkdir(parents=True, exist_ok=True)
    for old in fdir.glob("frame-*.jpg"):
        old.unlink()
    frames = []
    for i, t in enumerate([0.6, dur * 0.25, dur * 0.5, dur * 0.75, max(0, dur - 1.5)], 1):
        f = fdir / f"frame-{i}-{t:.1f}s.jpg"
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{t:.2f}", "-i", str(video),
                        "-frames:v", "1", "-vf", "scale=540:-1", "-q:v", "3", str(f)], check=True)
        frames.append(f.name)
    rows = "\n".join(f"| {i} | {s.get('type') or s.get('id')} | {s.get('kalimat')} | {s.get('text') or s.get('value') or s.get('aksi') or ''} |"
                     for i, s in enumerate(run.sb["scenes"], 1))
    (fdir / "laporan-render.md").write_text(
        f"# Laporan Render: {run.slug}\nTanggal: {TODAY} · template `Short` tema `default`\n\n"
        + "\n".join(f"- {k}: {val}" for k, val in run.rend.items() if k != "masalah")
        + "\n- cek otomatis: " + ("; ".join(run.rend["masalah"]) or "lolos (resolusi, fps, durasi)")
        + f"\n\n## Scene\n| # | type | kalimat | teks |\n|---|---|---|---|\n{rows}\n\n## Frame sampel\n"
        + "\n".join(f"- {f}" for f in frames) + "\n- threads.png (kartu Threads 1080×1350)\n", encoding="utf-8")


def render_card(run: Run) -> None:
    if not THREADS_AKTIF or not run.sb.get("threads"):
        return
    th = run.sb["threads"]
    card = {"label": "Fakta hari ini", "title": th["kartu_judul"], "points": th["kartu_poin"],
            "footer": "Versi videonya ada di YouTube Shorts", "theme": THEME, "channelName": CHANNEL_NAME}
    (run.out / "card.json").write_text(json.dumps(card, ensure_ascii=False))
    png = run.out / "threads.png"
    subprocess.run([konf.NPX, "remotion", "still", "src/index.ts", "ThreadsCard", str(png), "--props", str(run.out / "card.json"),
                    "--log", "error"], cwd=REMOTION, check=True, timeout=10 * 60)
    fdir = TEAM / "nadia/catatan/render" / run.slug
    fdir.mkdir(parents=True, exist_ok=True)
    shutil.copy(png, fdir / "threads.png")


def post_render(run: Run, what: str, to: str, note: str) -> None:
    rd = run.rend
    dc.result("nadia", f"🎬 {what}: {run.judul}", "ok", note,
              [("Resolusi", rd.get("resolusi", "-")), ("Durasi", f"{rd.get('durasi_dtk')} dtk"),
               ("Ukuran", f"{rd.get('ukuran_mb')} MB"), ("Waktu render", f"{rd.get('waktu_render_dtk')} dtk")],
              [run.out / "video.mp4", run.out / "threads.png"])


def stage_audio_extra(run: Run) -> None:
    """Bayu: efek suara (pustaka/ElevenLabs) per adegan + musik latar sesuai suasana."""
    # Paket berbayar (keputusan Bos 2026-10-20): efek suara lengkap, maks 4 per adegan (1 latar + efek sekali)
    cues = [dict(c, _scene=i) for i, sc in enumerate(run.sb["scenes"]) for c in (sc.get("suara") or [])[:sfx.MAX_PER_SCENE]]
    mood = (run.sb.get("musik") or "tenang").lower()
    working("bayu", "Menyiapkan efek suara & musik latar")
    files, notes = sfx.ensure(cues, log)
    entries, used = [], []
    for c in cues:
        f = files.get(sfx.slug(c.get("id") or c.get("prompt", "")))
        if f:
            latar = c.get("jenis") != "sekali"
            e = {"scene": c["_scene"], "file": f.name, "loop": latar, "volume": 0.22 if latar else 0.5}
            if not latar:  # bunyi sekali: tepat di kata pemicunya, atau disebar merata di adegan (tidak menumpuk)
                sekali = [x for x in cues if x["_scene"] == c["_scene"] and x.get("jenis") == "sekali"]
                e.update(sfx.waktu_bunyi(run.sb["scenes"][c["_scene"]], run.audio["words"], run.audio["sentences"],
                                         c.get("kata"), sekali.index(c), len(sekali)))
            entries.append(e)
            used.append(f)
    music = sfx.pick_music(mood, run.slug)
    run.extra = {"sfx": entries, "_files": [str(f) for f in used] + ([str(music)] if music else []),
                 "credit_elevenlabs": sfx.any_free(used)}
    if music:
        run.extra["music"] = {"file": music.name, "volume": 0.1}
    (run.out / "audio-extra.json").write_text(json.dumps(run.extra, ensure_ascii=False, indent=1))
    uniq = sorted({f.stem for f in used})
    note = ("Efek: " + (", ".join(uniq) or "-") + f"\nMusik ({mood}): " + (music.name if music else "belum ada lagu di pustaka — tanpa musik")
            + ("\nCatatan: " + "; ".join(notes) if notes else ""))
    dc.result("bayu", f"🔊 Efek suara & musik: {run.judul}", "ok", note, [("Pustaka efek", f"{len(sfx.index())} efek")],
              [f for f in {f: None for f in used}][:4])
    say("bayu", f"Nadia, efek suaranya siap ({len(uniq)} efek: {', '.join(uniq) or '-'})"
                + (f", musik latar suasana {mood}." if music else f". Musik suasana {mood} belum ada di pustaka, jadi tanpa musik dulu.")
                + " Sudah kupasang per adegan, tinggal digambar 🎬")
    done("bayu", f"Efek suara {len(uniq)} · musik {'ada' if music else 'belum ada'}")


def stage_render(run: Run) -> None:
    if run.kartun:
        stage_audio_extra(run)
        return stage_kartun(run)
    working("nadia", "Render video 1080×1920" + (" + kartu Threads" if THREADS_AKTIF else ""))
    render_video(run)
    render_card(run)
    if run.rend["masalah"]:
        done("nadia", "Render bermasalah: " + "; ".join(run.rend["masalah"]))
        raise StageError("render tidak lolos cek otomatis: " + "; ".join(run.rend["masalah"]))
    post_render(run, "Video", "laras", "Video Shorts" + (" + kartu Threads" if THREADS_AKTIF else "") + ", tema `default`. Cek otomatis (resolusi, fps, durasi) lolos.")
    say("nadia", f"Laras, videonya sudah jadi — {run.rend['durasi_dtk']} detik, {len(run.sb['scenes'])} scene"
                 + (", plus kartu Threads-nya" if THREADS_AKTIF else "") + f". Tolong dicek ya 🙏\n🎬 Tonton di sini: {dc.mention('nadia')}")
    done("nadia", f"Render selesai — {run.rend['durasi_dtk']} dtk, {run.rend['ukuran_mb']} MB ({run.rend['waktu_render_dtk']} dtk)")


# ---------------------------------------------------------------------------- 4b. kartun (Nadia menulis episode)
def check_episode(code: str) -> list[str]:
    errs = []
    for m in re.finditer(r"^\s*import\s+(?:type\s+)?.*?from\s+['\"]([^'\"]+)['\"]", code, re.M):
        if m.group(1) not in EPISODE_IMPORTS:
            errs.append(f"impor tidak diizinkan: '{m.group(1)}' (hanya react, remotion, ../parts, ../kit, ../bulat)")
    bad = sorted({m.group(0) for m in EPISODE_FORBIDDEN.finditer(code)})
    if bad:
        errs.append("kode terlarang di episode: " + ", ".join(bad))
    if "export const SCENES" not in code:
        errs.append("file harus mengekspor `export const SCENES: Record<string, React.FC<{ dur: number }>>`")
    return errs


def write_episode_index() -> None:
    eps = sorted(p.stem for p in EPISODES_DIR.glob("*.tsx"))
    lines = ["// DIBUAT OTOMATIS oleh pipeline (produksi.py) — jangan diubah manual.", "import type React from 'react'"]
    lines += [f"import {{ SCENES as E{i} }} from './{e}'" for i, e in enumerate(eps)]
    lines += ["", "export const EPISODES: Record<string, Record<string, React.FC<{ dur: number }>>> = {"]
    lines += [f"  '{e}': E{i}," for i, e in enumerate(eps)] + ["}", ""]
    EPISODES_DIR.mkdir(parents=True, exist_ok=True)  # folder kosong tidak ikut paket/git pada pemasangan baru
    (EPISODES_DIR / "index.ts").write_text("\n".join(lines), encoding="utf-8")


def uninstall_episode(run: Run) -> None:
    (EPISODES_DIR / f"{run.slug}.tsx").unlink(missing_ok=True)
    write_episode_index()


def install_episode(run: Run) -> list[str]:
    """Salin episode Nadia ke template, cek keamanan & TypeScript. Kembalikan daftar error (kosong = lolos)."""
    if not run.episode_src.is_file():
        return [f"file episode belum ada: catatan/kartun/{run.slug}/episode.tsx"]
    code = run.episode_src.read_text(encoding="utf-8")
    errs = check_episode(code)
    missing = [sc["id"] for sc in run.sb["scenes"] if not re.search(rf"\b{sc['id']}\s*:", code)]
    if missing:
        errs.append("SCENES belum memuat id: " + ", ".join(missing))
    if errs:
        return errs
    dst = EPISODES_DIR / f"{run.slug}.tsx"
    dst.write_text(code, encoding="utf-8")
    write_episode_index()
    p = subprocess.run([konf.NPX, "tsc", "--noEmit", "-p", "."], cwd=REMOTION, capture_output=True, text=True, timeout=300)
    if p.returncode != 0:
        out = [ln.replace(f"src/cartoon/episodes/{run.slug}.tsx", "episode.tsx") for ln in (p.stdout + p.stderr).splitlines() if ln.strip()]
        uninstall_episode(run)
        return out[:25] or ["tsc gagal tanpa pesan"]
    return []


def render_stills(run: Run) -> list[Path]:
    """1 cuplikan per adegan (tengah kalimat-kalimatnya) untuk diperiksa Nadia & Laras."""
    pub = run.out / "public"
    pub.mkdir(exist_ok=True)
    shutil.copy(run.audio["wav"], pub / "narasi.wav")
    copy_extra_audio(run, pub)
    (run.out / "props.json").write_text(json.dumps(video_props(run), ensure_ascii=False))
    run.render_dir.mkdir(parents=True, exist_ok=True)
    for old in run.render_dir.glob("adegan-*.jpg"):
        old.unlink()
    files = []
    for i, sc in enumerate(run.sb["scenes"], 1):
        a = run.audio["sentences"][sc["kalimat"][0] - 1]["start"]
        b = run.audio["sentences"][sc["kalimat"][-1] - 1]["end"]
        f = run.render_dir / f"adegan-{i}.jpg"
        subprocess.run([konf.NPX, "remotion", "still", "src/index.ts", "Cartoon", str(f), "--frame", str(int((a + b) / 2 * 30)),
                        "--image-format", "jpeg", "--scale", "0.5", "--props", str(run.out / "props.json"),
                        "--public-dir", str(pub), "--log", "error"], cwd=REMOTION, check=True, timeout=300)
        files.append(f)
    return files


def nadia_fix(run: Run, why: str, detail: str) -> None:
    ask("nadia", f"""PERBAIKAN EPISODE KARTUN — {run.label} ({TODAY})
File: `catatan/kartun/{run.slug}/episode.tsx` (skill `kartun-cerita`). {why}:
---
{detail}
---
Perbaiki dengan Edit (jangan tulis ulang seluruh file kecuali perlu). Pustaka: {REMOTION}/src/cartoon/.
Baris terakhir persis:
DIPERBAIKI: <ringkas apa yang diubah>""", [REMOTION / "src"])


def build_episode(run: Run, max_fix: int = 2) -> None:
    errs = install_episode(run)
    for _ in range(max_fix):
        if not errs:
            return
        log("   episode belum lolos cek: " + "; ".join(errs[:3]))
        nadia_fix(run, "Pipeline menolak episode karena error berikut", "\n".join(errs))
        errs = install_episode(run)
    if errs:
        raise StageError("episode kartun tidak lolos cek kode: " + "; ".join(errs[:3]))


def stage_kartun(run: Run) -> None:
    working("nadia", "Menggambar & menganimasikan episode kartun")
    run.episode_src.parent.mkdir(parents=True, exist_ok=True)
    reply = ask("nadia", f"""TUGAS PRODUKSI — {run.label} ({TODAY}) — VIDEO KARTUN 2D
Storyboard kartun: ../sekar/catatan/naskah/{run.slug}.storyboard.json (naskah: {run.slug}.md).
Durasi narasi {run.audio['report']['durasi_dtk']} dtk; waktu tiap kalimat (dtk): {json.dumps(run.audio['sentences'])}.
Template & pustaka (baca saja): {REMOTION}/src/cartoon/ — parts.tsx, kit.tsx, episodes/contoh-poon-lim.tsx.
Jalankan skill `kartun-cerita` (+ `prinsip-animasi`): tulis `catatan/kartun/{run.slug}/episode.tsx` dengan SCENES untuk
semua id adegan di storyboard. Gaya visual: pustaka saat ini (flat).
{PESAN_RULE} Pesan untuk Laras (apa yang kamu gambar, bagian yang perlu dicek).
Baris terakhir persis:
EPISODE: catatan/kartun/{run.slug}/episode.tsx | ADEGAN: <jumlah> | BARU: <properti/tokoh baru yang kamu gambar, atau ->""", [REMOTION / "src"])
    build_episode(run)
    # Nadia memeriksa cuplikannya sendiri (1 putaran perbaikan)
    stills = render_stills(run)
    working("nadia", "Memeriksa cuplikan adegan")
    review = ask("nadia", f"""PERIKSA CUPLIKAN — {run.label} ({TODAY})
Cuplikan tengah tiap adegan episode `{run.slug}`: {', '.join(f'catatan/render/{run.slug}/{f.name}' for f in stills)}.
Lihat SETIAP gambar dengan Read dan bandingkan dengan storyboard ../sekar/catatan/naskah/{run.slug}.storyboard.json.
Periksa (skill `kartun-cerita` & `prinsip-animasi`): adegan cocok dengan aksi/latar storyboard, aksi utama terbaca,
tidak ada benda menutupi wajah, tidak ada yang terpotong/di area subtitle (bawah), tokoh konsisten.
Jika ada masalah: perbaiki `catatan/kartun/{run.slug}/episode.tsx` dengan Edit.
{PESAN_RULE} Pesan untuk Laras (apa yang kamu gambar, apa yang sudah kamu cek/perbaiki dari cuplikan, bagian yang perlu dicek).
Baris terakhir persis:
CUPLIKAN: <OK/DIPERBAIKI> | CATATAN: <ringkas>""", [REMOTION / "src"])
    if "DIPERBAIKI" in (field(review, "CUPLIKAN") or "").upper():
        log("   Nadia memperbaiki episode setelah melihat cuplikan")
        build_episode(run)
        render_stills(run)
    render_video(run)
    render_card(run)
    if run.rend["masalah"]:
        done("nadia", "Render bermasalah: " + "; ".join(run.rend["masalah"]))
        raise StageError("render tidak lolos cek otomatis: " + "; ".join(run.rend["masalah"]))
    baru = field(reply, "BARU") or "-"
    dc.result("nadia", f"🎬 Video kartun: {run.judul}", "ok",
              f"Episode kartun {len(run.sb['scenes'])} adegan. Gambar baru: {baru}\nCatatan cek cuplikan: {field(review, 'CATATAN') or '-'}",
              [("Durasi", f"{run.rend['durasi_dtk']} dtk"), ("Ukuran", f"{run.rend['ukuran_mb']} MB"),
               ("Waktu render", f"{run.rend['waktu_render_dtk']} dtk")],
              [run.out / "video.mp4", run.out / "threads.png", run.episode_src])
    say("nadia", pesan(review, pesan(reply, f"Laras, video kartunnya sudah jadi ({run.rend['durasi_dtk']} dtk). Tolong dicek ya 🙏"))
        + f"\n🎬 Tonton di sini: {dc.mention('nadia')}")
    done("nadia", f"Kartun selesai — {run.rend['durasi_dtk']} dtk, {run.rend['ukuran_mb']} MB")


# ---------------------------------------------------------------------------- 5. QC (Laras) + revisi otomatis
def ask_laras(run: Run, rnd: int, changes: str = "") -> tuple[str, str, list[str], Path, str]:
    working("laras", "Quality control" + (f" putaran {rnd}" if rnd > 1 else " video" + (" + Threads" if THREADS_AKTIF else "")))
    qa_file = f"catatan/qa/{run.slug}" + (f"-r{rnd}" if rnd > 1 else "") + ".md"
    kartun_note = ("\n- FORMAT KARTUN: cuplikan tiap adegan `adegan-N.jpg` di folder render yang sama, kode episode di "
                   f"../nadia/catatan/kartun/{run.slug}/episode.tsx. Cek juga: adegan cocok dengan storyboard (latar/aksi), aksi "
                   "terbaca, tidak ada benda menutupi wajah, tidak ada yang di area subtitle, tokoh konsisten, tidak ada gambar "
                   "yang aneh/menyeramkan. Masalah gambar/animasi → kembalikan ke Nadia." if run.kartun else "")
    threads_note = ("Periksa juga post Threads (teks + kartu): fakta, ejaan, panjang ≤ 500 karakter." if THREADS_AKTIF
                    else "Threads DITUNDA (keputusan Bos) — abaikan field/kartu Threads; jangan jadikan temuan.")
    audio_note = ""
    if run.extra.get("sfx"):
        audio_note = ("\nEfek suara video ini dari pustaka Bayu (`../bayu/catatan/sfx/DAFTAR.md`, dibuat ElevenLabs"
                      + (", paket GRATIS → deskripsi wajib memuat kredit \"Efek suara: ElevenLabs\" & tidak untuk channel dimonetisasi"
                         if run.extra.get("credit_elevenlabs") else "") + ")."
                      + (" Musik latar: " + run.extra["music"]["file"] + " (pustaka musik Bos, bebas royalti)." if run.extra.get("music") else ""))
    ulang = ""
    if rnd > 1:
        ulang = (f"\nIni PUTARAN {rnd}: pekerjaan sudah direvisi ({changes}). Periksa apakah temuan putaran sebelumnya "
                 f"(../laras/catatan/qa/ — laporanmu sendiri ada di catatan/qa/) sudah beres, dan bahwa revisi tidak merusak bagian lain.")
    reply = ask("laras", f"""TUGAS PRODUKSI — {run.label} ({TODAY})
Jalankan skill `qa-shorts` untuk produksi `{run.slug}`:
- Paket riset: ../dimas/catatan/riset/{run.riset.name}
- Naskah & storyboard: ../sekar/catatan/naskah/{run.slug}.md dan .storyboard.json (field `threads` = bahan post Threads)
- Laporan audio: ../bayu/catatan/audio/{run.slug}.md · profil & kamus di ../bayu/catatan/
- Laporan render, frame sampel, kartu Threads: ../nadia/catatan/render/{run.slug}/ (lihat gambarnya dengan Read){kartun_note}{ulang}
{threads_note}{audio_note}
Nama channel "{CHANNEL_NAME}" hanya contoh (channel belum ada) — bukan temuan.

ATURAN STATUS: REVISI hanya jika ada FILE yang harus diubah rekan (naskah/storyboard/threads → Sekar; pelafalan → Bayu;
fakta/sumber → Dimas; gambar/animasi kartun → Nadia). Catatan urutan/waktu posting untuk Yoga BUKAN alasan REVISI — tulis di "Catatan untuk Bos".
Simpan laporan ke `{qa_file}`.
{PESAN_RULE} Jika REVISI: pesan untuk rekan yang harus memperbaiki — sebut apa yang salah, kenapa, dan usul perbaikannya.
Jika LOLOS: pesan untuk Yoga.
Baris terakhir persis:
QA: <LOLOS/REVISI> | KEMBALI: <nama rekan dipisah koma, atau -> | FILE: {qa_file} | RINGKAS: <≤ 15 kata>""")
    qa = (field(reply, "QA") or "REVISI").upper()
    qa = "LOLOS" if "LOLOS" in qa else "REVISI"
    back = [n.strip().lower() for n in (field(reply, "KEMBALI") or "").split(",") if n.strip().lower() in S]
    path = resolve("laras", field(reply, "FILE"), f"catatan/qa/{run.slug}*.md")
    return qa, field(reply, "RINGKAS") or "", back, path, pesan(reply, "")


def stage_qa(run: Run) -> tuple[str, Path]:
    changes = ""
    for rnd in range(1, MAX_QA_ROUNDS + 1):
        qa, ringkas, back, qa_path, msg = ask_laras(run, rnd, changes)
        status = "ok" if qa == "LOLOS" else "revisi"
        dc.result("laras", f"🔍 Quality control: {run.judul}" + (f" (putaran {rnd})" if rnd > 1 else ""), status,
                  f"**{qa}** — {ringkas}", [("Dikembalikan ke", ", ".join(n.title() for n in back) or "-")], [qa_path])
        if qa == "LOLOS":
            say("laras", (msg or "Yoga, videonya lolos QC, silakan disiapkan paketnya.") + f"\n📋 Laporan QC: {dc.mention('laras')}")
            done("laras", f"QA LOLOS: {ringkas}")
            return qa, qa_path
        say("laras", (msg or f"{', '.join(n.title() for n in back)} — ada yang perlu direvisi: {ringkas}") + f"\n📋 Detail temuan: {dc.mention('laras')}")
        done("laras", f"QA REVISI: {ringkas}")
        if rnd == MAX_QA_ROUNDS:
            say("raka", f"{konf.SAPAAN}, setelah {MAX_QA_ROUNDS} putaran QC masih ada temuan dari Laras ({ringkas}). "
                        f"Paketnya tetap kusiapkan, tapi mohon Bos putuskan dulu sebelum tayang.")
            return qa, qa_path
        changes = apply_revisions(run, back, qa_path.read_text(encoding="utf-8"))


def apply_revisions(run: Run, back: list[str], temuan: str, dari: str = "laras") -> str:
    """Kembalikan ke tahap yang bertanggung jawab (temuan Laras / masukan Bos lewat Raka), lalu bangun ulang hanya yang berubah."""
    D = dari.title()
    if "dimas" in back:
        raise StageError(f"{D} mengembalikan ke Dimas (fakta/sumber) — butuh riset ulang, produksi dihentikan untuk keputusan Bos")
    old = json.loads(json.dumps(run.sb))
    did = []
    if "sekar" in back:
        reply = ask_sekar(run, dari, temuan)
        run.sb = load_json(run.sb_path)
        if validate_storyboard(run.sb, run.fmt):
            raise StageError("storyboard hasil revisi tidak valid")
        say("sekar", pesan(reply, f"{D}, sudah kurevisi sesuai masukanmu.") + f"\n📎 Versi baru: {dc.mention('sekar')}")
        done("sekar", f"Revisi dari {D} selesai")
        did.append("naskah/storyboard (Sekar)")
    redo_tts = old.get("naskah") != run.sb.get("naskah")
    if "bayu" in back:
        working("bayu", "Memperbarui pengaturan suara")
        reply = ask("bayu", f"""REVISI — {run.label} ({TODAY})
{D} menemukan masalah audio/suara pada produksi `{run.slug}`:
---
{temuan}
---
Perbarui `catatan/kamus-pelafalan.md` (pelafalan, skill `kamus-pelafalan`) dan/atau profil `default` di
`catatan/profil-suara.md` (kecepatan/nada, skill `profil-suara`) untuk bagian yang ditujukan kepadamu.
Pipeline akan membuat ulang suaranya setelah kamu selesai.
{PESAN_RULE} Pesan untuk {D}.
Baris terakhir persis:
UBAH: <apa yang diubah>""")
        say("bayu", pesan(reply, f"{D}, pengaturan suaranya sudah kuperbarui, suaranya kubuat ulang."))
        did.append("pengaturan suara (Bayu)")
        redo_tts = True
    if redo_tts:
        stage_suara(run)
    redo_video = redo_tts or old.get("scenes") != run.sb.get("scenes")
    redo_card = THREADS_AKTIF and old.get("threads") != run.sb.get("threads")
    # Hanya suara yang berubah → episode tidak perlu ditulis ulang (durasi adegan mengikuti timestamp baru); cukup render ulang.
    if run.kartun and ("nadia" in back or old.get("scenes") != run.sb.get("scenes") or old.get("naskah") != run.sb.get("naskah")):
        working("nadia", "Revisi episode kartun")
        detail = temuan + ("\n- Storyboard/naskah juga berubah — sesuaikan adegan." if old != run.sb else "")
        nadia_fix(run, f"{D} mengembalikan episode kartunmu dengan temuan berikut", detail)
        build_episode(run)
        render_stills(run)
        did.append("episode kartun (Nadia)")
        redo_video = True
    if not (redo_video or redo_card):
        if "nadia" in back and not did:
            raise StageError("temuan visual butuh perubahan template — perlu pengembang, produksi dihentikan")
        if did:
            run.revisions.append(", ".join(did))
        return ", ".join(did) or "tanpa perubahan file"
    working("nadia", "Render ulang " + (("video + kartu" if THREADS_AKTIF else "video") if redo_video else "kartu Threads"))
    if redo_video:
        render_video(run)
    render_card(run)
    what = (("video + kartu Threads" if THREADS_AKTIF else "video") if redo_video else "kartu Threads")
    post_render(run, "Render ulang", "laras", f"Render ulang {what} setelah revisi: {', '.join(did)}.")
    say("nadia", f"{'Laras' if dari == 'laras' else 'Laras, Raka'}, {what} sudah kurender ulang dengan versi revisi. Tolong dicek lagi ya 🙏\n🎬 Versi baru: {dc.mention('nadia')}")
    done("nadia", f"Render ulang {what} selesai")
    did.append(f"render ulang {what} (Nadia)")
    run.revisions.append(", ".join(did))
    return ", ".join(did)


# ---------------------------------------------------------------------------- 6. publikasi (Yoga) & 7. laporan (Raka)
def stage_publikasi(run: Run, qa: str) -> dict:
    working("yoga", "Menyiapkan paket publikasi YouTube" + (" + Threads" if THREADS_AKTIF else ""))
    threads_task = ('Tambahkan objek "threads": {"teks": <dari field threads.teks storyboard, ≤ 500 karakter>, "gambar": "threads.png", '
                    '"jadwal": <setelah video tayang>}. Post Threads hanya boleh tayang SETELAH video tayang.' if THREADS_AKTIF
                    else "Threads DITUNDA (keputusan Bos) — jangan buat objek threads.")
    credit = ("\nVideo memakai efek suara ElevenLabs paket gratis → WAJIB tambahkan baris \"Efek suara: ElevenLabs\" di "
              "deskripsi (syarat lisensi paket gratis; tidak untuk channel yang dimonetisasi)." if run.extra.get("credit_elevenlabs") else "")
    reply = ask("yoga", f"""TUGAS PRODUKSI — {run.label} ({TODAY})
Video `{run.slug}` selesai; status QC Laras: {qa} (laporan terbaru di ../laras/catatan/qa/{run.slug}*.md).
Jadwal tayang: **pukul {jam_tayang_utama()}** pada tanggal produksi ini sesuai jadwal mingguan di catatan/jadwal-tayang.md (keputusan Bos); isi "publish_at" dengan zona {konf.OFFSET}.
Siapkan paket publikasi (skill `publikasi-youtube` + `jadwal-tayang`) dari naskah ../sekar/catatan/naskah/{run.slug}.md:
`catatan/publikasi/{run.slug}.json`. Ini UJI COBA: belum ada channel/Drive/API, jadi isi "channel": "uji-coba",
"video_drive_id": "belum-diunggah", dan tambahkan "status": "uji coba — tidak dipublikasikan".
{threads_task}
JANGAN menulis ke riwayat-tayang.md (belum ada yang tayang).{credit}
{PESAN_RULE} Pesan untuk {konf.SAPAAN}: judul, jadwal usulan, dan minta Bos menonton lalu memberi persetujuan.
Baris terakhir persis:
FILE: catatan/publikasi/{run.slug}.json | JUDUL: <judul final> | JADWAL: <waktu {konf.ZONA_LABEL}>""")
    path = resolve("yoga", field(reply, "FILE"), f"catatan/publikasi/{run.slug}*.json")
    pub = load_json(path)
    thr = (pub.get("threads") or {}).get("teks") or (run.sb.get("threads") or {}).get("teks") or ""
    if THREADS_AKTIF and thr:
        (run.out / "threads.txt").write_text(thr, encoding="utf-8")
    shutil.copy(path, run.out / "publikasi.json")
    judul = field(reply, "JUDUL") or pub.get("judul", run.judul)
    dc.result("yoga", f"📦 Paket publikasi: {judul}", "tunggu",
              f"**Deskripsi:**\n{pub.get('deskripsi', '-')[:1500]}" + (f"\n\n**Post Threads:**\n{thr}" if THREADS_AKTIF and thr else ""),
              [("Jadwal video", field(reply, "JADWAL") or pub.get("publish_at", "-")), ("QC Laras", qa),
               ("Tag", ", ".join(pub.get("tags", []))[:300])],
              [run.out / "video.mp4", run.out / "threads.png", path], components=dc.approval_buttons(run.slug))
    import pengaturan
    if pengaturan.persetujuan_otomatis(run.slug, qa, log):
        run.extra["otomatis"] = True
        say("yoga", f"{konf.SAPAAN}, paket '{judul}' lolos QC Laras → **disetujui otomatis** dan langsung kujadwalkan tayang ✅\n"
                    f"📦 Paketnya di {dc.mention('yoga')}")
        done("yoga", f"Paket siap — {judul} (disetujui otomatis)")
    else:
        say("yoga", pesan(reply, f"{konf.SAPAAN}, paket '{judul}' siap. Mohon ditonton dulu ya.")
            + f"\n📦 Paket lengkap + tombol ✅/❌: {dc.mention('yoga')}")
        done("yoga", f"Paket siap — {judul} (menunggu ✅ Bos)")
    pub["_judul"] = judul
    return pub


def report(run: Run, qa: str, pub: dict) -> None:
    working("raka", "Merangkum hasil produksi")
    menit = round((time.time() - run.t0) / 60, 1)
    rev = f"{len(run.revisions)} revisi ({'; '.join(run.revisions)})" if run.revisions else "tanpa revisi"
    say("raka", f"{konf.SAPAAN}, {run.label} selesai dalam {menit} menit ✅\n"
                f"• Topik: {run.topik}\n• Judul: {pub.get('_judul', run.judul)}\n"
                f"• Video {run.rend.get('durasi_dtk')} dtk · QC Laras: **{qa}** · {rev}\n"
                + (f"Lolos QC → sudah disetujui otomatis & dijadwalkan tayang ✅" if run.extra.get("otomatis")
                   else f"Video dan paketnya menunggu persetujuan Bos di {dc.mention('yoga')} 🙏"))
    done("raka", f"{run.label} selesai — QC {qa}, " + ("disetujui otomatis" if run.extra.get("otomatis") else "menunggu review Bos"))
    log(f"SELESAI dalam {menit} menit → {run.out}")


# ---------------------------------------------------------------------------- utama
LOCK = OUTPUT / ".produksi.lock"


def acquire_lock() -> bool:
    """Satu produksi dalam satu waktu (VPS 2 vCPU & kuota Claude terbatas)."""
    OUTPUT.mkdir(exist_ok=True)
    import lisensi
    import sistem
    try:
        lisensi.wajib("produksi")
    except lisensi.TidakAktif as e:
        log(str(e))
        raise SystemExit(4)
    pid = sistem.kunci_dipegang(LOCK)
    if pid:
        log(f"Produksi lain masih berjalan (pid {pid}) — dibatalkan")
        return False
    LOCK.write_text(str(os.getpid()))
    atexit.register(lambda: LOCK.unlink(missing_ok=True))
    return True


def fail(run: Run, stage: str, e: Exception) -> int:
    log(f"❌ GAGAL di tahap {stage}: {e}")
    kc.office_event({"type": "agent_completed", "agentId": S[stage].id, "result": f"GAGAL: {str(e)[:70]}", "silent": True})
    reason = str(e)
    if "limit" in reason.lower():
        reason = "kuota Claude Pro sedang habis — bisa dilanjutkan setelah reset"
    dc.error(f"{run.label} berhenti di tahap {stage.title()}: {e}")
    say("raka", f"{konf.SAPAAN}, {run.label} berhenti di tahap {stage.title()}: {reason}. Detailnya di {dc.mention('error-log')}.")
    return 1


def save_meta(run: Run) -> None:
    (run.out / "run.json").write_text(json.dumps({"label": run.label, "topik": run.topik, "fmt": run.fmt}, ensure_ascii=False))


def load_run(slug: str, label: str | None) -> Run:
    """Muat produksi yang sudah ada dari file-filenya (untuk --resume / --revisi)."""
    out = OUTPUT / slug
    meta = json.loads((out / "run.json").read_text()) if (out / "run.json").is_file() else {}
    run = Run(label or meta.get("label") or "Uji coba", meta.get("fmt", "fakta"))
    run.slug, run.out = slug, out
    kendali.mulai_kerja(run.slug)  # penanda kerja → panel tahu produksi ini sedang berjalan
    run.riset = TEAM / "dimas/catatan/riset" / f"{slug}.md"
    m = re.search(r"^# Paket Riset:\s*(.+)$", run.riset.read_text(encoding="utf-8"), re.M)
    run.topik = meta.get("topik") or (m.group(1).strip() if m else slug)
    run.sb = load_json(run.sb_path)
    words = json.loads((out / "words.json").read_text())
    run.audio = {"report": json.loads((out / "audio-report.json").read_text()), "words": words["words"],
                 "sentences": words["sentences"], "wav": out / "narasi.wav"}
    info = ffprobe(out / "video.mp4")
    run.rend = {"durasi_dtk": round(float(info["format"]["duration"]), 2)}
    if (out / "audio-extra.json").is_file():
        run.extra = json.loads((out / "audio-extra.json").read_text())
    save_meta(run)
    return run


def finish(run: Run) -> int:
    stage = "laras"
    try:
        qa, _ = stage_qa(run)
        stage = "yoga"; pub = stage_publikasi(run, qa)
        stage = "raka"; report(run, qa, pub)
        return 0
    except Exception as e:
        return fail(run, stage, e)


def main(label: str, fmt: str = "fakta") -> int:
    run = Run(label, fmt)
    working("raka", f"Membuka {label}")
    say("raka", f"Halo tim 👋 {label} dimulai. Alurnya Dimas → Sekar → Bayu → Nadia → Laras → Yoga. "
                f"Dimas, silakan cari topiknya ya — ingat, tiap fakta minimal 2 sumber.")
    done("raka", "Tugas dibagi: Dimas → Sekar → Bayu → Nadia → Laras → Yoga")
    stage = "dimas"
    try:
        stage_riset(run)
        run.out = OUTPUT / run.slug
        run.out.mkdir(exist_ok=True)
        save_meta(run)
        stage = "sekar"; stage_naskah(run)
        stage = "bayu"; stage_suara(run)
        stage = "nadia"; stage_render(run)
    except Exception as e:
        if run.kartun and run.slug:
            uninstall_episode(run)
        return fail(run, stage, e)
    return finish(run)


def resume(slug: str, label: str | None) -> int:
    """Lanjutkan dari QC memakai hasil yang sudah ada (mis. setelah kuota Claude habis)."""
    run = load_run(slug, label)
    say("raka", f"Tim, {run.label} ({run.topik}) kita lanjutkan dari tahap QC ya. Laras, silakan 🙏")
    return finish(run)


def dari_suara(slug: str) -> int:
    """Lanjutkan dari tahap Bayu (riset & naskah sudah ada), mis. setelah TTS gagal."""
    out = OUTPUT / slug
    meta = json.loads((out / "run.json").read_text()) if (out / "run.json").is_file() else {}
    run = Run(meta.get("label") or "Uji coba", meta.get("fmt", "fakta"))
    run.slug, run.out, run.topik = slug, out, meta.get("topik") or slug
    kendali.mulai_kerja(run.slug)  # penanda kerja → panel tahu produksi ini sedang berjalan
    run.riset = TEAM / "dimas/catatan/riset" / f"{slug}.md"
    run.sb = load_json(run.sb_path)
    say("raka", f"Tim, {run.label} ({run.topik}) kita lanjutkan dari tahap suara ya. Bayu, silakan 🙏")
    stage = "bayu"
    try:
        stage_suara(run)
        stage = "nadia"; stage_render(run)
    except Exception as e:
        if run.kartun:
            uninstall_episode(run)
        return fail(run, stage, e)
    return finish(run)


def dari_naskah(slug: str) -> int:
    """Lanjutkan dari tahap Sekar (riset sudah ada), mis. setelah kuota habis saat menulis naskah."""
    out = OUTPUT / slug
    meta = json.loads((out / "run.json").read_text()) if (out / "run.json").is_file() else {}
    run = Run(meta.get("label") or "Uji coba", meta.get("fmt", "fakta"))
    run.slug, run.out, run.topik = slug, out, meta.get("topik") or slug
    kendali.mulai_kerja(run.slug)  # penanda kerja → panel tahu produksi ini sedang berjalan
    run.riset = TEAM / "dimas/catatan/riset" / f"{slug}.md"
    say("raka", f"Tim, {run.label} ({run.topik}) kita lanjutkan dari tahap naskah ya. Sekar, silakan 🙏")
    stage = "sekar"
    try:
        stage_naskah(run)
        stage = "bayu"; stage_suara(run)
        stage = "nadia"; stage_render(run)
    except Exception as e:
        if run.kartun:
            uninstall_episode(run)
        return fail(run, stage, e)
    return finish(run)


def revisi_bos(slug: str, alasan: str) -> int:
    """Bos menolak lewat tombol ❌ — Raka menentukan siapa yang memperbaiki, revisi, QC ulang, paket baru."""
    run = load_run(slug, None)
    stage = "raka"
    try:
        working("raka", "Meneruskan masukan Bos ke tim")
        reply = ask("raka", f"""REVISI DARI BOS — {run.label} ({TODAY})
{konf.SAPAAN} menolak video `{slug}` ("{run.judul}") lewat tombol ❌ dengan alasan:
"{alasan}"

Bahan: naskah & storyboard ../sekar/catatan/naskah/{slug}.md dan .storyboard.json, paket riset ../dimas/catatan/riset/{slug}.md.
Tentukan siapa yang harus memperbaiki (skill `alur-produksi`):
- Sekar: naskah, hook, judul, teks layar, deskripsi, teks/kartu Threads
- Bayu: suara (kecepatan, nada, pelafalan)
- Dimas: topik/fakta/sumber (berarti riset ulang)
- Nadia: tampilan/template visual (berarti perlu pengembang)
Tulis instruksi revisi yang jelas dan spesifik, berdasarkan alasan Bos. JANGAN menulis atau mengubah file apa pun.
{PESAN_RULE} Pesan untuk rekan yang kamu tugaskan (sebut masukan Bos dan apa yang harus diubah).
Baris terakhir persis:
KEMBALI: <nama, dipisah koma> | INSTRUKSI: <instruksi revisi dalam satu baris>""")
        back = [n.strip().lower() for n in (field(reply, "KEMBALI") or "sekar").split(",") if n.strip().lower() in S] or ["sekar"]
        instruksi = field(reply, "INSTRUKSI") or alasan
        say("raka", pesan(reply, f"{', '.join(n.title() for n in back)}, Bos minta revisi: {alasan}"))
        done("raka", f"Masukan Bos diteruskan ke {', '.join(n.title() for n in back)}")
        temuan = f"- Masukan {konf.SAPAAN} (tombol ❌): {alasan}\n- Instruksi Raka: {instruksi}"
        stage = back[0]
        apply_revisions(run, back, temuan, dari="raka")
    except Exception as e:
        return fail(run, stage, e)
    return finish(run)


if __name__ == "__main__":
    args = sys.argv[1:]
    if not acquire_lock():
        sys.exit(2)
    if len(args) >= 2 and args[0] == "--resume":
        sys.exit(resume(args[1], args[2] if len(args) > 2 else None))
    if len(args) >= 2 and args[0] == "--dari-naskah":
        sys.exit(dari_naskah(args[1]))
    if len(args) >= 2 and args[0] == "--dari-suara":
        sys.exit(dari_suara(args[1]))
    if len(args) >= 3 and args[0] == "--revisi":
        sys.exit(revisi_bos(args[1], args[2]))
    if args and args[0] == "--kartun":
        sys.exit(main(args[1] if len(args) > 1 else "Uji kartun", "kartun"))
    sys.exit(main(args[0] if args else "Uji coba"))
