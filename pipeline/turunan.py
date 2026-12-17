"""turunan.py — produksi versi bahasa lain (channel turunan, mis. versi Inggris dari channel utama).

  turunan.py <slug-induk> <channel>            channel = id / nama / @handle channel turunan (lihat Profil Channel)

Tanpa produksi ulang dari nol: riset, gambar adegan (episode Nadia), efek suara & musik dipakai ulang dari video induk.
  1. Sekar  — adaptasi naskah ke bahasa channel (hook baru, adegan sama) → <induk>.<bahasa>.storyboard.json
              (bila file itu sudah ada, mis. hasil tugas sebelumnya, langsung dipakai)
  2. Bayu   — narasi bahasa channel (profil suara channel / default + gaya bahasa) + timestamp kata untuk subtitle
  3. Nadia  — render ulang episode induk dengan audio, subtitle, dan caption baru
  4. Laras  — QC versi turunan (bahasa, sinkron, fakta tetap sesuai riset induk); 1 putaran revisi naskah bila perlu
  5. Yoga   — paket publikasi untuk channel turunan + tombol ✅/❌ (atau ikut ✅ induk bila profil `ikut_induk`)
Hasil di ~/kantor-output/<induk>-<bahasa>/ — terbaca panel (Produksi, Persetujuan, Kalender) seperti produksi biasa.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

import konfigurasi as konf
import produksi as p
import kanal
import kendali
from tts import make_narration

dc, kc, log, say, working, done, ask, field, pesan = p.dc, p.kc, p.log, p.say, p.working, p.done, p.ask, p.field, p.pesan
TEAM, OUT, REMOTION = p.TEAM, p.OUTPUT, p.REMOTION
NAMA_BAHASA = {"en": "Inggris (American English)", "id": "Indonesia"}
DUR = (35, 58)


def sidik(sb: dict) -> str:
    return hashlib.sha1(json.dumps(sb.get("naskah"), ensure_ascii=False).encode()).hexdigest()


def baru_dari(hasil: Path, sumber: Path) -> bool:
    """`hasil` ada dan lebih baru dari `sumber` (tahap itu sudah selesai untuk masukan yang sekarang)."""
    return hasil.is_file() and sumber.is_file() and hasil.stat().st_mtime > sumber.stat().st_mtime


def audio_tersimpan(out: Path, sb: dict) -> dict | None:
    """Narasi yang sudah dibuat untuk naskah yang sama persis (lanjut setelah terputus, bukan rekam ulang)."""
    f = {k: out / n for k, n in (("wav", "narasi.wav"), ("words", "words.json"), ("rep", "audio-report.json"), ("sha", "naskah.sha"))}
    if not all(x.is_file() for x in f.values()) or f["sha"].read_text().strip() != sidik(sb):
        return None
    w = p.load_json(f["words"])
    return {"wav": f["wav"], "words": w["words"], "sentences": w["sentences"], "report": p.load_json(f["rep"])}


def kredit_sfx(induk: str) -> str:
    """Kredit ElevenLabs hanya wajib bila video induk memakai efek dari paket gratis (lisensi non-komersial)."""
    f = OUT / induk / "audio-extra.json"
    wajib = f.is_file() and p.load_json(f).get("credit_elevenlabs")
    return ", WAJIB sertakan kredit 'Sound effects: ElevenLabs'" if wajib else ""


def validasi(sb: dict, induk_sb: dict) -> list[str]:
    err = []
    naskah = sb.get("naskah")
    if not isinstance(naskah, list) or not all(isinstance(k, str) and k.strip() for k in naskah) or not 5 <= len(naskah) <= 25:
        return ["`naskah` harus daftar kalimat (5–25 kalimat)"]
    kata = sum(len(k.split()) for k in naskah)
    if not 80 <= kata <= 150:
        err.append(f"panjang naskah {kata} kata (target ±100–120 kata agar 40–50 detik)")
    ids = [s.get("id") for s in sb.get("scenes", [])]
    ids_induk = [s["id"] for s in induk_sb["scenes"]]
    if ids != ids_induk:
        err.append(f"id adegan harus sama & berurutan seperti induk: {ids_induk}")
        return err
    urut = [k for s in sb["scenes"] for k in s.get("kalimat", [])]
    if urut != list(range(1, len(naskah) + 1)):
        err.append(f"`kalimat` tiap adegan harus berurutan dan mencakup semua kalimat 1..{len(naskah)} tepat sekali")
    if not sb.get("judul") or len(sb["judul"]) > 100:
        err.append("`judul` wajib (≤ 100 karakter)")
    return err


def naskah(induk: str, prof: dict, induk_sb: dict, sb_path: Path, temuan: str = "") -> dict:
    """Adaptasi naskah oleh Sekar (atau pakai file yang sudah ada bila valid & tanpa temuan)."""
    if sb_path.is_file() and not temuan:
        sb = p.load_json(sb_path)
        if not validasi(sb, induk_sb):
            log(f"   naskah {prof['bahasa']} sudah ada & valid — dipakai: {sb_path.name}")
            return sb
    working("sekar", f"Adaptasi naskah ke bahasa {NAMA_BAHASA.get(prof['bahasa'], prof['bahasa'])}")
    for percobaan in (1, 2):
        reply = ask("sekar", f"""TUGAS PRODUKSI TURUNAN — channel {prof['nama']} ({p.TODAY})
Adaptasi video induk `{induk}` ke bahasa {NAMA_BAHASA.get(prof['bahasa'], prof['bahasa'])} untuk penonton {prof['target']['negara']}
({prof['target']['penonton']}). BUKAN terjemahan kata per kata: hook 3 detik baru yang kuat untuk penonton itu, gaya ngobrol
natural, ±100–120 kata (40–50 detik). Fakta & batasan riset induk tetap berlaku: ../dimas/catatan/riset/{induk}.md (bila ada; untuk legenda/cerita rakyat ikuti isi naskah induk, sampaikan sebagai legenda).
Storyboard induk: catatan/naskah/{induk}.storyboard.json — gambar adegannya DIPAKAI ULANG, jadi isi tiap adegan harus
tetap cocok dengan gambarnya.{(' Gaya channel: ' + prof['konten']['gaya_cerita']) if prof['konten']['gaya_cerita'] else ''}
{('TEMUAN QC YANG HARUS DIPERBAIKI:' + chr(10) + temuan) if temuan else ''}
Tulis `catatan/naskah/{sb_path.name}` (JSON) dengan field: "format":"kartun", "bahasa":"{prof['bahasa']}", "induk":"{induk}",
"judul" (≤ 70 karakter, boleh 1 emoji), "naskah" (daftar kalimat), "scenes" (id SAMA & berurutan dengan induk; tiap adegan
{{"id","kalimat":[nomor kalimat 1-based, berurutan, mencakup semua kalimat tepat sekali],"caption"(opsional, teks layar singkat
dalam bahasa ini)}}), "musik", "deskripsi" (bahasa ini{kredit_sfx(induk)}), "tags" (daftar), "lafal".
{p.PESAN_RULE} Pesan untuk Bayu (nada & lafal penting).
Baris terakhir persis:
NASKAH: catatan/naskah/{sb_path.name} | KATA: <jumlah>""", [TEAM / "dimas/catatan"])
        try:
            sb = p.load_json(sb_path)
            err = validasi(sb, induk_sb)
        except Exception as e:
            sb, err = {}, [f"file tidak terbaca: {e}"]
        if not err:
            say("sekar", pesan(reply, f"Bayu, naskah {prof['nama']} sudah siap — {len(sb['naskah'])} kalimat."))
            done("sekar", f"Naskah {prof['bahasa']} siap — {sum(len(k.split()) for k in sb['naskah'])} kata")
            return sb
        temuan = "Pipeline menolak storyboard: " + "; ".join(err)
        log("   " + temuan)
    raise p.StageError("naskah turunan tidak valid: " + temuan)


def suara(prof: dict, sb: dict, out: Path, slug: str) -> dict:
    working("bayu", f"Narasi bahasa {prof['bahasa']} + timestamp kata")
    res = make_narration(sb["naskah"], TEAM / "bayu", out, prof.get("suara_profil") or "default", dur_range=DUR, bahasa=prof["bahasa"])
    r = res["report"]
    blokir = [m for m in r["masalah"] if m.startswith("durasi") or m.startswith("timestamp")]
    rep = TEAM / "bayu/catatan/audio" / f"{slug}.md"
    rep.parent.mkdir(exist_ok=True)
    rep.write_text(f"# Laporan Audio: {slug} (turunan {prof['nama']})\nTanggal: {p.TODAY}\n\n"
                   + "\n".join(f"- {k}: {v}" for k, v in r.items() if k != "masalah")
                   + "\n\n## Masalah\n" + ("\n".join(f"- {m}" for m in r["masalah"]) or "- tidak ada") + "\n", encoding="utf-8")
    mp3 = out / "narasi.mp3"
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(res["wav"]), "-b:a", "128k", str(mp3)], check=True)
    fields = [("Durasi", f"{r['durasi_dtk']} dtk"), ("Kenyaringan", f"{r['loudness_lufs']} LUFS"),
              ("Timestamp kata", f"{r['kata_bertimestamp']}/{r['kata_naskah']}"), ("Mesin", str(r.get("mesin", "-")))]
    if blokir:
        dc.result("bayu", f"🎙️ Narasi [{prof['nama']}]", "revisi", "\n".join(blokir), fields, [mp3])
        raise p.StageError("audio turunan: " + "; ".join(blokir))
    dc.result("bayu", f"🎙️ Narasi [{prof['nama']}]: {sb['judul']}", "ok", "; ".join(r["masalah"]) or "Semua butir lolos.", fields, [mp3])
    say("bayu", f"Nadia, narasi {prof['nama']} sudah jadi — {r['durasi_dtk']} detik. Gambarnya pakai episode induk ya 🎬")
    done("bayu", f"Narasi {prof['bahasa']} {r['durasi_dtk']} dtk")
    return res


def render(induk: str, slug: str, sb: dict, audio: dict, out: Path) -> dict:
    working("nadia", "Render ulang episode induk dengan suara & subtitle baru")
    pub = out / "public"
    pub.mkdir(exist_ok=True)
    shutil.copy(audio["wav"], pub / "narasi.wav")
    extra = p.load_json(OUT / induk / "audio-extra.json") if (OUT / induk / "audio-extra.json").is_file() else {}
    for f in extra.get("_files", []):
        if Path(f).is_file():
            shutil.copy(f, pub / Path(f).name)
    for e in extra.get("sfx", []):  # bunyi sekali: posisi relatif dalam adegan → waktu pada narasi bahasa ini
        if e.get("rel") is not None and e["scene"] < len(sb["scenes"]):
            sc = sb["scenes"][e["scene"]]
            a = audio["sentences"][sc["kalimat"][0] - 1]["start"]
            b = audio["sentences"][sc["kalimat"][-1] - 1]["end"]
            e["t"] = round(a + (b - a) * e["rel"], 2)
    props = {"words": audio["words"], "sentences": audio["sentences"], "audio": "narasi.wav",
             "durationSec": round(audio["report"]["durasi_dtk"], 2), "theme": p.THEME, "episode": induk,
             **({"sfx": extra["sfx"]} if extra.get("sfx") else {}), **({"music": extra["music"]} if extra.get("music") else {}),
             "scenes": [{"id": s["id"], "kalimat": s["kalimat"], **({"caption": s["caption"]} if s.get("caption") else {})}
                        for s in sb["scenes"]]}
    (out / "props.json").write_text(json.dumps(props, ensure_ascii=False))
    (out / "audio-extra.json").write_text(json.dumps(extra, ensure_ascii=False, indent=1))
    video = out / "video.mp4"
    t0 = time.time()
    subprocess.run([konf.NPX, "remotion", "render", "src/index.ts", "Cartoon", str(video), "--props", str(out / "props.json"),
                    "--concurrency", "2", "--crf", "20", "--public-dir", str(pub), "--log", "error"],
                   cwd=REMOTION, check=True, timeout=40 * 60)
    info = p.ffprobe(video)
    v = next(s for s in info["streams"] if s["codec_type"] == "video")
    dur = float(info["format"]["duration"])
    rd = {"resolusi": f"{v['width']}×{v['height']}", "durasi_dtk": round(dur, 2), "ukuran_mb": round(video.stat().st_size / 1e6, 1),
          "waktu_render_dtk": round(time.time() - t0)}
    masalah = [m for m, bad in (("resolusi bukan 1080×1920", (v["width"], v["height"]) != (1080, 1920)), ("durasi > 60 dtk", dur > 60)) if bad]
    fdir = TEAM / "nadia/catatan/render" / slug
    fdir.mkdir(parents=True, exist_ok=True)
    for old in fdir.glob("*.jpg"):
        old.unlink()
    for i, s in enumerate(sb["scenes"], 1):  # cuplikan tengah tiap adegan (untuk QC & thumbnail panel)
        a = audio["sentences"][s["kalimat"][0] - 1]["start"]
        b = audio["sentences"][s["kalimat"][-1] - 1]["end"]
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{(a + b) / 2:.2f}", "-i", str(video),
                        "-frames:v", "1", "-vf", "scale=540:-1", "-q:v", "3", str(fdir / f"adegan-{i}.jpg")], check=True)
    (fdir / "laporan-render.md").write_text(f"# Laporan Render: {slug}\nEpisode induk `{induk}` dipakai ulang.\n\n"
                                            + "\n".join(f"- {k}: {x}" for k, x in rd.items())
                                            + "\n- cek otomatis: " + ("; ".join(masalah) or "lolos") + "\n", encoding="utf-8")
    if masalah:
        raise p.StageError("render turunan: " + "; ".join(masalah))
    dc.result("nadia", f"🎬 Video [{sb['judul']}]", "ok", "Episode induk dipakai ulang dengan narasi & subtitle baru.",
              [("Durasi", f"{rd['durasi_dtk']} dtk"), ("Ukuran", f"{rd['ukuran_mb']} MB"), ("Render", f"{rd['waktu_render_dtk']} dtk")], [video])
    say("nadia", f"Laras, versi {sb.get('bahasa', '').upper()} sudah dirender ({rd['durasi_dtk']} dtk). Tolong dicek ya 🙏\n🎬 {dc.mention('nadia')}")
    done("nadia", f"Render turunan {rd['durasi_dtk']} dtk")
    return rd


def qc(induk: str, slug: str, prof: dict, sb_name: str) -> tuple[str, str, list[str], Path | None]:
    working("laras", f"QC versi {prof['nama']}")
    qa_file = f"catatan/qa/{slug}.md"
    reply = ask("laras", f"""TUGAS PRODUKSI TURUNAN — QC channel {prof['nama']} ({p.TODAY})
Video ini versi bahasa {NAMA_BAHASA.get(prof['bahasa'], prof['bahasa'])} dari `{induk}` (sudah lolos QC). Gambar adegan sama dengan induk.
Periksa (skill `qa-shorts`, fokus yang berubah):
- Naskah & storyboard: ../sekar/catatan/naskah/{sb_name} — bahasa natural untuk penonton {prof['target']['negara']}, hook kuat,
  fakta TETAP sesuai riset induk ../dimas/catatan/riset/{induk}.md (tidak ada klaim baru), judul/deskripsi/tag.
- Laporan audio: ../bayu/catatan/audio/{slug}.md
- Cuplikan tiap adegan: ../nadia/catatan/render/{slug}/adegan-N.jpg (lihat dengan Read): adegan cocok dengan kalimatnya,
  subtitle terbaca, TIDAK ada teks bahasa Indonesia yang tertinggal di layar.
ATURAN STATUS: REVISI hanya bila naskah/judul/deskripsi harus diubah (→ Sekar) atau ada teks Indonesia di gambar (→ Nadia).
Simpan laporan ke `{qa_file}` dengan baris `Status: LOLOS` atau `Status: REVISI`.
{p.PESAN_RULE} Jika LOLOS: pesan untuk Yoga. Jika REVISI: pesan untuk rekan yang memperbaiki.
Baris terakhir persis:
QA: <LOLOS/REVISI> | KEMBALI: <nama rekan, atau -> | RINGKAS: <≤ 15 kata>""",
                [TEAM / "dimas/catatan", TEAM / "sekar/catatan", TEAM / "bayu/catatan", TEAM / "nadia/catatan"])
    st = "LOLOS" if "LOLOS" in (field(reply, "QA") or "").upper() else "REVISI"
    back = [n.strip().lower() for n in (field(reply, "KEMBALI") or "").split(",") if n.strip().lower() in p.S]
    path = TEAM / "laras" / qa_file
    return st, field(reply, "RINGKAS") or "", back, path if path.is_file() else None


def jam_tayang(prof: dict) -> str:
    """Tayang berikutnya pada jam profil (WIB), minimal 90 menit dari sekarang (waktu untuk ✅ Bos)."""
    wib = konf.ZONA
    sekarang = dt.datetime.now(wib)
    h, m = map(int, prof["jadwal"]["jam_tayang"].split(":"))
    t = sekarang.replace(hour=h, minute=m, second=0, microsecond=0)
    while t < sekarang + dt.timedelta(minutes=90):
        t += dt.timedelta(days=1)
    return t.isoformat()


def paket(induk: str, slug: str, prof: dict, sb: dict, qa: str, qa_path: Path | None, out: Path) -> dict:
    working("yoga", f"Paket publikasi {prof['nama']}")
    pi = p.load_json(OUT / induk / "publikasi.json") if (OUT / induk / "publikasi.json").is_file() else {}
    tags = sb.get("tags") or []
    pub = {"judul": sb["judul"], "deskripsi": sb.get("deskripsi", ""), "tags": tags if isinstance(tags, list) else [t.strip() for t in str(tags).split(",")],
           "kategori": pi.get("kategori", "24"), "bahasa": prof["bahasa"], "privacy": "private", "publish_at": jam_tayang(prof),
           "made_for_kids": bool(pi.get("made_for_kids", False)), "contains_synthetic_media": False,
           "kanal": prof["id"], "induk": induk, "catatan": f"Versi {prof['bahasa']} dari {induk}; QC Laras: {qa}"}
    (out / "publikasi.json").write_text(json.dumps(pub, ensure_ascii=False, indent=1), encoding="utf-8")
    ikut = prof["jadwal"]["persetujuan"] == "ikut_induk"
    kep_induk = (p.load_json(OUT / induk / "keputusan.json") if (OUT / induk / "keputusan.json").is_file() else {}).get("keputusan")
    files = [out / "video.mp4"] + ([qa_path] if qa_path else [])
    fields = [("Channel", prof["nama"]), ("Tayang", pub["publish_at"].replace("T", " ")[:16] + " " + konf.ZONA_LABEL), ("QC Laras", qa)]
    if ikut and kep_induk == "setuju" and qa == "LOLOS":
        (out / "keputusan.json").write_text(json.dumps({"keputusan": "setuju", "lewat": "ikut ✅ induk", "waktu": dt.datetime.now().isoformat()}))
        dc.result("yoga", f"📦 [{prof['nama']}] {sb['judul']}", "ok", "Ikut persetujuan video induk — langsung dijadwalkan.", fields, files)
        import publish
        res = publish.publish_slug(slug, log)
        say("yoga", f"Raka, versi {prof['nama']} sudah kujadwalkan ikut ✅ induk: {res.get('url')}")
        done("yoga", f"Terunggah ke {prof['nama']}")
        return pub
    dc.result("yoga", f"📦 [{prof['nama']}] {sb['judul']}", "tunggu",
              f"Versi {prof['bahasa'].upper()} dari video induk. Tonton lalu tekan ✅ untuk unggah ke **{prof['nama']}** atau ❌ + alasan."
              + ("" if qa == "LOLOS" else "\n⚠️ QC Laras masih mencatat temuan — lihat laporan."),
              fields, files, components=dc.approval_buttons(slug))
    import pengaturan
    if pengaturan.persetujuan_otomatis(slug, qa, log):
        say("yoga", f"Versi {prof['nama']} lolos QC Laras → disetujui otomatis & dijadwalkan tayang ✅")
        done("yoga", f"Paket {prof['nama']} disetujui otomatis")
    else:
        say("yoga", f"Bos, versi {prof['nama']} siap ditinjau: \"{sb['judul']}\" (tayang {fields[1][1]}). Tombol ✅/❌ ada di {dc.mention('yoga')} 🙏")
        done("yoga", f"Paket {prof['nama']} menunggu ✅ Bos")
    return pub


def main(induk: str, kanal_teks: str) -> int:
    kid = kanal.cari(kanal_teks)
    if not kid:
        print(f"Channel '{kanal_teks}' tidak ditemukan")
        return 2
    prof = kanal.baca(kid)
    if prof["jenis"] != "turunan":
        print(f"{prof['nama']} bukan channel turunan (jenis={prof['jenis']})")
        return 2
    d_induk = OUT / induk
    if not (d_induk / "video.mp4").is_file() or not (d_induk / "publikasi.json").is_file():
        print(f"Video induk {induk} belum selesai (butuh video & paket publikasi)")
        return 2
    if not p.acquire_lock():
        return 3
    slug = f"{induk}-{prof['bahasa']}"
    out = OUT / slug
    out.mkdir(exist_ok=True)
    kendali.mulai_kerja(slug)
    meta_induk = p.load_json(d_induk / "run.json")
    (out / "run.json").write_text(json.dumps({"label": f"Turunan {prof['nama']} {induk[:10]}", "topik": meta_induk.get("topik"),
                                              "fmt": "kartun", "induk": induk, "kanal": kid, "bahasa": prof["bahasa"]}, ensure_ascii=False))
    induk_sb = p.load_json(TEAM / "sekar/catatan/naskah" / f"{induk}.storyboard.json")
    sb_path = TEAM / "sekar/catatan/naskah" / f"{induk}.{prof['bahasa']}.storyboard.json"
    t0 = time.time()
    say("raka", f"Tim, kita buat versi **{prof['nama']}** ({NAMA_BAHASA.get(prof['bahasa'])}) dari video \"{p.load_json(d_induk / 'publikasi.json').get('judul')}\". "
                f"Gambar & riset pakai induk; Sekar adaptasi naskah → Bayu → Nadia → Laras → Yoga.")
    try:
        sb = naskah(induk, prof, induk_sb, sb_path)
        temuan = ""
        for putaran in (1, 2):
            shutil.copy(sb_path, TEAM / "sekar/catatan/naskah" / f"{slug}.storyboard.json")  # terbaca panel seperti produksi biasa
            # lanjutkan dari tahap terakhir yang selesai (mis. setelah terputus): pakai ulang hasil yang masih berlaku
            audio = audio_tersimpan(out, sb) if putaran == 1 else None
            if audio:
                log("   narasi sudah ada untuk naskah ini — dipakai ulang")
            else:
                audio = suara(prof, sb, out, slug)
                (out / "naskah.sha").write_text(sidik(sb))
            if putaran == 1 and baru_dari(out / "video.mp4", out / "narasi.wav"):
                log("   video sudah dirender dari narasi ini — dipakai ulang")
            else:
                render(induk, slug, sb, audio, out)
            qa_lama = TEAM / "laras/catatan/qa" / f"{slug}.md"
            if putaran == 1 and baru_dari(qa_lama, out / "video.mp4") and "LOLOS" in qa_lama.read_text(encoding="utf-8")[:4000]:
                log("   QC sudah LOLOS untuk video ini — dipakai ulang")
                qa, ringkas, kembali, qa_path = "LOLOS", "QC sebelumnya lolos", [], qa_lama
            else:
                qa, ringkas, kembali, qa_path = qc(induk, slug, prof, sb_path.name)
            if qa == "LOLOS" or putaran == 2 or "sekar" not in kembali:
                break
            temuan = (qa_path.read_text(encoding="utf-8")[-3000:] if qa_path else ringkas)
            say("laras", f"Sekar, versi {prof['nama']} perlu direvisi: {ringkas}")
            sb = naskah(induk, prof, induk_sb, sb_path, temuan)
        done("laras", f"QC {prof['nama']}: {qa} — {ringkas}")
        paket(induk, slug, prof, sb, qa, qa_path, out)
    except Exception as e:
        log(f"GAGAL turunan {slug}: {e}")
        dc.error(f"Produksi turunan {slug} gagal: {str(e)[:300]}")
        say("raka", f"Bos, versi {prof['nama']} gagal di tengah jalan: {str(e)[:200]}. Bisa diulang dengan `kantor turunan {induk} \"{prof['nama']}\"`.")
        return 1
    log(f"SELESAI turunan dalam {(time.time() - t0) / 60:.1f} menit → {out}")
    kc.jurnal("Raka", f"Versi {prof['nama']} dari {induk} selesai ({(time.time() - t0) / 60:.1f} menit), menunggu ✅ Bos")
    return 0


def otomatis(induk: str) -> None:
    """Dipanggil pengatur harian setelah video induk selesai: buat semua versi turunan aktif hari ini."""
    utama = kanal._utama()
    for prof in kanal.jadwal_hari(dt.date.today()):
        if prof["jenis"] == "turunan" and prof["induk"] == utama and not (OUT / f"{induk}-{prof['bahasa']}" / "publikasi.json").is_file():
            for percobaan in (1, 2):  # gagal (bukan limit — limit sudah ditunggu di dalam) → coba lagi, lanjut dari tahap terakhir
                log(f"→ produksi turunan otomatis: {prof['nama']} (percobaan {percobaan})")
                r = subprocess.run([sys.executable, "-u", str(Path(__file__).resolve()), induk, prof["id"]], cwd=Path(__file__).resolve().parent)
                if r.returncode == 0 or (OUT / f"{induk}-{prof['bahasa']}" / "publikasi.json").is_file():
                    break
                if percobaan == 1:
                    time.sleep(600)


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--otomatis":
        otomatis(sys.argv[2])
        sys.exit(0)
    if len(sys.argv) != 3:
        print(__doc__)
        sys.exit(2)
    sys.exit(main(sys.argv[1], sys.argv[2]))
