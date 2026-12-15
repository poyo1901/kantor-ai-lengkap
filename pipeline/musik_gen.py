"""musik_gen.py — generator musik latar sendiri (synthesizer kode, tanpa sampel/AI) → milik Kantor AI, bebas royalti.

Per suasana: tempo, tangga nada, progresi akor, dan instrumen berbeda. Instrumen: pad (aditif + chorus), pluck gitar
(Karplus-Strong), bass, piano lembut, perkusi ringan (kick/hat/shaker dari noise). Reverb & normalisasi lewat ffmpeg.
Hasil: `bayu/catatan/musik/<suasana>/gen-<suasana>-<n>.mp3` (±60 dtk, bisa diulang).

Jalankan: ~/kantor-tools/.venv/bin/python musik_gen.py [jumlah_per_suasana]
"""
from __future__ import annotations

import subprocess
import sys
import wave
from pathlib import Path

import konfigurasi as konf  # noqa: E402

import numpy as np

SR = 44100
OUT = konf.TIM / "bayu/catatan/musik"

# suasana → tempo (BPM), tonik (MIDI), mode, progresi (derajat), instrumen
MOODS = {
    "ceria":     {"bpm": 112, "root": 60, "mode": "major", "prog": [0, 4, 5, 3], "lead": "pluck", "drums": "light", "bright": 1.0},
    "tenang":    {"bpm": 76,  "root": 57, "mode": "major", "prog": [0, 5, 3, 4], "lead": "piano", "drums": "none", "bright": 0.6},
    "tegang":    {"bpm": 96,  "root": 50, "mode": "minor", "prog": [0, 0, 5, 6], "lead": "pulse", "drums": "tense", "bright": 0.5},
    "misterius": {"bpm": 70,  "root": 52, "mode": "minor", "prog": [0, 5, 2, 6], "lead": "bell", "drums": "none", "bright": 0.45},
    "sedih":     {"bpm": 68,  "root": 57, "mode": "minor", "prog": [0, 5, 2, 4], "lead": "piano", "drums": "none", "bright": 0.5},
    "heroik":    {"bpm": 104, "root": 55, "mode": "major", "prog": [0, 5, 3, 4], "lead": "brass", "drums": "march", "bright": 0.9},
}
SCALES = {"major": [0, 2, 4, 5, 7, 9, 11], "minor": [0, 2, 3, 5, 7, 8, 10]}


def hz(m: float) -> float:
    return 440.0 * 2 ** ((m - 69) / 12)


def env(n: int, a: float, d: float, s: float, r: float) -> np.ndarray:
    a_, d_, r_ = int(a * SR), int(d * SR), int(r * SR)
    sus = max(0, n - a_ - d_ - r_)
    e = np.concatenate([np.linspace(0, 1, max(1, a_)), np.linspace(1, s, max(1, d_)), np.full(sus, s), np.linspace(s, 0, max(1, r_))])
    return e[:n] if len(e) >= n else np.pad(e, (0, n - len(e)))


def chord(mode: str, root: int, degree: int) -> list[int]:
    sc = SCALES[mode]
    return [root + sc[(degree + i) % 7] + 12 * ((degree + i) // 7) for i in (0, 2, 4)]


def pad(freqs: list[float], n: int, bright: float) -> np.ndarray:
    t = np.arange(n) / SR
    out = np.zeros(n)
    for f in freqs:
        for det in (-0.6, 0.6):  # chorus
            ff = f * 2 ** (det / 1200)
            for h, amp in ((1, 1.0), (2, 0.35 * bright), (3, 0.15 * bright), (4, 0.07 * bright)):
                out += amp * np.sin(2 * np.pi * ff * h * t + det)
    return out * env(n, 0.8, 0.5, 0.8, 1.0) / (len(freqs) * 4)


def pluck(f: float, n: int, rng: np.random.Generator, decay: float = 0.996) -> np.ndarray:
    """Karplus-Strong: dawai dipetik."""
    p = max(2, int(SR / f))
    buf = rng.uniform(-1, 1, p)
    out = np.empty(n)
    for i in range(n):
        out[i] = buf[i % p]
        buf[i % p] = decay * 0.5 * (buf[i % p] + buf[(i + 1) % p])
    return out * 0.6


def tone(f: float, n: int, kind: str) -> np.ndarray:
    t = np.arange(n) / SR
    if kind == "piano":
        x = sum(a * np.sin(2 * np.pi * f * h * t) for h, a in ((1, 1), (2, 0.4), (3, 0.2), (5, 0.05)))
        return x * np.exp(-t * 3.2) * 0.5
    if kind == "bell":
        x = np.sin(2 * np.pi * f * t) + 0.5 * np.sin(2 * np.pi * f * 2.76 * t) + 0.25 * np.sin(2 * np.pi * f * 5.4 * t)
        return x * np.exp(-t * 1.8) * 0.35
    if kind == "brass":
        x = sum(a * np.sin(2 * np.pi * f * h * t) for h, a in ((1, 1), (2, 0.6), (3, 0.4), (4, 0.25), (5, 0.15)))
        return x * env(n, 0.06, 0.1, 0.7, 0.15) * 0.3
    if kind == "pulse":
        x = np.sign(np.sin(2 * np.pi * f * t)) * 0.3 + np.sin(2 * np.pi * f * t) * 0.7
        return x * env(n, 0.005, 0.08, 0.3, 0.05) * 0.35
    return np.sin(2 * np.pi * f * t) * env(n, 0.01, 0.1, 0.6, 0.1)


def drum(kind: str, n: int, rng: np.random.Generator) -> np.ndarray:
    t = np.arange(n) / SR
    if kind == "kick":
        f = 50 + 90 * np.exp(-t * 30)
        return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 9) * 0.9
    if kind == "hat":
        x = rng.uniform(-1, 1, n)
        x = np.diff(np.concatenate([[0], x]))  # tinggi
        return x * np.exp(-t * 60) * 0.15
    if kind == "shaker":
        return rng.uniform(-1, 1, n) * np.exp(-t * 25) * 0.07
    if kind == "snare":
        return (rng.uniform(-1, 1, n) * 0.5 + np.sin(2 * np.pi * 190 * t) * 0.5) * np.exp(-t * 18) * 0.35
    return np.zeros(n)


def add(buf: np.ndarray, x: np.ndarray, at: int, gain: float = 1.0) -> None:
    end = min(len(buf), at + len(x))
    if at < end:
        buf[at:end] += x[: end - at] * gain


def render(mood: str, seed: int, seconds: float = 60.0) -> np.ndarray:
    cfg = MOODS[mood]
    rng = np.random.default_rng(seed)
    beat = 60.0 / cfg["bpm"]
    bar = beat * 4
    bars = int(seconds / bar)
    n = int(bars * bar * SR)
    mix = np.zeros(n)
    sc = SCALES[cfg["mode"]]
    prog = list(cfg["prog"])
    if seed % 2:  # variasi antar lagu
        prog = prog[2:] + prog[:2]
    for b in range(bars):
        deg = prog[b % len(prog)]
        notes = chord(cfg["mode"], cfg["root"], deg)
        at = int(b * bar * SR)
        add(mix, pad([hz(m) for m in notes], int(bar * SR * 1.15), cfg["bright"]), at, 0.55)
        add(mix, tone(hz(notes[0] - 24), int(bar * SR), "sine") * 0.5, at, 0.6)  # bass
        intro = b < 2
        # melodi/arpeggio
        steps = 8 if cfg["lead"] in ("pluck", "pulse") else 4
        for s in range(steps):
            if intro and s % 2:
                continue
            if cfg["lead"] in ("piano", "bell", "brass") and rng.random() < 0.35:
                continue
            m = notes[s % 3] + 12 if cfg["lead"] != "brass" else notes[rng.integers(0, 3)] + 12
            if cfg["lead"] in ("piano", "bell") and rng.random() < 0.3:
                m = cfg["root"] + 12 + sc[int(rng.integers(0, 7))]
            pos = at + int(s * (bar / steps) * SR)
            ln = int((bar / steps) * SR * (3 if cfg["lead"] in ("piano", "bell") else 1.2))
            if cfg["lead"] == "pluck":
                add(mix, pluck(hz(m), ln, rng), pos, 0.45)
            else:
                add(mix, tone(hz(m), ln, cfg["lead"]), pos, 0.5)
        # perkusi
        if cfg["drums"] != "none" and not intro:
            for q in range(8):
                pos = at + int(q * (beat / 2) * SR)
                if cfg["drums"] == "light":
                    if q in (0, 4):
                        add(mix, drum("kick", int(0.4 * SR), rng), pos, 0.5)
                    add(mix, drum("shaker", int(0.15 * SR), rng), pos, 1.0)
                elif cfg["drums"] == "tense":
                    if q % 2 == 0:
                        add(mix, drum("kick", int(0.4 * SR), rng), pos, 0.45)
                    add(mix, drum("hat", int(0.08 * SR), rng), pos, 1.0)
                elif cfg["drums"] == "march":
                    if q in (0, 4):
                        add(mix, drum("kick", int(0.4 * SR), rng), pos, 0.6)
                    if q in (2, 6):
                        add(mix, drum("snare", int(0.3 * SR), rng), pos, 0.6)
                    add(mix, drum("hat", int(0.08 * SR), rng), pos, 0.6)
    fade = int(2 * SR)
    mix[:fade] *= np.linspace(0, 1, fade)
    mix[-fade:] *= np.linspace(1, 0, fade)
    return mix / (np.max(np.abs(mix)) + 1e-9) * 0.8


def save(x: np.ndarray, dst: Path) -> None:
    tmp = dst.with_suffix(".wav")
    with wave.open(str(tmp), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((x * 32767).astype(np.int16).tobytes())
    # stereo lebar + reverb ringan + kenyaringan musik latar (-20 LUFS; volume akhir diatur template)
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(tmp), "-af",
                    "aecho=0.8:0.7:60|120:0.25|0.15,aformat=channel_layouts=stereo,extrastereo=m=1.5,loudnorm=I=-20:TP=-2",
                    "-ar", "44100", "-b:a", "160k", str(dst)], check=True)
    tmp.unlink()


def main(per_mood: int = 2) -> None:
    for mood in MOODS:
        d = OUT / mood
        d.mkdir(parents=True, exist_ok=True)
        for i in range(1, per_mood + 1):
            dst = d / f"gen-{mood}-{i}.mp3"
            if dst.exists():
                continue
            save(render(mood, seed=hash((mood, i)) % 100000 + i), dst)
            print(f"{dst.relative_to(OUT)} OK")
    (OUT / "README.md").write_text(
        "# Pustaka Musik Latar\n\nFolder per suasana: tegang, sedih, ceria, misterius, heroik, tenang.\n"
        "- `gen-*.mp3`: dibuat generator kode `musik_gen.py` (synthesizer sendiri) — milik Kantor AI, bebas royalti.\n"
        "- Lagu lain (mis. YouTube Audio Library, lisensi bebas royalti) boleh ditambahkan Bos ke folder yang sesuai; "
        "pipeline memilih satu lagu per video secara acak-stabil.\n", encoding="utf-8")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 2)
