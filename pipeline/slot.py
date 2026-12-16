"""slot.py — produksi per jam untuk channel selain channel utama (channel utama tetap lewat harian.py jam 05.00).

Timer kantor-slot berjalan tiap 5 menit. Setiap channel konten-baru yang AKTIF, `jadwal.jam_produksi` jatuh di 5 menit ini
(mis. 16:05),
dan hari ini termasuk `jadwal.hari`, diproduksi; lalu versi bahasa lain (channel turunan aktif) menyusul.
Mesin `studio` (Animation Studio): Sekar naskah dari rencana → Bayu narasi → Nadia film → Laras QC → Yoga paket + ✅/❌.
Semua langkah bisa DILANJUTKAN: bila terputus (galat/kuota), jalan ulang memakai hasil yang masih berlaku.

  slot.py                         dari timer (jam sekarang)
  slot.py --kanal konon [--tanggal 2026-10-21]     manual / ulang (dipakai `kantor slot`)
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import subprocess
import sys
import time
from pathlib import Path

import konfigurasi as konf
import produksi as p
import kanal
import kendali
import studio
import turunan as tu
from tts import make_narration

dc, kc, log, say, working, done, ask, field, pesan = p.dc, p.kc, p.log, p.say, p.working, p.done, p.ask, p.field, p.pesan
TEAM, OUT = p.TEAM, p.OUTPUT
WIB = konf.ZONA


def rencana_hari(prof: dict, tgl: dt.date) -> dict:
    """Rencana tanggal itu: perubahan Bos (kalender panel) menang atas rencana tim. {"_lewati": True} bila dilewati."""
    import jadwal
    ubah = jadwal.ambil(prof["id"], tgl)
    if ubah and ubah.get("aksi") == "lewati":
        return {"_lewati": True}
    dasar = _rencana_tim(prof, tgl)
    if dasar.get("Topik") and not (ubah and ubah.get("aksi") == "ganti"):
        import kanal
        import riwayat_topik
        lama = riwayat_topik.cek(dasar["Topik"], kecuali_tanggal=tgl.isoformat(), kecuali_folder=f"{tgl.isoformat()}-{kanal.kode(prof)}")
        if lama:
            try:
                import produksi as p
                p.log(f"   topik rencana '{dasar['Topik']}' SUDAH PERNAH dibuat ({lama['tanggal']}: {lama['topik'][:80]}) — diganti topik baru")
            except Exception:
                pass
            dasar = {k: v for k, v in dasar.items() if k not in ("Topik", "Judul kerja", "Hook", "Asal")}
            dasar["_ganda"] = f"{lama['tanggal']}: {lama['topik'][:120]}"
    if ubah and ubah.get("aksi") == "ganti":
        return dict(dasar, **{"Topik": ubah.get("topik") or ubah.get("judul"), "Judul kerja": ubah.get("judul") or ubah.get("topik"),
                              "Hook": "", "Risiko": "topik ditetapkan Bos" + (f" — {ubah['catatan']}" if ubah.get("catatan") else "")})
    return dasar


def _rencana_tim(prof: dict, tgl: dt.date) -> dict:
    """Baris rencana untuk tanggal itu dari raka/catatan/rencana/<id>/jadwal-*.md (kosong bila belum ada)."""
    import jadwal
    import rencana
    for f in sorted(rencana.file_rencana(prof["id"]).glob("jadwal-*.md"), reverse=True):
        mulai = jadwal.tanggal_berkas(f)
        if not mulai:
            continue
        rows, head = [], None
        for line in f.read_text(encoding="utf-8").splitlines():
            if not line.startswith("|"):
                continue
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if all(set(c) <= set("-: ") for c in cells):
                continue
            if head is None:
                head = cells
                continue
            rows.append(dict(zip(head, cells)))
        for r in rows:
            if jadwal.tanggal_rencana(r.get("Tanggal", ""), mulai) == tgl:
                return r
    return {}


def belum_mulai(prof: dict, tgl: dt.date) -> bool:
    """Channel baru mulai diproduksi pada tanggal pertama rencananya (mis. mulai tanggal 21), tidak lebih awal."""
    import jadwal
    import rencana
    semua = [t for f in rencana.file_rencana(prof["id"]).glob("jadwal-*.md") if (mulai := jadwal.tanggal_berkas(f))
             for t in jadwal.tanggal_di_tabel(f.read_text(encoding="utf-8"), mulai)]
    return bool(semua and tgl < min(semua))


def baru_dari(hasil: Path, sumber: Path) -> bool:
    return hasil.is_file() and sumber.is_file() and hasil.stat().st_mtime > sumber.stat().st_mtime


def naskah(prof: dict, slug: str, rencana: dict) -> dict:
    sb_path = TEAM / "sekar/catatan/naskah" / f"{slug}.storyboard.json"
    if sb_path.is_file():
        log("   naskah sudah ada — dipakai")
        return p.load_json(sb_path)
    k = prof["konten"]
    lalu = [p.load_json(f).get("judul") for f in sorted((TEAM / "sekar/catatan/naskah").glob(f"*-{kanal.kode(prof)}.storyboard.json"))[-15:]]
    topik = (f"Topik dari rencana: **{rencana.get('Topik')}** (asal: {rencana.get('Asal', '-')}); judul kerja: {rencana.get('Judul kerja', '-')}; "
             f"hook usulan: {rencana.get('Hook', '-')}; musik: {rencana.get('Musik', '-')}; catatan risiko: {rencana.get('Risiko', '-')}."
             if rencana else f"Belum ada rencana untuk hari ini — pilih sendiri satu topik sesuai niche yang belum pernah dibuat. Sudah dibuat: {lalu}")
    working("sekar", f"Menulis naskah {prof['nama']}")
    for percobaan in (1, 2):
        reply = ask("sekar", f"""TUGAS PRODUKSI — channel {prof['nama']} ({p.TODAY})
Niche: {k['niche']}. Format: {k['format']}, {k['durasi']}, penonton {prof['target']['penonton']}. Gaya cerita: {k['gaya_cerita']}.
Hindari: {k['hindari']}. {('Brief: ' + k['brief']) if k['brief'] else ''}
{topik}
Tulis naskah Shorts (±95–120 kata, 40–55 detik) — skill `teknik-cerita` + `gaya-bahasa-lisan`: buka dengan hook kuat, alur jelas,
tutup dengan makna yang membekas. Bila cerita rakyat/legenda: sampaikan sebagai legenda ("konon", "menurut cerita"), sebut asalnya.
Tulis `catatan/naskah/{slug}.storyboard.json`: {{"judul" (≤ 70 karakter, boleh 1 emoji), "naskah":[kalimat],
"scenes":[{{"id":"a1","kalimat":[1,2],"latar","aksi","suasana","caption"(opsional)}}], "musik", "deskripsi" (2–3 kalimat + asal cerita),
"tags":[...]}} — 6–8 adegan, nomor kalimat berurutan mencakup semua kalimat tepat sekali.
{p.PESAN_RULE} Pesan untuk Bayu (nada & lafal) dan Nadia (suasana visual).
Baris terakhir persis:
NASKAH: catatan/naskah/{slug}.storyboard.json""")
        try:
            sb = p.load_json(sb_path)
            urut = [x for s in sb["scenes"] for x in s["kalimat"]]
            if sb.get("judul") and sb.get("naskah") and urut == list(range(1, len(sb["naskah"]) + 1)):
                say("sekar", pesan(reply, f"Bayu, naskah \"{sb['judul']}\" siap."))
                done("sekar", f"Naskah {len(sb['naskah'])} kalimat")
                return sb
        except Exception:
            pass
        sb_path.unlink(missing_ok=True)
        log("   storyboard tidak valid — Sekar diminta menulis ulang")
    raise p.StageError("naskah tidak valid setelah 2 percobaan")


def narasi(sb: dict, out: Path, bahasa: str) -> dict:
    audio = tu.audio_tersimpan(out, sb)
    if audio:
        log("   narasi sudah ada untuk naskah ini — dipakai")
        return audio
    working("bayu", f"Narasi ({bahasa}) + timestamp kata")
    audio = make_narration(sb["naskah"], TEAM / "bayu", out, "default", dur_range=(35, 60), bahasa=bahasa)
    (out / "naskah.sha").write_text(tu.sidik(sb), encoding="utf-8")
    dc.result("bayu", f"🎙️ Narasi: {sb['judul']}", "ok", "; ".join(audio["report"]["masalah"]) or "Semua butir lolos.",
              [("Durasi", f"{audio['report']['durasi_dtk']} dtk")], [audio["wav"]])
    done("bayu", f"Narasi {audio['report']['durasi_dtk']} dtk")
    return audio


def cuplikan(video: Path, fdir: Path, n: int = 6) -> list[Path]:
    fdir.mkdir(parents=True, exist_ok=True)
    for old in fdir.glob("qc-*.jpg"):
        old.unlink()
    dur = float(p.ffprobe(video)["format"]["duration"])
    files = []
    for i in range(n):
        f = fdir / f"qc-{i + 1}.jpg"
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{dur * (i + 0.5) / n:.2f}", "-i", str(video),
                        "-frames:v", "1", "-vf", "scale=540:-1", "-q:v", "3", str(f)], check=True)
        files.append(f)
    return files


def qc(prof: dict, slug: str, sb: dict, video: Path) -> tuple[str, str, list[str]]:
    qa = TEAM / "laras/catatan/qa" / f"{slug}.md"
    if baru_dari(qa, video) and "LOLOS" in qa.read_text(encoding="utf-8")[:3000]:
        return "LOLOS", "QC sebelumnya lolos", []
    files = cuplikan(video, TEAM / "nadia/catatan/render" / slug)
    working("laras", f"QC {prof['nama']}")
    reply = ask("laras", f"""TUGAS PRODUKSI — QC channel {prof['nama']} ({p.TODAY}) — film Animation Studio
Naskah & storyboard: ../sekar/catatan/naskah/{slug}.storyboard.json. Cuplikan merata sepanjang video (lihat SETIAP gambar dengan Read):
{', '.join(f'../nadia/catatan/render/{slug}/{f.name}' for f in files)}
Periksa: adegan cocok dengan naskah, gambar terisi penuh (TIDAK ada area kosong/hitam besar, benda terpotong), tokoh konsisten,
subtitle & teks terbaca dan berada di area aman, tidak ada yang aneh/menyeramkan, bahasa & ejaan benar, cerita rakyat disampaikan
sebagai legenda (bukan klaim sejarah), tidak menyinggung budaya/agama asal cerita.
ATURAN STATUS: REVISI hanya bila ada yang HARUS diperbaiki: gambar/animasi → Nadia; naskah/judul → Sekar.
Simpan laporan ke `catatan/qa/{slug}.md` dengan baris `Status: LOLOS` atau `Status: REVISI` dan daftar temuan.
{p.PESAN_RULE} Jika LOLOS: pesan untuk Yoga; jika REVISI: pesan untuk rekan yang memperbaiki.
Baris terakhir persis:
QA: <LOLOS/REVISI> | KEMBALI: <nama rekan, atau -> | RINGKAS: <≤ 15 kata>""", [TEAM / "sekar/catatan", TEAM / "nadia/catatan"])
    st = "LOLOS" if "LOLOS" in (field(reply, "QA") or "").upper() else "REVISI"
    kembali = [n.strip().lower() for n in (field(reply, "KEMBALI") or "").split(",") if n.strip().lower() in p.S]
    say("laras", pesan(reply, f"QC {prof['nama']}: {st}."))
    return st, field(reply, "RINGKAS") or "", kembali


def perbaiki_film(slug: str, temuan: str) -> Path:
    """Nadia memperbaiki film sesuai temuan QC (proyek sama), lalu dirender ulang."""
    proj = studio.STUDIO_DIR / slug
    working("nadia", "Memperbaiki film sesuai QC")
    ask("nadia", f"""PERBAIKAN FILM (skill `animation-studio`) — proyek `catatan/studio/{slug}/`.
Temuan QC Laras yang harus diperbaiki:
{temuan[-2500:]}
Ubah seperlunya di score.js / film.js / song.js (jangan sentuh engine/). Pipeline akan merender ulang.
Baris terakhir persis:
DIPERBAIKI: <ringkas>""", [studio.SKILL])
    err = studio.periksa_kode(proj)
    mp4, galat = (None, "; ".join(err)) if err else studio.render(proj)
    if not mp4:
        raise p.StageError("render ulang setelah QC gagal: " + galat[:300])
    import shutil
    shutil.copy(mp4, OUT / slug / "video.mp4")
    return OUT / slug / "video.mp4"


def jam_tayang(prof: dict, tgl: dt.date) -> str:
    h, m = map(int, prof["jadwal"]["jam_tayang"].split(":"))
    t = dt.datetime(tgl.year, tgl.month, tgl.day, h, m, tzinfo=WIB)
    while t < dt.datetime.now(WIB) + dt.timedelta(minutes=90):
        t += dt.timedelta(days=1)
    return t.isoformat()


def paket(prof: dict, slug: str, sb: dict, qa: str, tgl: dt.date, saudara: list[dict], ikut_induk: str | None = None) -> None:
    out = OUT / slug
    if (out / "publikasi.json").is_file():
        log("   paket sudah ada")
        return
    working("yoga", f"Paket publikasi {prof['nama']}")
    en = prof["bahasa"] == "en"
    kaki = "\n".join([*(f"{'🇮🇩 Indonesian version' if en else '🌍 English version'}: {s['nama']} ({s.get('handle') or ''})" for s in saudara),
                      "🎬 Made with the help of AI, supervised by humans." if en else "🎬 Dibuat dengan bantuan AI, diawasi manusia."])
    tags = sb.get("tags") or []
    pub = {"judul": sb["judul"][:100], "deskripsi": (sb.get("deskripsi", "").strip() + "\n\n" + kaki).strip(),
           "tags": tags if isinstance(tags, list) else [t.strip() for t in str(tags).split(",")], "kategori": "1",
           "bahasa": prof["bahasa"], "privacy": "private", "publish_at": jam_tayang(prof, tgl), "made_for_kids": False,
           "contains_synthetic_media": False, "kanal": prof["id"], "catatan": f"QC Laras: {qa}"}
    (out / "publikasi.json").write_text(json.dumps(pub, ensure_ascii=False, indent=1), encoding="utf-8")
    tayang = pub["publish_at"].replace("T", " ")[:16] + " " + konf.ZONA_LABEL
    fields = [("Channel", prof["nama"]), ("Tayang", tayang), ("QC Laras", qa)]
    if ikut_induk and qa == "LOLOS" and prof["jadwal"]["persetujuan"] == "ikut_induk" and \
            (p.load_json(OUT / ikut_induk / "keputusan.json") if (OUT / ikut_induk / "keputusan.json").is_file() else {}).get("keputusan") == "setuju":
        import publish
        (out / "keputusan.json").write_text(json.dumps({"keputusan": "setuju", "lewat": "ikut ✅ induk"}), encoding="utf-8")
        res = publish.publish_slug(slug, log)
        say("yoga", f"Raka, versi {prof['nama']} terjadwal ikut ✅ induk: {res.get('url')}")
        return
    dc.result("yoga", f"📦 [{prof['nama']}] {sb['judul']}", "tunggu",
              f"Tonton lalu tekan ✅ untuk unggah ke **{prof['nama']}** (tayang {tayang}) atau ❌ + alasan."
              + ("" if qa == "LOLOS" else "\n⚠️ QC Laras masih mencatat temuan — lihat laporan."),
              fields, [out / "video.mp4"], components=dc.approval_buttons(slug))
    import pengaturan
    if pengaturan.persetujuan_otomatis(slug, qa, log):
        say("yoga", f"Video {prof['nama']} lolos QC Laras → disetujui otomatis & dijadwalkan tayang ✅")
        done("yoga", f"Paket {prof['nama']} disetujui otomatis")
    else:
        say("yoga", f"Bos, video {prof['nama']} siap ditinjau: \"{sb['judul']}\" (tayang {tayang}). Tombol ✅/❌ di {dc.mention('yoga')} 🙏")
        done("yoga", f"Paket {prof['nama']} menunggu ✅ Bos")


def produksi_kanal(prof: dict, tgl: dt.date) -> str | None:
    """Satu video channel konten-baru (mesin studio) + versi turunannya. Kembalikan slug."""
    kd = kanal.kode(prof)
    slug = f"{tgl.isoformat()}-{kd}"
    out = OUT / slug
    out.mkdir(exist_ok=True)
    gaya = prof["konten"]["gaya_studio"]
    rc = rencana_hari(prof, tgl)
    (out / "run.json").write_text(json.dumps({"label": f"Produksi {prof['nama']} {tgl.isoformat()}", "topik": rc.get("Topik") or rc.get("Judul kerja"),
                                              "fmt": f"studio-{gaya}", "kanal": prof["id"], "bahasa": prof["bahasa"]}, ensure_ascii=False), encoding="utf-8")
    t0 = time.time()
    kendali.mulai_kerja(slug, "slot-service.log")
    log(f"===== {prof['nama']} {tgl} dimulai =====")
    say("raka", f"Tim, produksi **{prof['nama']}** hari ini dimulai{(': ' + rc.get('Judul kerja')) if rc.get('Judul kerja') else ''}. "
                f"Sekar → Bayu → Nadia (film {gaya}) → Laras → Yoga.")
    sb = naskah(prof, slug, rc)
    audio = narasi(sb, out, prof["bahasa"])
    video = out / "video.mp4"
    if not baru_dari(video, out / "narasi.wav"):
        video = studio.produksi_studio(slug, sb, audio, gaya)
    qa, ringkas, kembali = qc(prof, slug, sb, video)
    if qa == "REVISI" and "nadia" in kembali:
        temuan = (TEAM / "laras/catatan/qa" / f"{slug}.md").read_text(encoding="utf-8") if (TEAM / "laras/catatan/qa" / f"{slug}.md").is_file() else ringkas
        video = perbaiki_film(slug, temuan)
        qa, ringkas, kembali = qc(prof, slug, sb, video)
    done("laras", f"QC {prof['nama']}: {qa} — {ringkas}")
    turunan = kanal.turunan_dari(prof["id"])
    paket(prof, slug, sb, qa, tgl, turunan)
    log(f"SELESAI dalam {(time.time() - t0) / 60:.1f} menit → {out}")

    for tp in turunan:  # versi bahasa lain: film yang sama, narasi & teks layar diganti
        if kanal.HARI[tgl.weekday()] not in tp["jadwal"]["hari"]:
            continue
        slug_t = f"{slug}-{tp['bahasa']}"
        out_t = OUT / slug_t
        if (out_t / "publikasi.json").is_file():
            continue
        out_t.mkdir(exist_ok=True)
        (out_t / "run.json").write_text(json.dumps({"label": f"Turunan {tp['nama']} {tgl.isoformat()}", "topik": rc.get("Topik"), "fmt": f"studio-{gaya}",
                                                    "induk": slug, "kanal": tp["id"], "bahasa": tp["bahasa"]}, ensure_ascii=False), encoding="utf-8")
        t1 = time.time()
        kendali.selesai_kerja(slug)
        kendali.mulai_kerja(slug_t, "slot-service.log")
        log(f"===== turunan {tp['nama']} dimulai =====")
        sb_path = TEAM / "sekar/catatan/naskah" / f"{slug}.{tp['bahasa']}.storyboard.json"
        sb_t = tu.naskah(slug, tp, sb, sb_path)
        sb_t["bahasa"] = tp["bahasa"]
        import shutil
        shutil.copy(sb_path, TEAM / "sekar/catatan/naskah" / f"{slug_t}.storyboard.json")
        audio_t = narasi(sb_t, out_t, tp["bahasa"])
        video_t = out_t / "video.mp4"
        if not baru_dari(video_t, out_t / "narasi.wav"):
            video_t = studio.adaptasi_studio(slug, slug_t, sb_t, audio_t)
        qa_t, ringkas_t, _ = qc(tp, slug_t, sb_t, video_t)
        done("laras", f"QC {tp['nama']}: {qa_t} — {ringkas_t}")
        paket(tp, slug_t, sb_t, qa_t, tgl, [prof], ikut_induk=slug)
        log(f"SELESAI turunan dalam {(time.time() - t1) / 60:.1f} menit → {out_t}")
    return slug


def picu_instagram() -> None:
    """Tiap 5 menit: posting Reels yang jatuh tempo (proses latar sendiri — tidak menunggu & tidak memakai kunci produksi)."""
    try:
        import instagram
        import sistem
        if instagram.ada_pekerjaan():
            sistem.jalankan_latar(sistem.python("instagram.py") + ["--jalankan"], konf.KODE, OUT / "instagram.log")
    except Exception as e:
        log(f"picu Instagram gagal: {e}")


def picu_facebook() -> None:
    """Tiap 5 menit: posting video Halaman Facebook yang jatuh tempo (proses latar sendiri, tanpa kunci produksi)."""
    try:
        import facebook
        import sistem
        if facebook.ada_pekerjaan():
            sistem.jalankan_latar(sistem.python("facebook.py") + ["--jalankan"], konf.KODE, OUT / "facebook.log")
    except Exception as e:
        log(f"picu Facebook gagal: {e}")


def slug_turunan(induk: dict, tp: dict, tgl: dt.date) -> str:
    import teater
    return f"{teater.slug_cerita(induk, tgl)}-{tp['bahasa']}"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--kanal")
    ap.add_argument("--tanggal")
    x = ap.parse_args()
    if not x.kanal:
        picu_instagram()
        picu_facebook()
    tgl = dt.date.fromisoformat(x.tanggal) if x.tanggal else dt.date.today()
    utama = kanal._utama()
    if x.kanal:
        target = [kanal.baca(kanal.cari(x.kanal))]
    else:
        now = dt.datetime.now()
        jendela = now.replace(minute=now.minute - now.minute % 5, second=0, microsecond=0)  # timer tiap 5 menit

        def jatuh_tempo(jam: str) -> bool:
            try:
                h, m = map(int, jam.split(":"))
            except ValueError:
                return False
            return jendela <= now.replace(hour=h, minute=m, second=0, microsecond=0) < jendela + dt.timedelta(minutes=5)
        import teater
        target = [pf for pf in kanal.jadwal_hari(tgl) if pf["jenis"] == "baru" and pf["id"] != utama
                  and not (pf.get("teater") or {}).get("aktif")
                  and jatuh_tempo(pf["jadwal"]["jam_produksi"]) and not belum_mulai(pf, tgl)
                  and not rencana_hari(pf, tgl).get("_lewati")]
        # teater serial (termasuk channel utama): satu cerita tiap siklus, di jam produksinya
        target += [pf for pf in kanal.daftar() if pf["status"] == "aktif" and pf["jenis"] == "baru"
                   and teater.hari_cerita(pf, tgl) and (jatuh_tempo(pf["jadwal"]["jam_produksi"]) or teater.perlu_dilanjutkan(pf, tgl))
                   and not rencana_hari(pf, tgl).get("_lewati")]
        # channel bahasa lain (konten sendiri) di jam produksinya sendiri → jendela kuota Claude terpisah dari induk
        target += [dict(tp, _induk=ind) for ind in kanal.daftar() if ind["status"] == "aktif" and ind["jenis"] == "baru"
                   and int((ind.get("teater") or {}).get("versi", 1)) >= 2 and teater.hari_cerita(ind, tgl)
                   for tp in kanal.turunan_dari(ind["id"])
                   if jatuh_tempo(tp["jadwal"]["jam_produksi"]) or teater.perlu_dilanjutkan(tp, tgl, slug_turunan(ind, tp, tgl))]
    if not target:
        return 0
    for _ in range(36):  # produksi lain berjalan → tunggu (maks 3 jam)
        if p.acquire_lock():
            break
        time.sleep(300)
    else:
        log("produksi lain berjalan terlalu lama — slot dilewati")
        return 2
    hasil = 0
    for prof in target:
        if prof.get("_induk"):
            import teater
            import teater2
            ind = prof.pop("_induk")
            sl = slug_turunan(ind, prof, tgl)
            try:
                teater2.produksi_mandiri(ind, prof, teater.slug_cerita(ind, tgl), tgl)
                teater.selesai_ditandai(prof, tgl, sl)
            except Exception as e:
                hasil = 1
                teater.tandai_gagal(prof, tgl, str(e), sl)
                log(f"GAGAL {prof['nama']}: {e}")
                dc.error(f"Produksi {prof['nama']} gagal: {str(e)[:300]}")
                say("raka", f"Bos, produksi {prof['nama']} terhenti: {str(e)[:200]}. Kucoba lagi otomatis tiap "
                            f"{teater.COBA_LAGI_MENIT} menit, melanjutkan dari tahap terakhir.")
            continue
        if (prof.get("teater") or {}).get("aktif"):
            import teater
            try:
                if teater.hari_cerita(prof, tgl) or x.kanal:
                    if int((prof.get("teater") or {}).get("versi", 1)) >= 2:
                        import teater2
                        teater2.produksi_cerita(prof, tgl)
                    else:
                        teater.produksi_cerita(prof, tgl)
                    teater.selesai_ditandai(prof, tgl)
            except Exception as e:
                hasil = 1
                teater.tandai_gagal(prof, tgl, str(e))
                log(f"GAGAL teater {prof['nama']}: {e}")
                dc.error(f"Teater {prof['nama']} gagal: {str(e)[:300]}")
                say("raka", f"Bos, cerita teater {prof['nama']} terhenti: {str(e)[:200]}. Kucoba lagi otomatis tiap "
                            f"{teater.COBA_LAGI_MENIT} menit, melanjutkan dari tahap terakhir (bukan mengulang dari awal).")
            continue
        if prof["konten"]["mesin"] != "studio":
            log(f"{prof['nama']}: mesin '{prof['konten']['mesin']}' belum didukung slot (hanya studio) — dilewati")
            continue
        try:
            produksi_kanal(prof, tgl)
        except Exception as e:
            hasil = 1
            log(f"GAGAL {prof['nama']}: {e}")
            dc.error(f"Produksi {prof['nama']} gagal: {str(e)[:300]}")
            say("raka", f"Bos, produksi {prof['nama']} terhenti: {str(e)[:200]}. Bisa dilanjutkan dari tahap terakhir dengan "
                        f"`kantor slot {kanal.kode(prof)}` (atau minta aku).")
    return hasil


if __name__ == "__main__":
    sys.exit(main())
