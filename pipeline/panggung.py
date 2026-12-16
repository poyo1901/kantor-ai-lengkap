"""panggung.py — rakit SKENARIO PANGGUNG (tulisan Nadia) + SUARA DIALOG (dialog.py) jadi video (kontrak:
docs/kontrak-panggung.md). Dua gaya, satu bentuk skenario:

  konon : Animation Studio (canvas, cat air) + kit/konon.js   → proyek di nadia/catatan/studio/<slug>/
  bulat : Remotion (SVG) + src/cartoon/bulat                   → episode src/cartoon/episodes/<slug>.tsx

Skenario (`<slug>.panggung.json`):
  {"gaya": "konon"|"bulat", "pemeran": {"lambung": "bangsawan"}, "judul": "Babak 1 · …", "musik": "misterius",
   "adegan": [{"baris": 1, "latar": "...", "kamera": {...}, "tokoh": [...], "properti": [...], "efek": [...],
               "sfx": [{"file": "kartun-pop.mp3", "t": 0.1}]}, ...]}
Folder babak (keluaran dialog.py): narasi.wav, dialog.json, voice.json, env.json.

  python panggung.py <skenario.json> <folder-babak> <slug> [--format 9:16|16:9] [--keluar video.mp4]
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
from pathlib import Path

import konfigurasi as konf

FPS = 30
FADE = 8  # transisi antaradegan di komposisi Cartoon (frame)
PIPE = Path(__file__).resolve().parent
REMOTION = PIPE / "remotion"
EPISODES = REMOTION / "src/cartoon/episodes"
BAYU = konf.TIM / "bayu/catatan"
THEME = {"bg": "#0F172A", "card": "#1E293B", "text": "#FFFFFF", "accent": "#FBBF24", "secondary": "#3B82F6", "muted": "#94A3B8"}


def _ff(*a: str) -> None:
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *a], check=True)


def _slug_aman(s: str) -> str:
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{2,80}", s):
        raise ValueError(f"slug tidak sah: {s!r} (huruf kecil, angka, tanda hubung)")
    return s


def musik_file(suasana: str) -> Path | None:
    d = BAYU / "musik" / (suasana or "misterius")
    f = sorted(d.glob("*.mp3")) if d.is_dir() else []
    return f[0] if f else None


_PUNCAK: dict[str, float] = {}


def puncak(f: Path) -> float:
    """Detik puncak keras sebuah efek suara (dipakai agar puncaknya jatuh tepat 1 bingkai setelah gambar — panduan HyperFrames)."""
    k = str(f)
    if k not in _PUNCAK:
        try:
            import numpy as np
            pcm = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", k, "-ac", "1", "-ar", "8000", "-t", "4", "-f", "s16le", "-"],
                                 capture_output=True, check=True, timeout=30).stdout
            a = np.abs(np.frombuffer(pcm, np.int16).astype(np.float32))
            _PUNCAK[k] = float(np.argmax(np.convolve(a, np.ones(80) / 80, mode="same")) / 8000) if a.size else 0.0
        except Exception:
            _PUNCAK[k] = 0.0
    return min(_PUNCAK[k], 1.0)


def mulai_kuat(f: Path) -> float:
    """Detik awal bagian musik yang sudah 'penuh' (lewati intro sepi): jendela 1 dtk pertama yang ≥ 70% keras maksimum."""
    try:
        import numpy as np
        pcm = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(f), "-ac", "1", "-ar", "8000", "-t", "60", "-f", "s16le", "-"],
                             capture_output=True, check=True, timeout=60).stdout
        a = np.frombuffer(pcm, np.int16).astype(np.float32) / 32768
        rms = [float(np.sqrt(np.mean(a[i:i + 8000] ** 2))) for i in range(0, max(1, len(a) - 8000), 4000)]
        top = max(rms) if rms else 0
        return next((i * 0.5 for i, v in enumerate(rms) if v >= 0.7 * top), 0.0) if top > 0 else 0.0
    except Exception:
        return 0.0


def campur_audio(sk: dict, babak: Path, out: Path) -> float:
    """Narasi dialog + musik latar (diturunkan saat ada suara) + efek suara per adegan → satu WAV -14 LUFS."""
    d = json.loads((babak / "dialog.json").read_text(encoding="utf-8"))
    dur = float(d["durasi"])
    sen = d["sentences"]
    inp = ["-i", str(babak / "narasi.wav")]
    flt, label = [], ["[0]"]
    m = musik_file(sk.get("musik", "misterius"))
    balik = sk.get("balik") or {}  # v3: musik berganti saat cerita berbalik {"t": detik, "musik": suasana}
    m2 = musik_file(balik.get("musik", "")) if balik.get("t") and balik.get("musik") != sk.get("musik") else None
    if m:
        inp += ["-stream_loop", "-1", "-ss", f"{mulai_kuat(m):.2f}", "-i", str(m)]
        if m2:
            tb = max(1.0, min(dur - 1.0, float(balik["t"])))
            inp += ["-stream_loop", "-1", "-i", str(m2)]
            ms = int(tb * 1000)
            flt.append(f"[1]atrim=0:{tb + 1.2:.2f},afade=t=out:st={tb:.2f}:d=1.2,apad[m1];"
                       f"[2]atrim=0:{dur - tb:.2f},afade=t=in:d=1.2,adelay={ms}|{ms}[m2];"
                       f"[m1][m2]amix=inputs=2:normalize=0,atrim=0:{dur}[musmix]")
            sumber = "[musmix]"
        else:
            sumber = "[1]"
        # panduan HyperFrames: musik di bawah suara (± −18 dB), ditekan ± 12 dB saat bicara, lepas pelan agar tidak "memompa" di jeda
        flt.append(f"{sumber}atrim=0:{dur},volume=0.2[mus];[0]asplit=2[nar][kunci];"
                   "[mus][kunci]sidechaincompress=threshold=0.02:ratio=8:attack=20:release=650:makeup=1[musd]")
        label = ["[nar]", "[musd]"]
    k = len(inp) // 2 if not m else (3 if m2 else 2)
    for i, a in enumerate(sk["adegan"]):
        s = sen[a["baris"] - 1]
        mulai = s["start"]
        akhir = sen[sk["adegan"][i + 1]["baris"] - 1]["start"] if i + 1 < len(sk["adegan"]) else dur
        for x in a.get("sfx", []):
            f = BAYU / "sfx" / Path(x["file"]).name
            if not f.is_file():
                continue
            t = max(0.0, mulai + float(x.get("t", 0)) * max(0.1, akhir - mulai) + float(x.get("geser", 0)))
            inp += ["-i", str(f)]
            ms = int(t * 1000)
            flt.append(f"[{k}]volume={float(x.get('volume', 0.6))},adelay={ms}|{ms}[s{k}]")
            label.append(f"[s{k}]")
            k += 1
    for x in (sk.get("isyarat") or [])[:80]:  # isyarat SFX dari film (waktu absolut, Bos 2026-11-22: tiap benda/gerak ada bunyi)
        f = BAYU / "sfx" / Path(x["file"]).name
        if not f.is_file():
            continue
        t = max(0.0, min(dur - 0.1, float(x.get("t", 0)) + float(x.get("geser", 0))))
        inp += ["-i", str(f)]
        ms = int(t * 1000)
        flt.append(f"[{k}]volume={float(x.get('volume', 0.45))},adelay={ms}|{ms}[s{k}]")
        label.append(f"[s{k}]")
        k += 1
    flt.append("".join(label) + f"amix=inputs={len(label)}:normalize=0:duration=first,atrim=0:{dur},"
               f"afade=t=out:st={max(0, dur - (3.0 if dur > 20 else 1.5)):.2f}:d={3.0 if dur > 20 else 1.5},loudnorm=I=-14:TP=-1.5[o]")
    _ff(*inp, "-filter_complex", ";".join(flt), "-map", "[o]", "-ar", "48000", "-ac", "2", str(out))
    return dur


# ───────────────────────── gaya BULAT (Remotion) ─────────────────────────
def rakit_bulat(sk: dict, babak: Path, slug: str, fmt: str, keluar: Path) -> Path:
    d = json.loads((babak / "dialog.json").read_text(encoding="utf-8"))
    env = json.loads((babak / "env.json").read_text())
    sen = d["sentences"]
    mulai = [0 if i == 0 else max(0, round(sen[a["baris"] - 1]["start"] * FPS) - FADE) for i, a in enumerate(sk["adegan"])]
    (EPISODES / f"{slug}-suara.ts").write_text(
        "// DIBUAT OTOMATIS oleh panggung.py — keras-pelan suara per frame & frame awal tiap adegan\n"
        f"export const ENV: number[] = {json.dumps(env)}\nexport const MULAI: number[] = {json.dumps(mulai)}\n", encoding="utf-8")
    data = [{k: v for k, v in a.items() if k not in ("baris", "sfx")} for a in sk["adegan"]]
    siapa = [sen[a["baris"] - 1]["siapa"] for a in sk["adegan"]]
    tsx = f"""/** DIBUAT OTOMATIS oleh panggung.py dari skenario panggung — gaya Kartun Bulat Penemu. Jangan diubah manual. */
import React from 'react'
import {{ AbsoluteFill }} from 'remotion'
import {{ Adegan, mulutDariEnv, type Skenario }} from '../bulat'
import {{ ENV, MULAI }} from './{slug}-suara'

const S = {json.dumps(data, ensure_ascii=False)} as unknown as Skenario[]
const SIAPA: string[] = {json.dumps(siapa)}

export const SCENES: Record<string, React.FC<{{ dur: number }}>> = Object.fromEntries(
  S.map((data, i) => [`b${{i + 1}}`, ({{ dur }}: {{ dur: number }}) =>
    <AbsoluteFill><Adegan data={{data}} dur={{dur}} siapa={{SIAPA[i]}} mulut={{mulutDariEnv(ENV, MULAI[i])}} /></AbsoluteFill>]),
)
"""
    (EPISODES / f"{slug}.tsx").write_text(tsx, encoding="utf-8")
    import produksi
    produksi.write_episode_index()
    pub = keluar.parent / f"{slug}-public"
    pub.mkdir(parents=True, exist_ok=True)
    dur = campur_audio(sk, babak, pub / "suara.wav")
    props = {"episode": slug, "scenes": [{"id": f"b{i + 1}", "kalimat": [a["baris"]]} for i, a in enumerate(sk["adegan"])],
             "words": d["words"], "sentences": sen, "audio": "suara.wav", "durationSec": round(dur, 2), "theme": THEME}
    pj = keluar.parent / f"{slug}-props.json"
    pj.write_text(json.dumps(props, ensure_ascii=False), encoding="utf-8")
    komposisi = "CartoonLebar" if fmt == "16:9" else "Cartoon"
    subprocess.run([konf.NPX, "remotion", "render", "src/index.ts", komposisi, str(keluar), "--props", str(pj), "--concurrency", "2",
                    "--crf", "20", "--public-dir", str(pub), "--log", "error"], cwd=REMOTION, check=True, timeout=60 * 60)
    return keluar


# ───────────────────────── gaya KONON (Animation Studio) ─────────────────────────
FILM_KONON = """// DIBUAT OTOMATIS oleh panggung.py dari skenario panggung — gaya Konon (kit/konon.js). Jangan diubah manual.
(function () {
  const K = globalThis.Konon, Studio = globalThis.Studio;
  const PEMERAN = __PEMERAN__;
  const SKENARIO = __SKENARIO__;
  let P = null;
  Studio.film({
    async init() {
      const VO = await Studio.loadJSON('out/voice.json');
      K.suara(VO); K.siapkanSubtitle(VO, PEMERAN);
      P = K.panggung(SKENARIO, { VO, pemeran: PEMERAN, judul: __JUDUL__ });
    },
    draw(ctx, t) { if (P) P.draw(ctx, t); },
    post: { paper: 0.95, vignette: 0.3, grain: 0.03 },
    fadeOut: 0.6,
  });
})();
"""
SCORE_KONON = """// DIBUAT OTOMATIS oleh panggung.py — cat air, 9:16 (render 16:9 dengan --format 16:9)
(function () {
  const node = typeof require !== 'undefined';
  const U = node ? require('./engine/util') : globalThis.U;
  const FPS = 30, STYLE = 'watercolor';
  const FORMAT = U.pickFormat('9:16');
  const [W, H] = U.formatSize(FORMAT);
  const SAFE = U.safeArea(W, H), WIDE = W / H > 1.2;
  const DURATION = __DURASI__;
  const SCORE = { FPS, STYLE, FORMAT, W, H, SAFE, WIDE, DURATION, markers: {} };
  if (node) module.exports = SCORE; else globalThis.SCORE = SCORE;
})();
"""
SONG_KONON = """// DIBUAT OTOMATIS oleh panggung.py — suara sudah dicampur (dialog + musik + efek), cukup diteruskan ke out/music.wav
const path = require('path');
const MIX = require('./engine/audio/mix');
const { DURATION } = require('./score');
const suara = MIX.loadAudio(path.join(__dirname, 'assets', 'suara.wav'), { length: DURATION });
MIX.writeWav(path.join(__dirname, 'out', 'music.wav'), suara);
console.log('wrote out/music.wav');
"""


def rakit_konon(sk: dict, babak: Path, slug: str, fmt: str, keluar: Path) -> Path:
    import studio
    proj = studio.STUDIO_DIR / slug
    if proj.exists():
        shutil.rmtree(proj)
    r = subprocess.run(["node", str(studio.SKILL / "scripts/new-project.js"), str(proj), "--format", "9:16"],
                       capture_output=True, text=True, timeout=120)
    if not (proj / "score.js").is_file():
        raise RuntimeError("gagal menyiapkan proyek: " + (r.stderr or r.stdout)[-400:])
    studio.pasang_kit(proj)
    (proj / "assets").mkdir(exist_ok=True)
    (proj / "out").mkdir(exist_ok=True)
    dur = campur_audio(sk, babak, proj / "assets/suara.wav") + 0.4
    shutil.copy(babak / "voice.json", proj / "out/voice.json")
    adegan = [{k: v for k, v in a.items() if k != "sfx"} for a in sk["adegan"]]
    judul = [{"t": 0.5, "end": 5.0, "text": sk["judul"]}] if sk.get("judul") else []
    (proj / "film.js").write_text(FILM_KONON.replace("__PEMERAN__", json.dumps(sk.get("pemeran", {}), ensure_ascii=False))
                                  .replace("__SKENARIO__", json.dumps(adegan, ensure_ascii=False))
                                  .replace("__JUDUL__", json.dumps(judul, ensure_ascii=False)), encoding="utf-8")
    (proj / "score.js").write_text(SCORE_KONON.replace("__DURASI__", f"{dur:.2f}"), encoding="utf-8")
    (proj / "song.js").write_text(SONG_KONON, encoding="utf-8")
    galat = studio.periksa_kode(proj)
    if galat:
        raise RuntimeError("; ".join(galat))
    fmt_arg = ["--format", "16:9"] if fmt == "16:9" else []
    for langkah in (["song.js"], ["engine/render.js", "video", "2", *fmt_arg], ["engine/render.js", "mux", *fmt_arg]):
        q = studio.node(proj, *langkah)
        if q.returncode != 0:
            raise RuntimeError(f"`node {' '.join(langkah)}` gagal: {(q.stderr or q.stdout)[-1200:]}")
    mp4 = max((proj / "out").glob("*.mp4"), key=lambda f: f.stat().st_mtime)
    keluar.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(mp4, keluar)
    return keluar


def rakit(sk_path: Path, babak: Path, slug: str, fmt: str = "9:16", keluar: Path | None = None) -> Path:
    sk = json.loads(sk_path.read_text(encoding="utf-8"))
    slug = _slug_aman(slug)
    keluar = keluar or babak / f"{slug}-{fmt.replace(':', 'x')}.mp4"
    gaya = sk.get("gaya", "konon")
    if gaya == "bulat":
        return rakit_bulat(sk, babak, slug, fmt, keluar)
    if gaya == "konon":
        return rakit_konon(sk, babak, slug, fmt, keluar)
    raise ValueError(f"gaya tidak dikenal: {gaya}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("skenario")
    ap.add_argument("babak")
    ap.add_argument("slug")
    ap.add_argument("--format", default="9:16", choices=["9:16", "16:9"])
    ap.add_argument("--keluar")
    a = ap.parse_args()
    print(rakit(Path(a.skenario), Path(a.babak), a.slug, a.format, Path(a.keluar) if a.keluar else None))


if __name__ == "__main__":
    main()
