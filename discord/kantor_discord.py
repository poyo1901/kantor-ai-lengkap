"""Kantor AI — bot Discord.

- Membuat channel otomatis: kategori KANTOR AI (#perintah, #aktivitas, #error-log) dan TIM (satu channel per karyawan).
- Pesan Bos di #perintah → Raka; di channel karyawan → karyawan itu. Diteruskan ke chat kantor (POST /chat),
  jadi dijawab oleh layanan kantor-chat yang sama dengan website (satu otak, riwayat sinkron).
- Balasan karyawan (GET /chat) dikirim balik ke Discord sebagai kartu bernama + avatar.
- Percakapan dari website juga dicerminkan ke channel yang sesuai.
- Aktivitas kerja tim (websocket kantor) dikirim ke #aktivitas.
- Tombol ✅/❌ di kartu paket publikasi (#yoga): setuju → dicatat; tolak → kotak alasan → revisi otomatis
  (`produksi.py --revisi`). Event pipeline bertanda `silent` tidak diulang di #aktivitas.
- Hanya pemilik (DISCORD_OWNER_ID) yang bisa memerintah.
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
import re
import subprocess
import time
from collections import defaultdict, deque
from dataclasses import dataclass
from pathlib import Path

import aiohttp
import discord

SERVER = os.environ.get("OFFICE_SERVER", "http://127.0.0.1:3334")
WS_URL = os.environ.get("OFFICE_WS", "ws://127.0.0.1:3334/ws")
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import sistem as _sistem
import konfigurasi as _konf  # identitas pemilik & alamat panel dari kantor.toml milik pembeli
BOSS_NAME = os.environ.get("BOSS_NAME") or _konf.SAPAAN
OWNER_ID = int(os.environ.get("DISCORD_OWNER_ID") or _konf.DISCORD_PEMILIK or 0)
TOKEN_FILE = Path(os.environ.get("DISCORD_TOKEN_FILE", str(_konf.rahasia("discord") / "token")))
SITE_URL = os.environ.get("SITE_URL") or _konf.URL_PANEL
AVATAR_BASE = os.environ.get("AVATAR_BASE") or f"{SITE_URL}/_gw/assets/avatars"
POLL_SECONDS = 2.0

# Persetujuan video (tombol ✅/❌ dari pipeline produksi, custom_id `kantor:ok|no:<slug>`)
PIPE_PYTHON = Path(_konf.PYTHON)
PIPE_SCRIPT = _konf.KODE / "produksi.py"          # dari kantor.toml: benar di Windows maupun VPS
OUTPUT_DIR = _konf.OUTPUT
PIPE_LOCK = OUTPUT_DIR / ".produksi.lock"
APPROVAL_LOG = _konf.TIM / "yoga" / "catatan" / "persetujuan.md"
SLUG_RE = re.compile(r"^[a-z0-9-]{1,80}$")

CATEGORY_MAIN = "KANTOR AI"
CATEGORY_TEAM = "TIM"
CH_ACTIVITY, CH_ERROR = "aktivitas", "error-log"

log = logging.getLogger("kantor-discord")


@dataclass(frozen=True)
class Staff:
    id: str
    name: str
    jabatan: str
    channel: str      # nama channel Discord
    color: int
    avatar: str


STAFF = [
    Staff("assistant-claude", "Raka", "Manajer", "raka｜manajer", 0xCC785C, "raka"),
    Staff("staff-riset", "Dimas", "Riset Konten", "dimas｜riset-konten", 0x4CAF50, "dimas"),
    Staff("staff-penulis", "Sekar", "Penulis Naskah", "sekar｜penulis-naskah", 0xAB47BC, "sekar"),
    Staff("staff-suara", "Bayu", "Pengisi Suara", "bayu｜pengisi-suara", 0xFF6F00, "bayu"),
    Staff("staff-editor", "Nadia", "Editor Video", "nadia｜editor-video", 0x2ECC71, "nadia"),
    Staff("staff-qa", "Laras", "Quality Control", "laras｜quality-control", 0x3498DB, "laras"),
    Staff("staff-publisher", "Yoga", "Publisher", "yoga｜publisher", 0x607D8B, "yoga"),
    Staff("staff-analis", "Tari", "Analis Data", "tari｜analis-data", 0xE91E63, "tari"),
]
# Nama lama (sebelum diganti) → dipakai untuk mengganti nama channel yang sudah ada
LEGACY = {"raka｜manajer": "perintah", "dimas｜riset-konten": "dimas-riset", "sekar｜penulis-naskah": "sekar-naskah",
          "bayu｜pengisi-suara": "bayu-suara", "nadia｜editor-video": "nadia-editor", "laras｜quality-control": "laras-qa",
          "yoga｜publisher": "yoga-publisher", "tari｜analis-data": "tari-analis"}
STATE_FILE = TOKEN_FILE.parent / "channels.json"
BY_NAME = {s.name.lower(): s for s in STAFF}
BY_ID = {s.id: s for s in STAFF}
BY_CHANNEL = {s.channel: s for s in STAFF}
RAKA = BY_NAME["raka"]
ADDRESS_RE = re.compile(r"^\s*@?(" + "|".join(BY_NAME) + r")\b[\s,:;.!?-]*", re.IGNORECASE)
QUIET_RE = re.compile(r"^(Membalas chat|Gagal membalas chat)", re.IGNORECASE)

TOPICS = {
    CH_ACTIVITY: "Percakapan kerja tim: serah terima, revisi, dan laporan produksi.",
    CH_ERROR: "Peringatan error dari sistem Kantor AI.",
}


def addressee(text: str) -> tuple[Staff, str]:
    m = ADDRESS_RE.match(text)
    if not m:
        return RAKA, text
    return BY_NAME[m.group(1).lower()], (text[m.end():].strip() or text)


def jurnal(nama: str, teks: str) -> None:
    """Catat ke memori kerja bersama (jurnal tim + pribadi) — sama dengan pipeline & chat."""
    try:
        import sys
        sys.path.insert(0, str(Path.home() / "kantor-chat"))
        import kantor_chat
        kantor_chat.jurnal(nama, teks)
    except Exception:
        log.exception("gagal menulis jurnal")


def pipeline_running() -> bool:
    try:
        return _sistem.hidup(int(PIPE_LOCK.read_text().split()[0]))  # bukan os.kill: di Windows itu MEMATIKAN proses
    except (FileNotFoundError, ValueError, IndexError):
        return False


def record_decision(slug: str, ok: bool, reason: str) -> None:
    """Catat keputusan Bos: di folder produksi (dibaca pipeline) dan di catatan Yoga (syarat publikasi)."""
    when = time.strftime("%Y-%m-%d %H:%M")
    out = OUTPUT_DIR / slug
    if out.is_dir():
        (out / "keputusan.json").write_text(json.dumps(
            {"keputusan": "setuju" if ok else "tolak", "alasan": reason, "waktu": when}, ensure_ascii=False, indent=1))
    if not APPROVAL_LOG.exists():
        APPROVAL_LOG.write_text("# Persetujuan Bos\n\nDicatat otomatis dari tombol ✅/❌ di Discord.\n\n"
                                "| Waktu | Produksi | Keputusan | Alasan |\n|---|---|---|---|\n", encoding="utf-8")
    with APPROVAL_LOG.open("a", encoding="utf-8") as f:
        f.write(f"| {when} | {slug} | {'✅ setuju' if ok else '❌ tolak'} | {reason.replace('|', '/').replace(chr(10), ' ') or '-'} |\n")


class RejectModal(discord.ui.Modal, title="Tolak video — apa yang perlu diperbaiki?"):
    reason = discord.ui.TextInput(
        label="Alasan / masukan untuk tim", style=discord.TextStyle.paragraph, max_length=800,
        placeholder="mis. hook kurang nendang, judul terlalu panjang, suaranya terlalu cepat")

    def __init__(self, bot: "KantorBot", slug: str) -> None:
        super().__init__()
        self.bot, self.slug = bot, slug

    async def on_submit(self, interaction: discord.Interaction) -> None:
        await interaction.response.defer(ephemeral=True, thinking=False)
        await self.bot.decide(interaction, self.slug, False, str(self.reason.value).strip())


def staff_embed(s: Staff, text: str) -> discord.Embed:
    e = discord.Embed(description=text[:4000], color=s.color)
    e.set_author(name=f"{s.name} · {s.jabatan}", icon_url=f"{AVATAR_BASE}/{s.avatar}.png")
    return e


class KantorBot(discord.Client):
    def __init__(self) -> None:
        intents = discord.Intents.default()
        intents.message_content = True
        super().__init__(intents=intents)
        self.channels_by_name: dict[str, discord.TextChannel] = {}
        self.staff_by_channel_id: dict[int, Staff | None] = {}
        self.pending_origin: dict[str, deque[int]] = defaultdict(deque)  # nama karyawan -> channel asal pertanyaan
        self.forwarded: deque[str] = deque(maxlen=50)                     # teks yang kita kirim ke chat kantor
        self.last_status: dict[str, str] = {}
        self.http_session: aiohttp.ClientSession | None = None
        self.started = False

    # ---------------------------------------------------------------- setup
    async def on_ready(self) -> None:
        log.info("login sebagai %s (%s guild)", self.user, len(self.guilds))
        if self.started:
            return
        self.started = True
        if not self.guilds:
            log.error("bot belum diundang ke server mana pun")
            return
        self.http_session = aiohttp.ClientSession()
        perms = discord.Permissions(manage_channels=True, view_channel=True, send_messages=True, embed_links=True,
                                    attach_files=True, read_message_history=True, add_reactions=True)
        invite = discord.utils.oauth_url(self.user.id, permissions=perms, scopes=("bot", "applications.commands"))
        while True:
            try:
                await self.ensure_channels(self.guilds[0])
                break
            except discord.Forbidden:
                log.error("izin kurang (Manage Channels). Undang ulang bot lewat link ini lalu tunggu 1 menit: %s", invite)
                await asyncio.sleep(60)
        self.loop.create_task(self.chat_mirror_loop())
        self.loop.create_task(self.activity_loop())
        await self.send(CH_ACTIVITY, embed=discord.Embed(
            description=f"🟢 Bot Kantor AI online. Kantor visual: {SITE_URL}", color=0x22C55E))

    async def ensure_channels(self, guild: discord.Guild) -> None:
        async def category(name: str) -> discord.CategoryChannel:
            return discord.utils.get(guild.categories, name=name) or await guild.create_category(name)

        try:
            saved = json.loads(STATE_FILE.read_text())
        except Exception:
            saved = {}
        main, team = await category(CATEGORY_MAIN), await category(CATEGORY_TEAM)
        wanted = [(main, CH_ACTIVITY, TOPICS[CH_ACTIVITY]), (main, CH_ERROR, TOPICS[CH_ERROR])]
        wanted += [(team, s.channel, f"Chat langsung dengan {s.name} ({s.jabatan})."
                    + (" Awali dengan @Nama untuk bertanya ke karyawan lain." if s is RAKA else "")
                    + " Sinkron dengan chat di {{URL_PANEL}}.") for s in STAFF]
        for pos, (cat, name, topic) in enumerate(wanted):
            ch = guild.get_channel(saved.get(name, 0))
            ch = ch or discord.utils.get(guild.text_channels, name=name)
            legacy = discord.utils.get(guild.text_channels, name=LEGACY.get(name, "")) if ch is None else None
            if ch is None and legacy is not None:
                await legacy.edit(name=name, category=cat, topic=topic)
                ch = legacy
                log.info("channel diganti nama: #%s → #%s", LEGACY[name], name)
            elif ch is None:
                ch = await guild.create_text_channel(name, category=cat, topic=topic)
                log.info("channel dibuat: #%s", name)
            elif ch.category != cat or ch.topic != topic:
                await ch.edit(category=cat, topic=topic)
            self.channels_by_name[name] = ch
            self.staff_by_channel_id[ch.id] = BY_CHANNEL.get(name)
            saved[name] = ch.id
        STATE_FILE.write_text(json.dumps(saved, ensure_ascii=False, indent=1))

    async def send(self, channel_name: str, content: str | None = None, embed: discord.Embed | None = None) -> None:
        ch = self.channels_by_name.get(channel_name)
        if ch is None:
            return
        try:
            await ch.send(content=content, embed=embed)
        except discord.HTTPException:
            log.exception("gagal kirim ke #%s", channel_name)

    # ---------------------------------------------------------------- persetujuan video (✅/❌)
    async def on_interaction(self, interaction: discord.Interaction) -> None:
        if interaction.type != discord.InteractionType.component:
            return
        cid = str((interaction.data or {}).get("custom_id", ""))
        parts = cid.split(":", 2)
        if len(parts) != 3 or parts[0] != "kantor" or parts[1] not in ("ok", "no") or not SLUG_RE.match(parts[2]):
            return
        action, slug = parts[1], parts[2]
        if interaction.user.id != OWNER_ID:
            await interaction.response.send_message("Hanya {{SAPAAN}} yang bisa menyetujui video 🙏", ephemeral=True)
            return
        if (OUTPUT_DIR / slug / "keputusan.json").is_file():  # mis. sudah diputuskan lewat panel web
            await interaction.response.send_message("Video ini sudah diputuskan sebelumnya (mungkin lewat panel web) 👍", ephemeral=True)
            return
        if pipeline_running():
            await interaction.response.send_message(
                "Tim masih mengerjakan produksi lain. Tunggu sampai selesai, lalu tekan tombolnya lagi ya, Bos.", ephemeral=True)
            return
        if action == "ok":
            await interaction.response.defer(ephemeral=True, thinking=False)
            await self.decide(interaction, slug, True, "")
        else:
            await interaction.response.send_modal(RejectModal(self, slug))

    async def publish(self, slug: str) -> None:
        """Unggah video yang disetujui lewat publish.py (venv pipeline), lalu laporkan hasilnya sebagai Yoga."""
        yoga = BY_NAME["yoga"]
        try:
            proc = await asyncio.create_subprocess_exec(
                str(PIPE_PYTHON), str(PIPE_SCRIPT.parent / "publish.py"), slug, cwd=str(PIPE_SCRIPT.parent),
                stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE)
            out, err = await asyncio.wait_for(proc.communicate(), timeout=1800)
            if proc.returncode != 0:
                raise RuntimeError((err or out).decode(errors="replace").strip().splitlines()[-1][:300])
            res = json.loads(out.decode()[out.decode().index("{"):])
        except Exception as e:
            log.exception("unggah YouTube gagal")
            await self.send(CH_ERROR, embed=staff_embed(yoga, f"⚠️ Unggah YouTube **{slug}** gagal: {e}"))
            jurnal("Yoga", f"GAGAL mengunggah {slug} ke YouTube: {str(e)[:200]}")
            await self.send(CH_ACTIVITY, embed=staff_embed(yoga, (
                f"Bos, unggahan **{slug}** gagal ({str(e)[:150]}). Videonya aman di VPS; detail di #{CH_ERROR}.")))
            return
        if res.get("publish_at"):
            try:
                import datetime as _dt
                wib = _dt.datetime.fromisoformat(res["publish_at"].replace("Z", "+00:00")).astimezone(_dt.timezone(_dt.timedelta(hours=7)))
                when = wib.strftime("%d %b %H.%M WIB")
            except Exception:
                when = res["publish_at"]
            note = f"terjadwal **tayang otomatis {when}** ✅"
        elif res.get("status") == "public":
            note = "**sudah tayang publik** sekarang (jam tayang 17.00 sudah lewat saat disetujui) ✅"
        elif res.get("terkunci"):
            note = ("⚠️ YouTube **mengunci** video ini sebagai private (jadwal ditolak) — proyek API perlu audit. "
                    "Untuk sementara ubah ke Publik manual di YouTube Studio bila bisa.")
        else:
            note = ("masih **private** karena proyek API belum lolos audit YouTube — silakan cek di YouTube Studio; "
                    "setelah audit lolos, video berikutnya bisa langsung dijadwalkan tayang.")
        await self.send(CH_ACTIVITY, embed=staff_embed(yoga, f"✅ Terunggah ke YouTube: {res['url']}\nStatus: {note}"))
        jurnal("Yoga", f"Mengunggah {slug} ke YouTube: {res['url']} ({res.get('status')}; jadwal {res.get('publish_at') or '-'})")
        tari = BY_NAME.get("tari")
        if tari and res.get("publish_at"):
            await self.send(CH_ACTIVITY, embed=staff_embed(yoga, "Tari, analisisnya mulai 48 jam setelah tayang ya 📊"))

    async def decide(self, interaction: discord.Interaction, slug: str, ok: bool, reason: str) -> None:
        when = time.strftime("%d %b %Y %H:%M")
        msg = interaction.message
        if msg is not None and msg.embeds:  # ubah status kartu & hapus tombol agar tidak diklik dua kali
            e = msg.embeds[0].copy()
            status = f"✅ Disetujui Bos — {when}" if ok else f"❌ Ditolak Bos — {when}\n> {reason[:900]}"
            for i, f in enumerate(e.fields):
                if f.name == "Status":
                    e.set_field_at(i, name="Status", value=status, inline=False)
            e.color = 0x22C55E if ok else 0xEF4444
            try:
                await msg.edit(embeds=[e], view=None)
            except discord.HTTPException:
                log.exception("gagal mengubah kartu persetujuan")
        record_decision(slug, ok, reason)
        jurnal("Raka", f"Bos {'MENYETUJUI ✅' if ok else 'MENOLAK ❌'} video {slug}" + (f" — alasan: {reason}" if reason else ""))
        yoga = BY_NAME["yoga"]
        if ok:
            await interaction.followup.send("Tercatat ✅ — Yoga mulai mengunggah ke YouTube.", ephemeral=True)
            await self.send(CH_ACTIVITY, embed=staff_embed(yoga, f"Siap, Bos! **{slug}** disetujui ✅ — aku unggah ke YouTube sekarang ⏳"))
            self.loop.create_task(self.publish(slug))
            return
        await self.send(CH_ACTIVITY, embed=staff_embed(RAKA, (
            f"Siap, Bos. Masukannya kucatat: _{reason[:500]}_\nAku teruskan ke tim untuk revisi dulu ya — "
            f"nanti paket barunya muncul lagi di {self.channels_by_name[yoga.channel].mention} dengan tombol baru 🙏")))
        log_file = OUTPUT_DIR / slug / f"revisi-{time.strftime('%Y%m%d-%H%M%S')}.log"
        try:
            with open(log_file, "w") as lf:
                subprocess.Popen([str(PIPE_PYTHON), "-u", str(PIPE_SCRIPT), "--revisi", slug, reason or "(tanpa alasan)"],
                                 cwd=PIPE_SCRIPT.parent, stdout=lf, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                                 start_new_session=True)
            await interaction.followup.send("Tercatat ❌ — tim mulai revisi.", ephemeral=True)
        except Exception:
            log.exception("gagal menjalankan revisi")
            await self.send(CH_ERROR, embed=staff_embed(RAKA, f"⚠️ Gagal menjalankan revisi otomatis untuk {slug}."))

    # ---------------------------------------------------------------- Bos → kantor
    async def on_message(self, message: discord.Message) -> None:
        if message.author.bot or not isinstance(message.channel, discord.TextChannel):
            return
        channel_staff = self.staff_by_channel_id.get(message.channel.id)
        if channel_staff is None:
            return
        if message.author.id != OWNER_ID:
            return  # hanya pemilik yang bisa memerintah
        text = message.content.strip()
        if not text:
            return
        if channel_staff is RAKA:
            staff, body = addressee(text)  # di channel Raka boleh menyapa karyawan lain dengan @Nama
        else:
            staff, body = channel_staff, text
        office_text = body if staff is RAKA and not ADDRESS_RE.match(text) else f"@{staff.name} {body}"
        try:
            async with self.http_session.post(f"{SERVER}/chat", json={"sender": BOSS_NAME, "text": office_text}, timeout=5) as r:
                r.raise_for_status()
            self.forwarded.append(office_text)
            self.pending_origin[staff.name].append(message.channel.id)
            await message.add_reaction("👀")
        except Exception:
            log.exception("gagal meneruskan pesan ke kantor")
            await message.reply("⚠️ Kantor sedang tidak bisa dihubungi. Coba lagi sebentar lagi.")
            await self.send(CH_ERROR, f"⚠️ Gagal meneruskan pesan Discord ke chat kantor ({SERVER}).")

    # ---------------------------------------------------------------- kantor → Discord (chat)
    async def chat_mirror_loop(self) -> None:
        last_ts = int(time.time() * 1000)
        while not self.is_closed():
            await asyncio.sleep(POLL_SECONDS)
            try:
                async with self.http_session.get(f"{SERVER}/chat?since=0", timeout=5) as r:
                    data = await r.json()
            except Exception:
                continue
            for m in data.get("messages", []):
                ts = m.get("timestamp", 0)
                if ts <= last_ts or m.get("isSystem"):
                    continue
                last_ts = max(last_ts, ts)
                sender, text = m.get("sender", ""), m.get("text", "")
                if sender == BOSS_NAME:
                    if text in self.forwarded:
                        self.forwarded.remove(text)  # pesan dari Discord sendiri
                        continue
                    staff, body = addressee(text)  # pesan dari website → cerminkan
                    e = discord.Embed(description=body[:4000], color=0xFF4444)
                    e.set_author(name=f"{BOSS_NAME} · via website", icon_url=f"{AVATAR_BASE}/bos.png")
                    await self.send(staff.channel, embed=e)
                    continue
                staff = BY_NAME.get(sender.lower())
                if staff is None:
                    continue
                origin = self.pending_origin[staff.name].popleft() if self.pending_origin[staff.name] else None
                ch = self.get_channel(origin) if origin else self.channels_by_name.get(staff.channel)
                if ch is not None:
                    try:
                        await ch.send(embed=staff_embed(staff, text))
                    except discord.HTTPException:
                        log.exception("gagal kirim balasan %s", staff.name)

    # ---------------------------------------------------------------- kantor → Discord (aktivitas)
    async def activity_loop(self) -> None:
        backoff = 2
        while not self.is_closed():
            try:
                async with self.http_session.ws_connect(WS_URL, headers={"Origin": "http://localhost:3333"}, heartbeat=30) as ws:
                    backoff = 2
                    async for msg in ws:
                        if msg.type != aiohttp.WSMsgType.TEXT:
                            continue
                        await self.handle_office_event(json.loads(msg.data))
            except Exception:
                log.warning("websocket kantor terputus, sambung ulang dalam %ss", backoff)
            await asyncio.sleep(backoff)
            backoff = min(backoff * 2, 60)

    async def handle_office_event(self, ev: dict) -> None:
        staff = BY_ID.get(ev.get("agentId") or "")
        if staff is None or ev.get("silent"):  # silent: pipeline produksi mengirim percakapannya sendiri
            return
        if ev.get("type") == "agent_working":
            status = (ev.get("status") or "").strip()
            if not status or QUIET_RE.match(status) or self.last_status.get(staff.id) == status:
                return
            self.last_status[staff.id] = status
            await self.send(CH_ACTIVITY, embed=staff_embed(staff, f"⚡ mulai: **{status}**"))
        elif ev.get("type") == "agent_completed":
            result = (ev.get("result") or "selesai").strip()
            self.last_status.pop(staff.id, None)
            if QUIET_RE.match(result):
                return
            await self.send(CH_ACTIVITY, embed=staff_embed(staff, f"✅ selesai: **{result}**"))
            if re.search(r"error|gagal|fail", result, re.IGNORECASE):
                await self.send(CH_ERROR, embed=staff_embed(staff, f"⚠️ {result}"))


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    token = TOKEN_FILE.read_text().strip() if TOKEN_FILE.exists() else ""
    if not token:
        raise SystemExit(f"Token bot belum diisi: jalankan set-token.sh (file {TOKEN_FILE})")
    KantorBot().run(token, log_handler=None)


if __name__ == "__main__":
    main()
