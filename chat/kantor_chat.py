"""Kantor AI — layanan chat: setiap karyawan bisa ditanya langsung oleh Bos.

Alur: polling GET /chat di server Claude-Office → pesan baru dari Bos → tentukan penerima
(awali dengan nama, mis. "@Dimas ..." atau "Sekar, ..."; tanpa nama = Raka) → `claude -p`
(akun Pro) dengan persona karyawan itu → POST /chat/reply atas nama karyawan tersebut.
Selama menjawab, karyawan tampil di mejanya (tugas "Membalas chat" tidak dihitung sebagai
pekerjaan produksi).

Hanya modul standar Python. Jalankan:  python3 kantor_chat.py
"""

from __future__ import annotations

import json
import logging
import os
import re
import subprocess
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
import sys
from pathlib import Path

sys.path.insert(0, str(next((p for p in (Path(__file__).resolve().parent.parent / n for n in ("kantor-pipeline", "pipeline")) if p.is_dir()), Path(__file__).resolve().parent)))
import konfigurasi as konf  # noqa: E402  (jalur, pemilik, zona waktu — kantor.toml)

SERVER = os.environ.get("OFFICE_SERVER", "http://127.0.0.1:3334")
BOSS_NAME = os.environ.get("BOSS_NAME", konf.SAPAAN)
CLAUDE_BIN = os.environ.get("CLAUDE_BIN", str(Path(konf.CLAUDE_BIN)))
MODEL = os.environ.get("CHAT_MODEL", "sonnet")
WORKDIR = Path(os.environ.get("CHAT_WORKDIR", str(konf.TIM)))
POLL_SECONDS = float(os.environ.get("CHAT_POLL_SECONDS", "3"))
CLAUDE_TIMEOUT = int(os.environ.get("CHAT_CLAUDE_TIMEOUT", "180"))
HISTORY_LIMIT = 20
STATE_FILE = konf.rahasia("chat") / "last-ts"
TOKEN_FILE = konf.RUMAH / ".agent-office" / "auth-token"
PERSONA_FILE = Path(__file__).with_name("persona.md")
from siapkan_tim import isi_templat  # noqa: E402  (penanda {{SAPAAN}} dll. di persona edisi kosong)

# Karyawan membalas hanya lewat chat; tidak boleh mengubah server.
ALLOWED_TOOLS = "Read,Glob,Grep,WebSearch,WebFetch"
DISALLOWED_TOOLS = "Bash,Edit,Write,NotebookEdit"
# Karyawan yang punya ruang kerja sendiri (folder + skill + CLAUDE.md) boleh memakai skill
# dan menulis HANYA di folder catatan/ miliknya.
WORKSPACE_TOOLS = "Read,Glob,Grep,WebSearch,WebFetch,Skill,Write(catatan/**),Edit(catatan/**)"
WORKSPACE_DISALLOWED = "Bash,NotebookEdit"
DOCS_DIR = WORKDIR / "docs"
# Siklus perbaikan: hanya Manajer yang boleh menulis pedoman.md karyawan (setelah ✅ Bos — diatur skill siklus-perbaikan).
# Perintah operasional kantor untuk Raka (daftar tetap di kantor_cli.py — bukan terminal bebas)
KANTOR_CLI = konf.KANTOR_CLI
MANAGER_EXTRA_TOOLS = (f",Write(/{WORKDIR}/*/pedoman.md),Edit(/{WORKDIR}/*/pedoman.md)"
                       f",Bash({KANTOR_CLI}:*),Bash(kantor:*)")
MANAGER_DISALLOWED = "NotebookEdit"  # Bash lain tetap tertolak karena tidak ada di daftar izin (mode non-interaktif)
MANAGER_MODEL = os.environ.get("MANAGER_MODEL", "claude-opus-5-5")
MANAGER_TIMEOUT = int(os.environ.get("MANAGER_TIMEOUT", "600"))
MANAGER_SESSION = konf.rahasia("chat") / "raka-session"   # sesi percakapan Raka (ingatan seperti Claude)

log = logging.getLogger("kantor-chat")


@dataclass(frozen=True)
class Staff:
    id: str
    name: str
    role: str        # role di kantor visual (menentukan avatar & warna di chat)
    jabatan: str
    keahlian: str
    workspace: str | None = None   # nama folder di WORKDIR, mis. "raka"
    model: str | None = None       # model khusus (mis. "opus"); default CHAT_MODEL


STAFF = [
    Staff("assistant-claude", konf.nama_staf("raka"), "assistant", "Manajer",
          "Kamu memimpin dan MENGOPERASIKAN kantor atas perintah Bos dalam bahasa sehari-hari: mengatur Profil Channel "
          "(status, target, jadwal, jam tayang, urutan produksi), memberi tugas ke karyawan yang berwenang, memimpin rapat, "
          "dan menjalankan produksi — semuanya lewat perintah `kantor` (lihat CLAUDE.md-mu). Kerjakan, jangan hanya "
          "menyarankan; untuk pertanyaan sangat teknis boleh arahkan Bos ke rekan yang tepat.", workspace="raka",
          model=MANAGER_MODEL),
    Staff("staff-riset", konf.nama_staf("dimas"), "staff-riset", "Riset Konten",
          "Keahlianmu: mencari dan menilai topik YouTube Shorts, membaca tren, memeriksa sumber & fakta, "
          "menilai potensi niche. Boleh memakai pencarian web untuk menjawab.", workspace="dimas"),
    Staff("staff-penulis", konf.nama_staf("sekar"), "staff-penulis", "Penulis Naskah",
          "Keahlianmu: naskah Shorts 30–60 detik (±100–130 kata), hook 3 detik pertama, struktur cerita, "
          "call-to-action, gaya bahasa yang enak didengar.", workspace="sekar", model="opus"),
    Staff("staff-suara", konf.nama_staf("bayu"), "staff-suara", "Pengisi Suara",
          "Keahlianmu: text-to-speech (Edge TTS, pilihan suara id-ID seperti Gadis & Ardi, ElevenLabs), "
          "tempo, intonasi, jeda, pelafalan, dan kualitas audio.", workspace="bayu"),
    Staff("staff-editor", konf.nama_staf("nadia"), "staff-editor", "Editor Video",
          "Keahlianmu: motion graphics dengan Remotion, format vertikal 1080×1920, subtitle per kata, "
          "transisi, musik latar & ducking, gaya visual channel.", workspace="nadia", model="opus"),
    Staff("staff-qa", konf.nama_staf("laras"), "staff-qa", "Quality Control",
          "Keahlianmu: memeriksa kualitas video & naskah, ketepatan fakta, ejaan, durasi, serta kepatuhan "
          "kebijakan YouTube (inauthentic/mass-produced content, label konten sintetis).", workspace="laras"),
    Staff("staff-publisher", konf.nama_staf("yoga"), "staff-publisher", "Publisher",
          "Keahlianmu: Google Drive, YouTube Data API (upload, jadwal tayang, audit proyek API), judul, "
          "deskripsi, tag, dan jam tayang terbaik.", workspace="yoga"),
    Staff("staff-analis", konf.nama_staf("tari"), "staff-analis", "Analis Data",
          "Keahlianmu: YouTube Analytics (views, retensi, swipe-away, pertumbuhan subscriber), membaca pola "
          "performa, dan memberi rekomendasi berbasis data.", workspace="tari"),
]
BY_NAME = {s.name.lower(): s for s in STAFF}
BY_ID = {s.workspace: s for s in STAFF}  # id tetap (raka, dimas, …) walau nama tampilan diganti
MANAGER = BY_ID["raka"]
ADDRESS_RE = re.compile(r"^\s*@?(" + "|".join(BY_NAME) + r")\b[\s,:;.!?-]*", re.IGNORECASE)


def http(method: str, path: str, body: dict | None = None, auth: bool = False, timeout: float = 5):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(SERVER + path, data=data, method=method)
    req.add_header("Content-Type", "application/json")
    if auth and TOKEN_FILE.exists():
        req.add_header("Authorization", "Bearer " + TOKEN_FILE.read_text().strip())
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read()
        return json.loads(raw) if raw else {}


def office_event(payload: dict) -> None:
    """Status karyawan di kantor visual. Kegagalan diabaikan."""
    try:
        http("POST", "/event", payload, auth=True, timeout=1)
    except Exception:
        pass


def ai_paused() -> bool:
    try:
        return bool(http("GET", "/chat/cron-state").get("paused"))
    except Exception:
        return False


def load_last_ts() -> int:
    try:
        return int(STATE_FILE.read_text().strip())
    except Exception:
        return int(time.time() * 1000)


def save_last_ts(ts: int) -> None:
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    STATE_FILE.write_text(str(ts))


def addressee(text: str) -> tuple[Staff, str]:
    """Penerima pesan: nama di awal pesan ("@Dimas ...", "Sekar, ..."), default Raka."""
    m = ADDRESS_RE.match(text)
    if not m:
        return MANAGER, text
    rest = text[m.end():].strip()
    return BY_NAME[m.group(1).lower()], rest or text


def format_history(messages: list[dict]) -> str:
    lines = []
    for m in messages[-HISTORY_LIMIT:]:
        if m.get("isSystem") or m.get("sender") == "system":
            continue
        lines.append(f"{m.get('sender', '?')}: {m.get('text', '')}")
    return "\n".join(lines)


def team_status() -> str:
    """Status kerja nyata dari server kantor (sumber yang sama dengan papan TIM KANTOR)."""
    try:
        busy = {b["id"]: b.get("status", "") for b in http("GET", "/roster").get("staffBusy", [])}
    except Exception:
        return "(status tim tidak dapat dibaca saat ini)"
    lines = []
    for s in STAFF:
        status = busy.get(s.id, "")
        working = status and not status.lower().startswith(("membalas chat", "gagal membalas chat"))
        lines.append(f"- {s.name} ({s.jabatan}): {'BEKERJA — ' + status if working else 'tidak ada tugas produksi'}")
    return "\n".join(lines)


# Folder catatan karyawan lain yang boleh DIBACA (serah terima antar tahap). Keputusan Bos (raka/catatan) dibaca semua.
EXTRA_READ = {
    "sekar": ["dimas/catatan", "bayu/catatan"],   # paket riset Dimas, profil suara Bayu
    "bayu": ["sekar/catatan"],                     # naskah dari Sekar
    "nadia": ["sekar/catatan", "bayu/catatan"],    # storyboard Sekar, profil suara Bayu
    "laras": ["dimas/catatan", "sekar/catatan", "bayu/catatan", "nadia/catatan"],  # QA membaca semua tahap
    "yoga": ["sekar/catatan", "laras/catatan"],    # metadata dari naskah, laporan QA
    "tari": ["yoga/catatan", "dimas/catatan"],     # riwayat tayang, bank ide
    # Manajer: akses folder kerja semua karyawan (baca catatan; tulis HANYA pedoman.md lewat MANAGER_EXTRA_TOOLS)
    "raka": ["dimas", "sekar", "bayu", "nadia", "laras", "yoga", "tari"],
}


# ---------------------------------------------------------------- memori kerja bersama
# Pipeline produksi, bot Discord, dan chat ini menulis ke jurnal yang sama, sehingga #aktivitas, chat pribadi,
# dan pekerjaan sungguhan selalu konsisten (karyawan tahu apa yang sudah & sedang dikerjakan).
JURNAL_TIM = WORKDIR / "docs" / "aktivitas.md"
JURNAL_MAX = 400
KEPUTUSAN = WORKDIR / "raka" / "catatan" / "keputusan.md"


def jurnal_file(staff: Staff | None) -> Path | None:
    return WORKDIR / staff.workspace / "catatan" / "jurnal-kerja.md" if staff and staff.workspace else None


def jurnal(nama: str, teks: str, pribadi_saja: bool = False) -> None:
    """Catat satu kejadian kerja: ke jurnal tim (docs/aktivitas.md) dan jurnal pribadi karyawan itu."""
    staff = BY_NAME.get(nama.lower()) or BY_ID.get(nama.lower())
    line = f"- {time.strftime('%Y-%m-%d %H:%M')} · {staff.name if staff else nama.title()}: {' '.join(str(teks).split())[:500]}\n"
    targets = [] if pribadi_saja else [(JURNAL_TIM, "# Jurnal Tim (otomatis)\n\nSemua percakapan kerja & hasil tim, terbaru di bawah.\n\n")]
    if jurnal_file(staff):
        targets.append((jurnal_file(staff), f"# Jurnal Kerja {staff.name} (otomatis)\n\nYang sudah kamu kerjakan & bicarakan, terbaru di bawah.\n\n"))
    for f, header in targets:
        try:
            body = [l for l in (f.read_text(encoding="utf-8").splitlines(keepends=True) if f.exists() else []) if l.startswith("- ")]
            f.write_text(header + "".join((body + [line])[-JURNAL_MAX:]), encoding="utf-8")
        except Exception:
            log.exception("gagal menulis jurnal %s", f)


def _tail(f: Path | None, n: int, prefix: str = "- ") -> str:
    try:
        lines = [l.rstrip() for l in f.read_text(encoding="utf-8").splitlines() if l.startswith(prefix)]
    except Exception:
        return ""
    return "\n".join(lines[-n:])


def work_context(staff: Staff) -> str:
    """Konteks kerja nyata untuk chat: jurnal pribadi, jurnal tim, keputusan Bos terbaru."""
    own = _tail(jurnal_file(staff), 20)
    team = _tail(JURNAL_TIM, 35)
    rows = _tail(KEPUTUSAN, 10, "| 20")
    try:  # Profil Channel (status, target, jadwal, urutan) — ditulis pipeline/kanal.py
        kanal = (DOCS_DIR / "channel.md").read_text(encoding="utf-8")[:4000]
    except Exception:
        kanal = ""
    return (
        "=== MEMORI KERJAMU (data nyata, lebih baru dari ingatanmu — jawab konsisten dengan ini) ===\n"
        f"Channel kantor (Profil Channel terbaru):\n{kanal or '(belum ada)'}\n\n"
        f"Jurnal kerja pribadimu (terbaru di bawah):\n{own or '(belum ada)'}\n\n"
        f"Jurnal tim / percakapan di #aktivitas (terbaru di bawah):\n{team or '(belum ada)'}\n\n"
        f"Keputusan Bos terbaru (tanggal | kategori | keputusan | berlaku | sumber):\n{rows or '(belum ada)'}\n"
        "Jika Bos menanyakan sesuatu yang tidak ada di sini, katakan jujur kamu tidak tahu atau akan mengecek.\n"
        "=== AKHIR MEMORI ===\n\n"
    )


def build_system(staff: Staff) -> str:
    """Persona + pedoman karyawan (dipakai chat & pipeline produksi)."""
    system = (
        f"Kamu adalah **{staff.name}**, {staff.jabatan} di Kantor AI. {staff.keahlian}\n\n"
        + isi_templat(PERSONA_FILE.read_text(encoding="utf-8"))
    )
    pedoman = WORKDIR / staff.workspace / "pedoman.md" if staff.workspace else None
    if pedoman and pedoman.is_file():
        system += ("\n\n## PEDOMAN-MU (aturan hasil belajar yang disetujui Bos — wajib dipatuhi, berlaku di atas skill)\n"
                   + pedoman.read_text(encoding="utf-8"))
    return system


def build_prompt(staff: Staff, history: str, questions: list[str]) -> tuple[str, str]:
    system = build_system(staff)
    prompt = (
        work_context(staff)
        + "Status tim saat ini (data nyata dari server kantor; pakai ini bila ditanya siapa yang bekerja):\n"
        f"{team_status()}\n\n"
        "Riwayat chat kantor terbaru (paling bawah = paling baru):\n"
        f"{history}\n\n"
        f"Pesan baru dari Bos untukmu ({staff.name}):\n"
        + "\n".join(f"- {t}" for t in questions)
        + f"\n\nBalas sebagai {staff.name}. Tulis HANYA isi balasan chat-nya."
    )
    return system, prompt


PENGATURAN = WORKDIR / "docs" / "pengaturan.json"   # diatur dari panel (pipeline/pengaturan.py)


def model_staf(staff: Staff) -> str:
    """Model AI karyawan: pilihan Bos di panel (Tim) bila ada, selain itu bawaan."""
    try:
        m = (json.loads(PENGATURAN.read_text(encoding="utf-8")).get("tim", {}).get(staff.id) or {}).get("model")
        if m:
            return m
    except Exception:
        pass
    return staff.model or MODEL


def build_cmd(staff: Staff, system: str, prompt: str, output_format: str = "json") -> tuple[list[str], Path]:
    """Perintah claude -p + folder kerja untuk seorang karyawan (dipakai chat & alat uji)."""
    cmd = [CLAUDE_BIN, "-p", prompt, "--model", model_staf(staff), "--output-format", output_format, "--append-system-prompt", system]
    if output_format == "stream-json":
        cmd.append("--verbose")
    ws = WORKDIR / staff.workspace if staff.workspace else None
    if not (ws and ws.is_dir()):
        return cmd + ["--allowedTools", ALLOWED_TOOLS, "--disallowedTools", DISALLOWED_TOOLS], WORKDIR
    tools = WORKSPACE_TOOLS + (MANAGER_EXTRA_TOOLS if staff.id == MANAGER.id else "")
    cmd += ["--allowedTools", tools, "--disallowedTools", MANAGER_DISALLOWED if staff.id == MANAGER.id else WORKSPACE_DISALLOWED,
            "--add-dir", str(DOCS_DIR)]
    reads = ([] if staff.workspace == "raka" else ["raka/catatan"]) + EXTRA_READ.get(staff.workspace, [])
    for rel in reads:
        if (WORKDIR / rel).is_dir():
            cmd += ["--add-dir", str(WORKDIR / rel)]
    return cmd, ws


def _catat_pemakaian(staf: str, data: dict) -> None:
    """Catatan pemakaian Claude untuk halaman Kuota (format sama dengan pipeline/pemakaian.py)."""
    try:
        u = data.get("usage") or {}
        baris = {"waktu": time.strftime("%Y-%m-%dT%H:%M:%S"), "jenis": "claude", "staf": staf, "sumber": "chat",
                 "model": ",".join((data.get("modelUsage") or {}).keys()) or None, "masuk": int(u.get("input_tokens") or 0),
                 "keluar": int(u.get("output_tokens") or 0),
                 "cache": int(u.get("cache_read_input_tokens") or 0) + int(u.get("cache_creation_input_tokens") or 0),
                 "biaya": round(float(data.get("total_cost_usd") or 0), 4), "galat": bool(data.get("is_error"))}
        with (konf.OUTPUT / f"pemakaian-{time.strftime('%Y-%m')}.jsonl").open("a", encoding="utf-8") as f:
            f.write(json.dumps(baris, ensure_ascii=False) + "\n")
    except Exception:
        pass


def _jalankan(cmd: list[str], workdir: Path, questions: list[str], timeout: int, staf: str = "?") -> dict:
    # permintaan asal Bos ikut ke tugas/rapat yang mungkin diberikan Raka (`kantor tugas` → tindak lanjut sesuai permintaan)
    env = dict(os.environ, KANTOR_DARI=" | ".join(questions)[:500])
    proc = subprocess.run(cmd, cwd=workdir, capture_output=True, text=True, timeout=timeout, env=env)
    try:
        data = json.loads(proc.stdout)
    except json.JSONDecodeError:
        raise RuntimeError(f"keluaran claude tidak valid (exit {proc.returncode}): {proc.stderr[-300:] or proc.stdout[-300:]}")
    _catat_pemakaian(staf, data)
    if data.get("is_error"):
        raise RuntimeError(str(data.get("result") or data.get("subtype") or "error")[:300])
    return data


def memori_raka() -> str:
    try:
        return (WORKDIR / "raka/catatan/memori.md").read_text(encoding="utf-8")[-6000:]
    except Exception:
        return ""


def ask_claude(staff: Staff, history: str, questions: list[str]) -> str:
    system, prompt = build_prompt(staff, history, questions)
    if staff.id != MANAGER.id:
        cmd, workdir = build_cmd(staff, system, prompt)
        return (_jalankan(cmd, workdir, questions, CLAUDE_TIMEOUT, staff.name).get("result") or "").strip()
    # Raka: SESI BERKELANJUTAN — percakapan sebelumnya diingat (seperti aplikasi Claude), ditambah ingatan jangka
    # panjang catatan/memori.md yang ia rawat sendiri (tetap ada walau sesi diganti).
    mem = memori_raka()
    prompt = f"=== INGATAN JANGKA PANJANGMU (catatan/memori.md) ===\n{mem or '(masih kosong)'}\n=== AKHIR INGATAN ===\n\n" + prompt
    cmd, workdir = build_cmd(staff, system, prompt)
    sid = MANAGER_SESSION.read_text().strip() if MANAGER_SESSION.is_file() else ""
    try:
        data = _jalankan(cmd + (["--resume", sid] if sid else []), workdir, questions, MANAGER_TIMEOUT, staff.name)
    except RuntimeError as e:
        if not sid or "limit" in str(e).lower():
            raise
        log.warning("sesi Raka %s tidak bisa dilanjutkan (%s) — mulai sesi baru", sid, e)
        data = _jalankan(cmd, workdir, questions, MANAGER_TIMEOUT, staff.name)
    if data.get("session_id"):
        MANAGER_SESSION.parent.mkdir(parents=True, exist_ok=True)
        MANAGER_SESSION.write_text(data["session_id"])
    return (data.get("result") or "").strip()


def friendly_error(err: Exception) -> str:
    text = str(err).lower()
    if "limit" in text or "quota" in text or "usage" in text:
        return "Maaf Bos, kuota Claude sedang habis. Nanti saya coba lagi setelah kuotanya pulih."
    if isinstance(err, subprocess.TimeoutExpired):
        return "Maaf Bos, saya kelamaan mikir dan terpotong waktu. Bisa diulang pertanyaannya?"
    return "Maaf Bos, ada gangguan teknis saat saya membalas. Sudah tercatat di log server."


def reply(staff: Staff, text: str) -> None:
    http("POST", "/chat/reply", {"sender": staff.name, "role": staff.role, "text": text[:2000]})


def handle(staff: Staff, questions: list[str], all_msgs: list[dict]) -> None:
    log.info("pesan untuk %s: %s", staff.name, " | ".join(q[:80] for q in questions))
    office_event({"type": "agent_working", "agentId": staff.id, "status": "Membalas chat Bos"})
    try:
        http("POST", "/chat/typing", {"sender": staff.name})
    except Exception:
        pass
    try:
        import lisensi
        st = lisensi.status()
        if not st["aktif"]:
            reply(staff, f"Maaf Bos, kantor sedang berhenti karena lisensi tidak aktif ({st['alasan']}). "
                         "Buka panel → Lisensi untuk mengaktifkan atau memperpanjang.")
            return
        answer = ask_claude(staff, format_history(all_msgs), questions) or "Siap Bos."
        reply(staff, answer)
        jurnal(staff.name, f"(chat pribadi) Bos: {' / '.join(q[:160] for q in questions)} → aku: {answer[:220]}", pribadi_saja=True)
        office_event({"type": "agent_completed", "agentId": staff.id, "result": "Membalas chat Bos"})
    except Exception as err:  # noqa: BLE001 — layanan harus tetap hidup
        log.exception("gagal membalas (%s)", staff.name)
        reply(staff, friendly_error(err))
        office_event({"type": "agent_completed", "agentId": staff.id, "result": "Gagal membalas chat"})


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    WORKDIR.mkdir(parents=True, exist_ok=True)
    last_ts = load_last_ts()
    log.info("kantor-chat aktif (model=%s, workdir=%s, karyawan=%d)", MODEL, WORKDIR, len(STAFF))
    while True:
        time.sleep(POLL_SECONDS)
        try:
            data = http("GET", "/chat?since=0")
        except (urllib.error.URLError, OSError):
            continue
        messages = data.get("messages", [])
        new_from_boss = [m for m in messages if m.get("timestamp", 0) > last_ts and m.get("sender") == BOSS_NAME and not m.get("isSystem")]
        if messages:
            last_ts = max(last_ts, max(m.get("timestamp", 0) for m in messages))
            save_last_ts(last_ts)
        if not new_from_boss:
            continue
        if ai_paused():
            log.info("AI dimatikan dari tombol di kantor — pesan tidak dibalas")
            continue
        # Kelompokkan per penerima, urut sesuai pesan pertama
        groups: dict[str, tuple[Staff, list[str]]] = {}
        for m in new_from_boss:
            staff, text = addressee(m.get("text", ""))
            groups.setdefault(staff.id, (staff, []))[1].append(text)
        for staff, questions in groups.values():
            handle(staff, questions, messages)


if __name__ == "__main__":
    main()
