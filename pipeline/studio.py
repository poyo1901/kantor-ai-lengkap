"""studio.py — mesin animasi kedua: Animation Studio (gambar & musik dari kode, 6 gaya: kertas, flat, pixel, kapur,
neon, cat air). Dipakai channel yang Profil Channel-nya memilih gaya selain kartun flat (Remotion).

Pembagian kerja (Nadia tidak punya terminal — pipeline yang menjalankan perintah):
  1. pipeline menyiapkan proyek film di nadia/catatan/studio/<slug>/ (engine disalin dari skill), narasi Bayu jadi
     assets/narasi.wav + out/voice.json (format engine: kata ber-timestamp → subtitle per kata & gerak bibir)
  2. Nadia (skill `animation-studio`) menulis score.js, film.js, song.js
  3. pipeline memeriksa kodenya (pola terlarang), lalu: node song.js → render board/video → mux
  4. galat render dikembalikan ke Nadia untuk diperbaiki (maks 2 putaran)

  python studio.py --uji "<judul legenda>" [--gaya watercolor]    video uji (Sekar → Bayu → Nadia → render), tanpa unggah
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import time
from pathlib import Path

import konfigurasi as konf
import produksi as p
from tts import make_narration

dc, log, say, working, done, ask, field, pesan = p.dc, p.log, p.say, p.working, p.done, p.ask, p.field, p.pesan
TEAM, OUT = p.TEAM, p.OUTPUT
SKILL = TEAM / "nadia/.claude/skills/animation-studio"
STUDIO_DIR = TEAM / "nadia/catatan/studio"
CHROME = next((str(x) for x in (p.REMOTION / "node_modules/.remotion/chrome-headless-shell").rglob("chrome-headless-shell*")
               if x.is_file() and x.name in ("chrome-headless-shell", "chrome-headless-shell.exe")), None)
GAYA = ("paper", "flat", "pixel", "chalk", "neon", "watercolor")
# film.js berjalan di Chrome; song.js & score.js di Node server → hanya boleh memakai engine & score
TERLARANG = re.compile(r"child_process|require\(\s*['\"](?:fs|net|http|https|os|dgram|tls|vm|worker_threads|cluster)['\"]|"
                       r"process\.(?:exit|kill|binding|chdir)|process\.env\.(?!STEMS\b|DRIVE\b|LUFS\b)|process\.env\[|"
                       r"\beval\s*\(|new\s+Function|\bfetch\s*\(|XMLHttpRequest|WebSocket|"
                       r"import\s*\(|localStorage|document\.cookie|\.\./\.\.")
REQ_BOLEH = re.compile(r"^\./(?:engine/[\w/.-]+|score)(?:\.js)?$")


def periksa_kode(proj: Path) -> list[str]:
    err = []
    for nama in ("score.js", "film.js", "song.js"):
        f = proj / nama
        if not f.is_file():
            err.append(f"{nama} belum ada")
            continue
        kode = f.read_text(encoding="utf-8")
        bad = sorted({m.group(0) for m in TERLARANG.finditer(kode)})
        if bad:
            err.append(f"{nama}: kode terlarang {', '.join(bad)}")
        for m in re.finditer(r"require\(\s*['\"]([^'\"]+)['\"]\s*\)", kode):
            if m.group(1) != "path" and not REQ_BOLEH.match(m.group(1)):
                err.append(f"{nama}: require('{m.group(1)}') tidak diizinkan (hanya ./engine/…, ./score, path)")
    return err


def voice_json(words: list[dict], sentences: list[dict]) -> dict:
    """Narasi kita → format out/voice.json engine (Subs.fromVoice & Subs.mouth)."""
    lines = []
    for i, s in enumerate(sentences):
        ws = [{"w": w["text"], "t": w["start"], "end": w["end"]} for w in words if w.get("sentence") == i]
        lines.append({"t": s["start"], "end": s["end"], "text": " ".join(w["w"] for w in ws), "who": "narator", "words": ws})
    fps = 30
    n = int((sentences[-1]["end"] + 1) * fps) if sentences else 0
    buka = [0.0] * n
    for w in words:  # mulut terbuka-tutup selama kata diucapkan (cukup untuk narator/tokoh bercerita)
        for f in range(int(w["start"] * fps), min(n, int(w["end"] * fps))):
            buka[f] = 0.75 if (f % 4) < 2 else 0.25
    return {"engine": "kantor-ai", "lines": lines, "mouth": {"fps": fps, "open": buka, "wide": [0.4 if x else 0 for x in buka]}}


def pasang_kit(proj: Path) -> list[str]:
    """Pustaka gaya (skill/kit/*.js, mis. konon.js = pemeran, latar, properti, kamera Konon) → <proj>/kit/, dimuat di
    index.html setelah engine (boot.js) dan sebelum film.js. Pasif: hanya mendefinisikan global (mis. `Konon`)."""
    src = SKILL / "kit"
    js = sorted(src.glob("*.js")) if src.is_dir() else []
    if not js:
        return []
    shutil.copytree(src, proj / "kit", dirs_exist_ok=True)
    pustaka = SKILL.parents[2] / "catatan" / "pustaka-panggung"   # panggung buatan Nadia (tumbuh tiap produksi)
    for f in sorted(pustaka.glob("pg-*.js")) if pustaka.is_dir() else []:
        shutil.copy(f, proj / "kit" / f.name)
        js.append(proj / "kit" / f.name)
    js = sorted(js, key=lambda f: f.name)
    idx = proj / "index.html"
    html = idx.read_text(encoding="utf-8")
    tags = "".join(f'<script src="kit/{f.name}"></script>\n' for f in js if f'kit/{f.name}' not in html)
    if (proj / "khusus.js").is_file() and 'src="khusus.js"' not in html:   # benda/panggung khusus cerita (mode panggung)
        tags += '<script src="khusus.js"></script>\n'
    if tags:
        html = re.sub(r'(<script src="film\.js"></script>)', lambda m: tags + m.group(1), html, count=1) \
            if 'src="film.js"' in html else html.replace("</body>", tags + "</body>")
        idx.write_text(html, encoding="utf-8")
    return [f.name for f in js]


# ───────────── gaya 2.5D (Bos 2026-12-09): latar & benda 3D (Sculta → glTF → Three.js), tokoh stickman 2D ─────────────
FORMA = Path(os.environ.get("KANTOR_FORMA") or konf.DATA / "kantor-tools/3d/bin/forma")   # biner Sculta (wrong-nebula/sculta, GPL-3)
_IMPORTMAP = '<script type="importmap">{"imports": {"three": "./lib3d/three.module.js", "three/addons/": "./lib3d/addons/"}}</script>'


def pasang_3d(proj: Path) -> None:
    """Proyek film → mode 2.5D: Three.js (lib3d/) dimuat skrip modul pipeline, film memakai `await Tiga3D` lewat kit/dua5d.js;
    Chrome render memakai WebGL perangkat lunak (SwiftShader) — hanya di proyek ini, mesin render 2D tidak berubah."""
    shutil.copytree(SKILL / "lib3d", proj / "lib3d", dirs_exist_ok=True)
    (proj / "model").mkdir(exist_ok=True)
    idx = proj / "index.html"
    html = idx.read_text(encoding="utf-8")
    if "importmap" not in html:
        html = html.replace("<head>", "<head>\n" + _IMPORTMAP, 1)
    if "lib3d/muat3d.js" not in html:
        tag = '<script src="lib3d/siap3d.js"></script>\n<script type="module" src="lib3d/muat3d.js"></script>\n'
        html = html.replace('<script src="film.js"></script>', tag + '<script src="film.js"></script>', 1) \
            if 'src="film.js"' in html else html.replace("</body>", tag + "</body>")
    idx.write_text(html, encoding="utf-8")
    r = proj / "engine/render.js"
    js = r.read_text(encoding="utf-8")
    if "'--disable-gpu'" in js:
        r.write_text(js.replace("'--disable-gpu'", "'--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'"),
                     encoding="utf-8")


def kompilasi_model(proj: Path) -> str:
    """model/*.forma tulisan Nadia → model/*.glb (Sculta, tanpa akses berkas). Kembalikan galat ('' bila semua berhasil)."""
    galat = []
    if not FORMA.is_file():
        return "mesin model 3D (Sculta) belum terpasang di server"
    for f in sorted((proj / "model").glob("*.forma")):
        keluar = f.with_suffix(".glb")
        if keluar.is_file() and keluar.stat().st_mtime >= f.stat().st_mtime:
            continue
        r = subprocess.run([str(FORMA), "eval", "--scene", "--no-strict", "--no-fs", "--out", str(keluar), str(f)],
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120, cwd=proj)
        if r.returncode != 0 or not keluar.is_file():
            galat.append(f"model/{f.name}: {(r.stderr or r.stdout)[-900:]}")
    return "\n".join(galat)


def siapkan(slug: str, audio: dict) -> Path:
    proj = STUDIO_DIR / slug
    if proj.exists():
        shutil.rmtree(proj)
    proj.parent.mkdir(parents=True, exist_ok=True)
    r = subprocess.run(["node", str(SKILL / "scripts/new-project.js"), str(proj), "--format", "9:16"], capture_output=True,
                       text=True, encoding="utf-8", errors="replace", timeout=120, env=dict(os.environ, CHROME_PATH=CHROME or ""))
    if not (proj / "score.js").is_file():  # kode keluar ≠0 juga saat cek awal gagal; yang penting proyeknya jadi
        raise p.StageError("gagal menyiapkan proyek film: " + (r.stderr or r.stdout)[-400:])
    pasang_kit(proj)
    (proj / "assets").mkdir(exist_ok=True)
    (proj / "out").mkdir(exist_ok=True)
    shutil.copy(audio["wav"], proj / "assets/narasi.wav")
    (proj / "out/voice.json").write_text(json.dumps(voice_json(audio["words"], audio["sentences"]), ensure_ascii=False), encoding="utf-8")
    return proj


def chrome_pembungkus() -> str:
    """Ubuntu 24.04 memblokir sandbox Chrome (AppArmor userns) → jalankan seperti Remotion: --no-sandbox.
    Aman di sini: Chrome hanya membuka halaman lokal 127.0.0.1 berisi kode film yang sudah lolos periksa_kode()."""
    import sistem
    return sistem.chrome_render(CHROME, OUT)


def node(proj: Path, *args: str, timeout: int = 3600) -> subprocess.CompletedProcess:
    env = dict(os.environ, CHROME_PATH=chrome_pembungkus() if CHROME else "")
    return subprocess.run(["node", *args], cwd=proj, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout, env=env)


def render(proj: Path) -> tuple[Path | None, str]:
    """song → video → mux. Kembalikan (mp4, log galat)."""
    for langkah in (["song.js"], ["engine/render.js", "board"], ["engine/render.js", "video", "2"], ["engine/render.js", "mux"]):
        r = node(proj, *langkah)
        if r.returncode != 0:
            return None, f"`node {' '.join(langkah)}` gagal:\n{(r.stderr or r.stdout)[-2500:]}"
        log(f"   ✓ node {' '.join(langkah)}")
    mp4 = proj / "out" / f"{proj.name}.mp4"
    return (mp4 if mp4.is_file() else None), ("" if mp4.is_file() else "mux selesai tapi file video tidak ditemukan")


def tugas_nadia(proj: Path, sb: dict, audio: dict, gaya: str, galat: str = "") -> str:
    adegan = []
    for s in sb["scenes"]:
        a = audio["sentences"][s["kalimat"][0] - 1]["start"]
        b = audio["sentences"][s["kalimat"][-1] - 1]["end"]
        adegan.append({"id": s["id"], "mulai": round(a, 2), "selesai": round(b, 2), "latar": s.get("latar"), "aksi": s.get("aksi"),
                       "suasana": s.get("suasana"), "caption": s.get("caption")})
    rel = f"catatan/studio/{proj.name}"
    return ask("nadia", f"""TUGAS PRODUKSI — ANIMATION STUDIO ({'PERBAIKAN' if galat else 'film baru'})
Pakai skill `animation-studio` (baca SKILL.md + references/visual-style.md, storytelling.md, engine-api.md, custom-characters.md).
Proyek film SUDAH disiapkan pipeline di `{rel}/` (engine sudah ada — JANGAN ubah folder engine/). Kamu tidak punya terminal:
cukup tulis/ubah `{rel}/score.js`, `{rel}/film.js`, `{rel}/song.js`; pipeline yang menjalankan `node song.js`, `render.js board/video/mux`.
Judul: {sb['judul']} · gaya visual: **{gaya}** (set `STYLE = '{gaya}'` di score.js) · format **9:16** (FORMAT = '9:16')
· durasi = {round(audio['report']['durasi_dtk'] + 1.5, 2)} dtk.
NARASI SUDAH JADI (jangan pakai Voice.speak): `assets/narasi.wav` mulai detik 0. Subtitle per kata: `Studio.loadJSON('out/voice.json')`
lalu `Subs.fromVoice(...)` dan `Subs.draw(...)` (gaya 'pop', di area aman bawah). Untuk tokoh yang bercerita boleh `Subs.mouth`.
Adegan & waktunya (detik, dari narasi — potongan gambar harus pas):
{json.dumps(adegan, ensure_ascii=False, indent=1)}
Naskah: {json.dumps(sb['naskah'], ensure_ascii=False)}
song.js: musik latar lembut sesuai suasana "{sb.get('musik', 'misterius')}" (Genre/instrumen dari music-cookbook), muat narasi dengan
`MIX.loadAudio(path.join(__dirname, 'assets/narasi.wav'), {{ at: 0 }})`, `MIX.duck` musik di bawah suara, efek suara engine pada momen
penting, master `{{ lufs: -14 }}`, tulis out/music.wav. HANYA require './engine/…', './score', dan 'path'.
film.js: gambar tiap adegan sesuai latar/aksi, tokoh konsisten, gerak hidup (bukan diam), teks di area aman.
{('GALAT DARI PIPELINE YANG HARUS DIPERBAIKI:' + chr(10) + galat) if galat else ''}
Baris terakhir persis:
FILM: {rel} | ADEGAN: <jumlah> | CATATAN: <ringkas>""", [SKILL])


def produksi_studio(slug: str, sb: dict, audio: dict, gaya: str) -> Path:
    if not CHROME:
        raise p.StageError("Chrome headless (bawaan Remotion) tidak ditemukan")
    proj = siapkan(slug, audio)
    working("nadia", f"Menggambar film {gaya} (Animation Studio)")
    reply, galat = tugas_nadia(proj, sb, audio, gaya), ""
    for putaran in range(3):
        err = periksa_kode(proj)
        mp4, galat = (None, "Pemeriksaan keamanan kode: " + "; ".join(err)) if err else render(proj)
        if mp4:
            break
        log(f"   putaran {putaran + 1}: {galat[:300]}")
        if putaran == 2:
            raise p.StageError("film studio gagal dirender: " + galat[:300])
        reply = tugas_nadia(proj, sb, audio, gaya, galat)
    out = OUT / slug
    out.mkdir(exist_ok=True)
    shutil.copy(mp4, out / "video.mp4")
    board = proj / "out/board.png"
    fdir = TEAM / "nadia/catatan/render" / slug
    fdir.mkdir(parents=True, exist_ok=True)
    if board.is_file():
        shutil.copy(board, fdir / "board.png")
    info = p.ffprobe(out / "video.mp4")
    dur = float(info["format"]["duration"])
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{dur * 0.3:.2f}", "-i", str(out / "video.mp4"),
                    "-frames:v", "1", "-vf", "scale=540:-1", "-q:v", "3", str(fdir / "adegan-1.jpg")], check=True)
    dc.result("nadia", f"🎬 Film {gaya}: {sb['judul']}", "ok", f"Animation Studio · {field(reply, 'CATATAN') or '-'}",
              [("Durasi", f"{dur:.1f} dtk")], [out / "video.mp4"] + ([fdir / "board.png"] if board.is_file() else []))
    done("nadia", f"Film {gaya} selesai — {dur:.1f} dtk")
    return out / "video.mp4"


def uji(judul: str, gaya: str) -> int:
    slug = f"{p.TODAY}-uji-studio-{re.sub(r'[^a-z0-9]+', '-', judul.lower()).strip('-')[:40]}"
    out = OUT / slug
    out.mkdir(exist_ok=True)
    (out / "run.json").write_text(json.dumps({"label": "Uji studio", "topik": judul, "fmt": "studio"}, ensure_ascii=False), encoding="utf-8")
    sb_path = TEAM / "sekar/catatan/naskah" / f"{slug}.storyboard.json"
    t0 = time.time()
    say("raka", f"Tim, uji coba mesin animasi baru (Animation Studio, gaya {gaya}) untuk calon channel legenda: \"{judul}\".")
    if sb_path.is_file() and (out / "narasi.wav").is_file() and (out / "words.json").is_file():  # ulang uji: pakai yang sudah jadi
        sb = p.load_json(sb_path)
        w = p.load_json(out / "words.json")
        audio = {"wav": out / "narasi.wav", "words": w["words"], "sentences": w["sentences"],
                 "report": p.load_json(out / "audio-report.json")}
        log("   naskah & narasi sudah ada — langsung ke Nadia")
        video = produksi_studio(slug, sb, audio, gaya)
        log(f"SELESAI uji studio → {video}")
        return 0
    working("sekar", "Menulis naskah legenda")
    reply = ask("sekar", f"""TUGAS UJI — channel calon legenda (legenda & dongeng dunia, animasi cat air, penonton umum)
Tulis kisah legenda "{judul}" untuk Shorts 40–50 detik (±95–115 kata), gaya pendongeng hangat dan sedikit misterius, buka dengan hook
hal aneh/pertanyaan yang memancing penasaran (BUKAN "Konon…"), tutup dengan makna/kalimat yang membekas. Ini CERITA RAKYAT: sampaikan sebagai legenda
("konon", "menurut cerita"), sebut asal daerahnya, tanpa klaim sejarah. Skill `teknik-cerita` + `gaya-bahasa-lisan`.
Tulis `catatan/naskah/{slug}.storyboard.json`: {{"judul","naskah":[kalimat],"scenes":[{{"id":"a1","kalimat":[1,2],"latar","aksi","suasana","caption"(opsional)}}],
"musik":"misterius|sedih|tenang|heroik","deskripsi","tags":[...]}} — 6–8 adegan, kalimat berurutan mencakup semua kalimat tepat sekali.
Baris terakhir persis:
NASKAH: catatan/naskah/{slug}.storyboard.json""")
    sb = p.load_json(sb_path)
    say("sekar", pesan(reply, f"Bayu, naskah legenda \"{sb['judul']}\" sudah siap."))
    done("sekar", f"Naskah {len(sb['naskah'])} kalimat")
    working("bayu", "Narasi Gemini + timestamp kata")
    audio = make_narration(sb["naskah"], TEAM / "bayu", out, "default", dur_range=(35, 60))
    done("bayu", f"Narasi {audio['report']['durasi_dtk']} dtk")
    video = produksi_studio(slug, sb, audio, gaya)
    say("raka", f"Uji Animation Studio selesai dalam {(time.time() - t0) / 60:.1f} menit — \"{sb['judul']}\" ({gaya}). "
                f"Hasilnya di {dc.mention('nadia')} (uji coba, tidak diunggah).")
    log(f"SELESAI uji studio → {video}")
    return 0


def adaptasi_studio(induk: str, slug: str, sb: dict, audio: dict) -> Path:
    """Versi bahasa lain dari film studio: proyek induk disalin, narasi & voice.json diganti, Nadia menyesuaikan
    waktu adegan + teks di layar, lalu dirender ulang (gambar & musik tetap)."""
    src, proj = STUDIO_DIR / induk, STUDIO_DIR / slug
    if proj.exists():
        shutil.rmtree(proj)
    shutil.copytree(src, proj, ignore=shutil.ignore_patterns("*.mp4", "frames*", "clip_*", "*.png"))
    shutil.copy(audio["wav"], proj / "assets/narasi.wav")
    (proj / "out/voice.json").write_text(json.dumps(voice_json(audio["words"], audio["sentences"]), ensure_ascii=False), encoding="utf-8")
    adegan = [{"id": s["id"], "mulai": round(audio["sentences"][s["kalimat"][0] - 1]["start"], 2),
               "selesai": round(audio["sentences"][s["kalimat"][-1] - 1]["end"], 2), "caption": s.get("caption")} for s in sb["scenes"]]
    rel = f"catatan/studio/{slug}"
    galat = ""
    working("nadia", f"Menyesuaikan film ke versi {sb.get('bahasa', 'en').upper()}")
    for putaran in range(3):
        reply = ask("nadia", f"""TUGAS PRODUKSI — VERSI BAHASA LAIN (skill `animation-studio`)
Film `{rel}/` adalah salinan film induk `catatan/studio/{induk}/` yang sudah jadi. Narasinya SUDAH DIGANTI ke bahasa
{sb.get('bahasa', 'en')} (`assets/narasi.wav`, `out/voice.json` — subtitle otomatis ikut). Gambar & musik TETAP; ubah seperlunya saja:
1. score.js: DURATION = {round(audio['report']['durasi_dtk'] + 1.5, 2)} dtk dan waktu tiap adegan/section mengikuti narasi baru:
{json.dumps(adegan, ensure_ascii=False, indent=1)}
2. film.js: semua teks di layar (judul, caption, papan, label) diterjemahkan ke bahasa itu; tidak boleh ada teks Indonesia tersisa.
3. song.js: pastikan panjang musik mengikuti DURATION baru (biasanya otomatis dari score).
Naskah baru: {json.dumps(sb['naskah'], ensure_ascii=False)}
HANYA ubah file di `{rel}/` (jangan sentuh engine/). {('GALAT DARI PIPELINE:' + chr(10) + galat) if galat else ''}
Baris terakhir persis:
FILM: {rel} | CATATAN: <ringkas apa yang diubah>""", [SKILL])
        err = periksa_kode(proj)
        mp4, galat = (None, "Pemeriksaan keamanan kode: " + "; ".join(err)) if err else render(proj)
        if mp4:
            break
        log(f"   putaran {putaran + 1}: {galat[:300]}")
    else:
        raise p.StageError("film versi bahasa lain gagal dirender: " + galat[:300])
    out = OUT / slug
    out.mkdir(exist_ok=True)
    shutil.copy(mp4, out / "video.mp4")
    fdir = TEAM / "nadia/catatan/render" / slug
    fdir.mkdir(parents=True, exist_ok=True)
    dur = float(p.ffprobe(out / "video.mp4")["format"]["duration"])
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{dur * 0.3:.2f}", "-i", str(out / "video.mp4"),
                    "-frames:v", "1", "-vf", "scale=540:-1", "-q:v", "3", str(fdir / "adegan-1.jpg")], check=True)
    dc.result("nadia", f"🎬 Film {sb.get('bahasa', 'en').upper()}: {sb['judul']}", "ok", field(reply, "CATATAN") or "-",
              [("Durasi", f"{dur:.1f} dtk")], [out / "video.mp4"])
    done("nadia", f"Versi {sb.get('bahasa', 'en')} selesai — {dur:.1f} dtk")
    return out / "video.mp4"


def tayangkan_uji(slug: str, sb: dict, kanal_id: str, bahasa: str, catatan_kaki: str) -> dict:
    """Uji coba atas perintah Bos: langsung PUBLIK di channel itu (tanpa tombol ✅)."""
    import datetime as dt
    import publish
    out = OUT / slug
    tags = sb.get("tags") or []
    pub = {"judul": sb["judul"][:100], "deskripsi": (sb.get("deskripsi", "").strip() + "\n\n" + catatan_kaki).strip(),
           "tags": tags if isinstance(tags, list) else [t.strip() for t in str(tags).split(",")],
           "kategori": "1", "bahasa": bahasa, "privacy": "public", "made_for_kids": False, "contains_synthetic_media": False,
           "publish_at": dt.datetime.now(konf.ZONA).isoformat(timespec="seconds"),  # ≤30 mnt → langsung publik
           "kanal": kanal_id, "catatan": "uji coba — dipublikasikan langsung atas perintah Bos"}
    (out / "publikasi.json").write_text(json.dumps(pub, ensure_ascii=False, indent=1), encoding="utf-8")
    meta = p.load_json(out / "run.json") if (out / "run.json").is_file() else {}
    (out / "run.json").write_text(json.dumps(dict(meta, kanal=kanal_id, bahasa=bahasa), ensure_ascii=False), encoding="utf-8")
    (out / "keputusan.json").write_text(json.dumps({"keputusan": "setuju", "lewat": "uji coba (perintah Bos: langsung publish)"}), encoding="utf-8")
    working("yoga", f"Mengunggah uji coba ke YouTube ({bahasa})")
    res = publish.publish_slug(slug, log)
    done("yoga", f"Terunggah: {res.get('url')} ({res.get('status')})")
    return res


def uji_pasangan(judul: str, gaya: str, kanal_id: str, kanal_en: str) -> int:
    import kanal
    import turunan as tu
    slug = f"{p.TODAY}-uji-studio-{re.sub(r'[^a-z0-9]+', '-', judul.lower()).strip('-')[:40]}"
    kid, ken = kanal.cari(kanal_id), kanal.cari(kanal_en)
    prof_id, prof_en = kanal.baca(kid), kanal.baca(ken)
    if not (OUT / slug / "video.mp4").is_file():
        uji(judul, gaya)
    sb = p.load_json(TEAM / "sekar/catatan/naskah" / f"{slug}.storyboard.json")
    r1 = tayangkan_uji(slug, sb, kid, "id", f"🌍 English version: {prof_en['nama']}\n🎬 Dibuat dengan bantuan AI, diawasi manusia.")
    say("yoga", f"Bos, uji coba {prof_id['nama']} sudah tayang: {r1.get('url')} ({r1.get('status')}) 🎉")
    # versi Inggris: Sekar adaptasi → Bayu narasi EN → Nadia sesuaikan film yang sama → tayang
    slug_en = f"{slug}-{prof_en['bahasa']}"
    out_en = OUT / slug_en
    out_en.mkdir(exist_ok=True)
    (out_en / "run.json").write_text(json.dumps({"label": "Uji studio", "topik": judul, "fmt": "studio", "induk": slug}, ensure_ascii=False), encoding="utf-8")
    sb_path = TEAM / "sekar/catatan/naskah" / f"{slug}.{prof_en['bahasa']}.storyboard.json"
    sb_en = tu.naskah(slug, prof_en, sb, sb_path)
    sb_en["bahasa"] = prof_en["bahasa"]
    shutil.copy(sb_path, TEAM / "sekar/catatan/naskah" / f"{slug_en}.storyboard.json")
    working("bayu", "Narasi bahasa Inggris")
    audio = make_narration(sb_en["naskah"], TEAM / "bayu", out_en, "default", dur_range=(35, 60), bahasa=prof_en["bahasa"])
    done("bayu", f"Narasi EN {audio['report']['durasi_dtk']} dtk")
    adaptasi_studio(slug, slug_en, sb_en, audio)
    r2 = tayangkan_uji(slug_en, sb_en, ken, prof_en["bahasa"], f"🇮🇩 Indonesian version: {prof_id['nama']}\n🎬 Made with the help of AI, supervised by humans.")
    say("yoga", f"Bos, uji coba {prof_en['nama']} juga sudah tayang: {r2.get('url')} ({r2.get('status')}) 🎉")
    say("raka", f"Bos, uji coba pasangan channel baru selesai ✅\n• {prof_id['nama']}: {r1.get('url')}\n• {prof_en['nama']}: {r2.get('url')}")
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--uji")
    ap.add_argument("--uji-pasangan", dest="pasangan")
    ap.add_argument("--kanal", help="channel (nama/kode) untuk uji pasangan")
    ap.add_argument("--kanal-en", help="channel versi bahasa lain")
    ap.add_argument("--gaya", default="watercolor", choices=GAYA)
    x = ap.parse_args()
    for _ in range(36):  # produksi lain berjalan → tunggu (maks 3 jam)
        if p.acquire_lock():
            break
        time.sleep(300)
    else:
        raise SystemExit(3)
    if x.pasangan:
        if not (x.kanal and x.kanal_en):
            ap.error("--uji-pasangan butuh --kanal dan --kanal-en")
        raise SystemExit(uji_pasangan(x.pasangan, x.gaya, x.kanal, x.kanal_en))
    raise SystemExit(uji(x.uji, x.gaya))
