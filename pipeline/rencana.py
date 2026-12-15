"""rencana.py — Raka mengoordinasi tim menyusun jadwal konten 7 hari, lalu mengirimnya ke Bos di Discord.

Dimas (7 topik + 2 cadangan) → Sekar (judul kerja + hook) → Yoga (jadwal tayang 17.00 WIB) → Raka (rangkuman ke Bos).
Jalankan: ~/kantor-tools/.venv/bin/python ~/kantor-pipeline/rencana.py [tanggal-mulai YYYY-MM-DD]
"""
from __future__ import annotations

import datetime as dt
import re
import sys
import time
from pathlib import Path

import konfigurasi as konf
import produksi as p
from produksi import TEAM, ask, dc, done, field, log, pesan, say, working

HARI = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]


def _analisis_terbaru() -> str:
    """Laporan analisis upgrade Tari terbaru (Kamis 19.00) — bahan rencana minggu depan."""
    f = sorted((TEAM / "tari/catatan/analisis").glob("upgrade-*.md"))
    return f"`../tari/catatan/analisis/{f[-1].name}`" if f else "(belum ada)"


SKILL_YT = {  # skill YouTube (Fase 2) yang wajib dipakai saat menyusun rencana mingguan
    "dimas": "Pakai skill `yt-viral`: pilih topik dari pola cerita yang terbukti mengalahkan rata-rata channelnya sendiri di niche ini "
             "(ID & EN), bukan sekadar menarik menurutmu. Baca juga analisis Tari terbaru: " + _analisis_terbaru() + ".",
    "sekar": "Pakai skill `yt-script` & `yt-shorts`: format TEATER (narator + dialog) — judul kerja & hook ditulis untuk babak 1 yang "
             "berdiri sendiri; kalimat pertama = kejadian aneh yang langsung terbayang, kata sehari-hari.",
    "raka": "Pakai skill `yt-plan`: jadwal sesuai kapasitas & batas ± 6 unggahan/hari semua channel (channel induk: video panjang "
            "+ 1 Short per hari; turunan bahasa lain bergiliran panjang/Short). Masukkan usulan Tari yang disetujui Bos: " + _analisis_terbaru() + ".",
}


def main(start: dt.date) -> int:
    end = start + dt.timedelta(days=6)
    rentang = f"{start.isoformat()} s.d. {end.isoformat()}"
    days = "\n".join(f"- Hari {i + 1}: {HARI[(start + dt.timedelta(days=i)).weekday()]}, {(start + dt.timedelta(days=i)).isoformat()}"
                     for i in range(7))
    tag = start.isoformat()
    prof = p.profil_utama() or {"nama": "channel utama", "konten": {"niche": "", "format": "video pendek", "durasi": ""},
                                "target": {"penonton": "umum"}, "jadwal": {}}
    k = prof["konten"]
    nama = prof.get("nama") or "channel utama"
    channel = f"{nama} (niche {k['niche'] or 'belum diisi'}; {k['format']} {k['durasi']}; penonton {prof['target']['penonton']})"
    JAM_TAYANG = p.jam_tayang_utama()
    jam_produksi = f"{(prof.get('jadwal') or {}).get('jam_produksi', '05:00').replace(':', '.')} {konf.ZONA_LABEL}"

    working("raka", "Membuka penyusunan jadwal konten 7 hari")
    say("raka", f"Tim, Bos minta **jadwal konten 7 hari** ({rentang}) untuk channel {nama}, tayang tiap hari "
                f"jam {JAM_TAYANG}. Dimas pilih topiknya dulu ya, lalu Sekar judul & hook, Yoga atur jadwalnya. Nanti aku "
                f"rangkum ke Bos 🙏")
    done("raka", "Tugas jadwal dibagi: Dimas → Sekar → Yoga")
    stage = "dimas"
    try:
        # 1) Dimas — topik
        working("dimas", "Memilih 7 topik untuk minggu depan")
        r = ask("dimas", f"""{SKILL_YT["dimas"]}
RENCANA KONTEN 7 HARI ({rentang}) — channel {channel}.
Pilih **7 topik + 2 cadangan**: utamakan ide berstatus `baru` di `catatan/bank-ide.md` yang sesuai niche channel, boleh ide baru sejenis.
Ini PERENCANAAN, bukan riset penuh (riset lengkap dilakukan di hari produksi): cek cepat kelayakan tiap topik
(maks 1 pencarian per topik bila ragu) — apakah kisahnya nyata atau kemungkinan legenda, ada momen dramatis, bisa digambar
sebagai kartun (1 tokoh, 1–3 latar). Variasikan latar & suasana (jangan dua hari berturut-turut di lab yang sama).
Urutkan: topik paling kuat di hari 1, topik yang butuh riset lebih berat di tengah minggu.
{p.brief_utama()}
Tulis tabel ke `catatan/rencana-{tag}.md`: | Hari | Topik | Penemu/tokoh | Latar | Kenapa menarik | Risiko (legenda/sumber) |
lalu bagian "Cadangan". Ubah status ide terpilih di bank-ide menjadi `dijadwalkan {tag}`.
{p.PESAN_RULE} Pesan untuk Sekar & Raka (sebut topik terkuat dan yang paling berisiko).
Baris terakhir persis:
FILE: catatan/rencana-{tag}.md | TOPIK: <7 topik dipisah titik koma>""")
        dimas_file = p.resolve("dimas", field(r, "FILE"), f"catatan/rencana-{tag}*.md")
        dc.result("dimas", f"🗓️ Usulan topik 7 hari ({rentang})", "ok", (field(r, "TOPIK") or "-").replace(";", "\n•"), files=[dimas_file])
        say("dimas", pesan(r, "Sekar, 7 topik minggu depan sudah kupilih ya.") + f"\n📎 {dc.mention('dimas')}")
        done("dimas", "7 topik + 2 cadangan siap")

        # 2) Sekar — judul kerja & hook
        stage = "sekar"
        working("sekar", "Menulis judul kerja & hook 7 hari")
        r = ask("sekar", f"""{SKILL_YT["sekar"]}
RENCANA KONTEN 7 HARI ({rentang}) — channel {channel}.
Daftar topik dari Dimas: `../dimas/catatan/{dimas_file.name}`.
Untuk SETIAP topik (urutan hari tetap), tulis: **judul kerja** (≤ 60 karakter, jujur, bikin penasaran), **hook** kalimat
pertama naskah (skill `teknik-cerita`: langsung di dalam cerita, bukan teka-teki), dan **suasana musik** (tegang/sedih/ceria/
misterius/heroik/tenang). Belum perlu naskah lengkap.
Tulis ke `catatan/rencana-{tag}.md`: | Hari | Topik | Judul kerja | Hook | Musik |
{p.PESAN_RULE} Pesan untuk Yoga.
Baris terakhir persis:
FILE: catatan/rencana-{tag}.md""")
        sekar_file = p.resolve("sekar", field(r, "FILE"), f"catatan/rencana-{tag}*.md")
        dc.result("sekar", f"✍️ Judul & hook 7 hari ({rentang})", "ok", "Judul kerja, hook, dan suasana musik tiap hari.", files=[sekar_file])
        say("sekar", pesan(r, "Yoga, judul & hook 7 hari sudah siap.") + f"\n📎 {dc.mention('sekar')}")
        done("sekar", "Judul & hook 7 hari siap")

        # 3) Yoga — jadwal tayang
        stage = "yoga"
        working("yoga", f"Menyusun jadwal tayang {JAM_TAYANG}")
        r = ask("yoga", f"""RENCANA KONTEN 7 HARI ({rentang}) — channel {channel}.
Bahan: `../sekar/catatan/{sekar_file.name}` (topik, judul kerja, hook).
Keputusan Bos: video tayang **setiap hari pukul {JAM_TAYANG}**. Hari-harinya:
{days}
Susun jadwal (skill `jadwal-tayang`): untuk tiap hari tulis tanggal, jam tayang {JAM_TAYANG}, judul kerja, dan **tenggat**:
produksi dimulai hari yang sama (± {jam_produksi}), paket siap direview Bos paling lambat 14.00, persetujuan ✅ Bos paling
lambat 16.00. Catat juga: selama proyek API YouTube belum lolos audit, unggahan terkunci private — video yang disetujui
tetap diunggah, lalu dipublikasikan setelah audit lolos (atau manual oleh Bos).
Perbarui bagian "Jadwal minggu {tag}" di `catatan/jadwal-tayang.md`.
{p.PESAN_RULE} Pesan untuk Raka.
Baris terakhir persis:
FILE: catatan/jadwal-tayang.md""")
        yoga_file = p.resolve("yoga", field(r, "FILE"), "catatan/jadwal-tayang.md")
        dc.result("yoga", f"📅 Jadwal tayang 7 hari ({rentang})", "ok", f"Tayang setiap hari {JAM_TAYANG}.", files=[yoga_file])
        say("yoga", pesan(r, "Raka, jadwal tayangnya sudah kususun.") + f"\n📎 {dc.mention('yoga')}")
        done("yoga", f"Jadwal tayang {JAM_TAYANG} siap")

        # 4) Raka — rangkuman untuk Bos
        stage = "raka"
        working("raka", "Merangkum jadwal untuk Bos")
        r = ask("raka", f"""{SKILL_YT["raka"]}
JADWAL KONTEN 7 HARI ({rentang}) — rangkum untuk {konf.SAPAAN}.
Bahan: `../dimas/catatan/{dimas_file.name}`, `../sekar/catatan/{sekar_file.name}`, `../yoga/catatan/jadwal-tayang.md`.
Simpan rangkuman lengkap ke `catatan/rencana/jadwal-{tag}.md`.
Lalu tulis PESAN DISCORD untuk Bos (bahasa santai & sopan, ≤ 1.800 karakter) di antara dua baris penanda persis:
===PESAN BOS===
...isi: salam singkat; daftar 7 hari (format per baris: "**Kam 16/10** · {JAM_TAYANG.split()[0]} — <judul kerja>"); topik cadangan;
catatan penting (topik berisiko legenda, status audit YouTube: video masih private sampai audit lolos); minta Bos
membalas di channel ini kalau ada topik yang mau diganti...
===SELESAI===
Jangan menulis path file di pesan.""")
        m = re.search(r"===PESAN BOS===\s*(.+?)\s*===SELESAI===", r, re.S)
        msg = m.group(1).strip() if m else r.strip()[-1800:]
        rangkuman = TEAM / "raka/catatan/rencana" / f"jadwal-{tag}.md"
        try:
            dc._post(dc.TEAM["raka"][1], {"content": "<@{}>".format(owner_id()),
                                           "embeds": [{"author": dc._author("raka"), "title": f"🗓️ Jadwal konten 7 hari · {rentang}",
                                                       "description": msg[:4000], "color": dc.TEAM["raka"][2]}]},
                     [rangkuman] if rangkuman.is_file() else None)
        except Exception as e:
            log(f"   [discord] gagal kirim jadwal ke Bos: {e}")
        say("raka", f"{konf.SAPAAN}, jadwal konten 7 hari ({rentang}) sudah kukirim di {dc.mention('raka')} 🙏 "
                    f"Tayang setiap hari jam {JAM_TAYANG}.")
        done("raka", "Jadwal 7 hari dikirim ke Bos")
        log("SELESAI — jadwal 7 hari terkirim")
        return 0
    except Exception as e:
        return p.fail(p.Run(f"Jadwal 7 hari ({rentang})"), stage, e)


def file_rencana(kid: str) -> Path:
    """Folder rangkuman jadwal channel selain channel utama (dibaca kalender & slot produksi)."""
    return TEAM / "raka/catatan/rencana" / kid


def rencana_kanal(prof: dict, start: dt.date, n: int = 7) -> int:
    """Jadwal n hari untuk channel konten-baru selain channel utama (mis. channel kedua): Dimas topik → Sekar judul & hook
    → Raka rangkuman (tabel yang dibaca slot produksi) → pesan ke Bos."""
    import kanal
    end = start + dt.timedelta(days=n - 1)
    rentang, tag, kd = f"{start.isoformat()} s.d. {end.isoformat()}", start.isoformat(), kanal.kode(prof)
    days = "\n".join(f"- Hari {i + 1}: {HARI[(start + dt.timedelta(days=i)).weekday()]}, {(start + dt.timedelta(days=i)).strftime('%d/%m')}"
                     for i in range(n))
    k, j = prof["konten"], prof["jadwal"]
    channel = f"{prof['nama']} ({k['niche']}; {k['format']}, {k['durasi']}; penonton {prof['target']['penonton']})"
    riwayat = sorted((TEAM / "raka/catatan/rencana" / prof["id"]).glob("jadwal-*.md"))
    sudah = "\n".join(r.read_text(encoding="utf-8")[:3000] for r in riwayat[-3:]) or "(belum ada)"
    say("raka", f"Tim, kita susun **jadwal {n} hari** ({rentang}) untuk channel **{prof['nama']}**, produksi jam "
                f"{j['jam_produksi']} & tayang {j['jam_tayang']} {konf.ZONA_LABEL}. Dimas topiknya, Sekar judul & hook, nanti aku rangkum ke Bos 🙏")
    stage = "dimas"
    try:
        working("dimas", f"Memilih {n} topik {prof['nama']}")
        r = ask("dimas", f"""{SKILL_YT["dimas"]}
RENCANA KONTEN {n} HARI ({rentang}) — channel {channel}.
Pilih **{n} topik + 2 cadangan** sesuai niche channel. {('Brief: ' + k['brief']) if k['brief'] else ''}
Hindari: {k['hindari'] or '-'}. JANGAN mengulang topik yang sudah pernah dijadwalkan:
{sudah}
{__import__('riwayat_topik').ATURAN}
{__import__('riwayat_topik').ringkas()}
Variasikan asal daerah/negara, suasana, dan latar dari hari ke hari. Cek cepat kelayakan (maks 1 pencarian per topik bila ragu):
asal cerita, versi-versi yang beredar, bagian yang sensitif secara budaya/agama, dan apakah bisa digambar (1–2 tokoh, 1–3 latar).
Tulis tabel ke `catatan/rencana-{tag}-{kd}.md`: | Hari | Topik | Asal (daerah/negara) | Latar | Kenapa menarik | Risiko |
lalu bagian "Cadangan".
{p.PESAN_RULE} Pesan untuk Sekar & Raka.
Baris terakhir persis:
FILE: catatan/rencana-{tag}-{kd}.md | TOPIK: <topik dipisah titik koma>""")
        dimas_file = p.resolve("dimas", field(r, "FILE"), f"catatan/rencana-{tag}-{kd}*.md")
        dc.result("dimas", f"🗓️ Topik {prof['nama']} ({rentang})", "ok", (field(r, "TOPIK") or "-").replace(";", "\n•"), files=[dimas_file])
        say("dimas", pesan(r, f"Sekar, {n} topik {prof['nama']} sudah kupilih ya.") + f"\n📎 {dc.mention('dimas')}")
        done("dimas", f"{n} topik {prof['nama']} siap")

        stage = "sekar"
        working("sekar", f"Judul kerja & hook {prof['nama']}")
        r = ask("sekar", f"""{SKILL_YT["sekar"]}
RENCANA KONTEN {n} HARI ({rentang}) — channel {channel}.
Topik dari Dimas: `../dimas/catatan/{dimas_file.name}`. Gaya cerita channel: {k['gaya_cerita'] or '-'}.
Untuk SETIAP topik (urutan hari tetap) tulis: **judul kerja** (≤ 60 karakter, bikin penasaran), **hook** kalimat pertama naskah,
dan **suasana musik** (tegang/sedih/ceria/misterius/heroik/tenang). Belum perlu naskah lengkap.
Tulis ke `catatan/rencana-{tag}-{kd}.md`: | Hari | Topik | Judul kerja | Hook | Musik |
{p.PESAN_RULE} Pesan untuk Raka.
Baris terakhir persis:
FILE: catatan/rencana-{tag}-{kd}.md""")
        sekar_file = p.resolve("sekar", field(r, "FILE"), f"catatan/rencana-{tag}-{kd}*.md")
        say("sekar", pesan(r, "Raka, judul & hook sudah siap.") + f"\n📎 {dc.mention('sekar')}")
        done("sekar", f"Judul & hook {prof['nama']} siap")

        stage = "raka"
        working("raka", f"Merangkum jadwal {prof['nama']} untuk Bos")
        folder = file_rencana(prof["id"])
        folder.mkdir(parents=True, exist_ok=True)
        rel = f"catatan/rencana/{prof['id']}/jadwal-{tag}.md"
        r = ask("raka", f"""{SKILL_YT["raka"]}
JADWAL KONTEN {n} HARI ({rentang}) — channel {prof['nama']}. Rangkum untuk {konf.SAPAAN}.
Bahan: `../dimas/catatan/{dimas_file.name}`, `../sekar/catatan/{sekar_file.name}`.
Simpan ke `{rel}` dengan judul "# Jadwal {prof['nama']} — {rentang}" lalu SATU tabel persis berkolom:
| Hari | Tanggal | Tayang | Judul kerja | Topik | Asal | Hook | Musik | Risiko |
Tanggal format DD/MM sesuai hari berikut, Tayang = {j['jam_tayang'].replace(':', '.')}:
{days}
Setelah tabel: bagian "## Topik cadangan".
Lalu tulis PESAN DISCORD untuk Bos (santai & sopan, ≤ 1.500 karakter) di antara penanda persis:
===PESAN BOS===
...daftar hari (format "**Rab 21/10** · {j['jam_tayang'].replace(':', '.')} — <judul kerja>"), cadangan, topik yang perlu kehati-hatian budaya,
minta Bos membalas bila ada yang mau diganti...
===SELESAI===
Jangan menulis path file di pesan.""")
        m = re.search(r"===PESAN BOS===\s*(.+?)\s*===SELESAI===", r, re.S)
        msg = m.group(1).strip() if m else r.strip()[-1500:]
        rangkuman = folder / f"jadwal-{tag}.md"
        try:
            dc._post(dc.TEAM["raka"][1], {"content": "<@{}>".format(owner_id()),
                                           "embeds": [{"author": dc._author("raka"), "title": f"🗓️ Jadwal {prof['nama']} · {rentang}",
                                                       "description": msg[:4000], "color": dc.TEAM["raka"][2]}]},
                     [rangkuman] if rangkuman.is_file() else None)
        except Exception as e:
            log(f"   [discord] gagal kirim jadwal ke Bos: {e}")
        done("raka", f"Jadwal {prof['nama']} dikirim ke Bos")
        log(f"SELESAI — jadwal {prof['nama']} {rentang}")
        return 0
    except Exception as e:
        return p.fail(p.Run(f"Jadwal {prof['nama']} ({rentang})"), stage, e)


def mulai_berikut(kid: str | None) -> dt.date:
    """Tanggal mulai rencana berikutnya: setelah jadwal terakhir channel itu (jangan menimpa yang sudah direncanakan)."""
    start = dt.date.today() + dt.timedelta(days=1)
    if kid is None:  # channel utama — file lama di root rencana/
        names = " ".join(f.name for f in (TEAM / "dimas/catatan").glob("rencana-*.md") if re.fullmatch(r"rencana-\d{4}-\d{2}-\d{2}\.md", f.name))
        ada = sorted(re.findall(r"rencana-(\d{4}-\d{2}-\d{2})", names))
        return max(start, dt.date.fromisoformat(ada[-1]) + dt.timedelta(days=7)) if ada else start
    import jadwal
    semua = [t for f in file_rencana(kid).glob("jadwal-*.md") if (mulai := jadwal.tanggal_berkas(f))
             for t in jadwal.tanggal_di_tabel(f.read_text(encoding="utf-8"), mulai)]
    return max(start, max(semua) + dt.timedelta(days=1)) if semua else start


def owner_id() -> str:
    """ID Discord Bos (sama dengan bot) — untuk mention agar ada notifikasi."""
    import os
    return os.environ.get("DISCORD_OWNER_ID", konf.DISCORD_PEMILIK)


if __name__ == "__main__":
    for _ in range(36):  # produksi/revisi lain masih jalan → tunggu (maks 3 jam), jangan langsung batal
        if p.acquire_lock():
            break
        time.sleep(300)
    else:
        sys.exit(2)
    import argparse
    import kanal
    ap = argparse.ArgumentParser()
    ap.add_argument("mulai", nargs="?")
    ap.add_argument("--kanal")
    ap.add_argument("--sampai")
    x = ap.parse_args()
    if x.kanal:  # satu channel, mis. rencana.py --kanal konon 2026-10-21 --sampai 2026-10-29
        prof = kanal.baca(kanal.cari(x.kanal))
        mulai = dt.date.fromisoformat(x.mulai) if x.mulai else mulai_berikut(prof["id"])
        n = (dt.date.fromisoformat(x.sampai) - mulai).days + 1 if x.sampai else 7
        sys.exit(rencana_kanal(prof, mulai, n))
    # dari timer (Kamis 20.00): channel utama lalu semua channel konten-baru aktif lain, berbarengan
    hasil = main(dt.date.fromisoformat(x.mulai) if x.mulai else mulai_berikut(None))
    utama = kanal._utama()
    for prof in kanal.daftar():
        if prof["id"] != utama and prof["jenis"] == "baru" and prof["status"] == "aktif":
            mulai = mulai_berikut(prof["id"])
            if mulai <= dt.date.today() + dt.timedelta(days=8):  # belum ada rencana untuk minggu depan
                hasil = rencana_kanal(prof, mulai, 7) or hasil
    sys.exit(hasil)
