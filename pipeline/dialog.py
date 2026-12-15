"""dialog.py — suara TEATER: narator + tokoh, tiap tokoh bersuara sendiri (kontrak: docs/kontrak-panggung.md bagian 2).

Hemat kuota: semua baris SATU tokoh dibacakan dalam SATU panggilan Gemini (bukan per baris), lalu dipotong per baris
memakai timestamp kata faster-whisper. Gemini sering ikut membacakan arahan gaya di depan teks → bagian sebelum kata
pertama naskah dibuang. Gemini gagal/kuota habis → model cadangan Gemini → Edge TTS (gratis, per baris).

Keluaran per babak (folder `out`): narasi.wav (-14 LUFS), dialog.json (words/sentences + `siapa`), voice.json (format
Animation Studio: lines/who/words untuk Subs.mouth), env.json (keras-pelan per frame 30 fps untuk Remotion).

  python dialog.py <naskah.dialog.json> <folder-keluaran> [--mesin gemini|edge] [--babak 1]
"""
from __future__ import annotations

import argparse
import asyncio
import json
import subprocess
from pathlib import Path

import tts

FPS = 30
MODEL_GEMINI = ["gemini-3.8-flash-tts", "gemini-2.5-flash-preview-tts", "gemini-3.1-flash-tts-preview", "gemini-3.8-flash-lite-tts"]
SUARA = {  # bawaan bila naskah tidak menyebut suara: (Gemini, Edge)
    "id": {"narator": ("Achird", "id-ID-ArdiNeural"), "pria": ("Orus", "id-ID-ArdiNeural"),
           "wanita": ("Kore", "id-ID-GadisNeural"), "anak": ("Achernar", "id-ID-GadisNeural")},
    "en": {"narator": ("Achird", "en-US-AndrewMultilingualNeural"), "pria": ("Orus", "en-US-GuyNeural"),
           "wanita": ("Kore", "en-US-JennyNeural"), "anak": ("Achernar", "en-US-AnaNeural")},
}
# Bos 2026-11-22 (acuan Short viral): bicara rapat & cepat, langsung mulai di detik 0, tidak membosankan
# Bos 2026-11-22 siang: 3,1 kata/dtk terlalu cepat → turunkan sedikit (target ± 2,5): semangat & jelas, tetap tidak lambat
JEDA = 0.18          # jeda antarbaris (detik)
JEDA_NARATOR = 0.22  # jeda sesudah narator
JEDA_GANTI = 0.42    # Bos 2026-11-24: jeda sedikit saat giliran pindah narator ↔ tokoh (suara tidak terasa terpotong)
HENING = 0.35        # jeda dramatis sebelum baris bertanda "hening"
TEMPO = 1.0          # tanpa percepatan buatan (sebelumnya 1.12)
EDGE_NARASI = False  # Bos 2026-11-22: narasi Gemini saja (Edge hanya bila mesin='edge' dipilih eksplisit)


def _ffmpeg(*args: str) -> None:
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *args], check=True)


def durasi(f: Path) -> float:
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(f)],
                                capture_output=True, text=True).stdout.strip())


def _suara(pemeran: dict, siapa: str, bahasa: str) -> tuple[str, str]:
    p = pemeran.get(siapa, {})
    jenis = p.get("jenis") or ("narator" if siapa == "narator" else "pria")
    g, e = SUARA[bahasa].get(jenis, SUARA[bahasa]["pria"])
    return p.get("suara") or g, p.get("suara_edge") or e


# Nada per kalimat (v3, keputusan Bos 2026-11-21: gaya bicara tidak monoton). Baris dengan nada sama dari tokoh yang sama
# dibacakan dalam satu panggilan; maksimal 4 nada → paling banyak 4 panggilan per tokoh.
NADA = {
    "cepat": ("bersemangat dan penasaran seperti kreator Shorts yang membuka rahasia, tiap kata tetap jelas", "energetic and curious like a Shorts creator revealing a secret, every word still clear"),
    "santai": ("lancar dan bersemangat seperti bercerita seru ke teman, tidak lambat", "lively and fluent like telling a friend an exciting story, never slow"),
    "pelan": ("pelan dan tegas, memberi penekanan pada fakta yang mengejutkan", "slow and firm, emphasising a surprising fact"),
    "tegang": ("tegang dan sedikit berbisik", "tense, slightly hushed"),
}


def nada_baris(b: dict) -> str:
    n = (b.get("nada") or "").strip().lower()
    return n if n in NADA else ""


def _arahan(pemeran: dict, siapa: str, bahasa: str, nada: str = "") -> str:
    gaya = pemeran.get(siapa, {}).get("gaya") or ("pencerita Shorts yang energik, lantang, ekspresif dan sedikit misterius" if siapa == "narator" else "natural dan ekspresif")
    if nada:
        gaya += ", " + NADA[nada][1 if bahasa == "en" else 0]
    if bahasa == "en":
        return f"Read the following lines aloud, one by one with only a very short pause between them, at a lively but clear pace (not rushed, every word easy to understand) with energetic, loud and expressive intonation, as {gaya}, natural American English"
    return f"Bacakan teks berikut baris demi baris dengan jeda singkat, tempo sedang-cepat yang bersemangat tapi tidak terburu-buru (tiap kata jelas), suara lantang dengan intonasi naik-turun hidup, sebagai {gaya}, logat Indonesia natural"


def selaraskan(marks: list[dict], baris: list[str]) -> list[tuple[float, float]] | None:
    """Cari waktu (awal, akhir) tiap baris di transkrip satu tokoh. Kata sebelum naskah (arahan bocor) dilewati."""
    kata = [(i, k) for i, b in enumerate(baris) for k in b.split() if tts._norm(k)]
    trans = [m["text"] for m in marks]
    if not kata or not trans:
        return None
    mulai = tts._cari_urut(trans, [k for _, k in kata[:4]]) if len(kata) >= 4 else None
    j = mulai if mulai is not None else max(0, len(trans) - len(kata))
    waktu: list[tuple[float, float] | None] = []
    for _, k in kata:
        hit = next((x for x in range(j, min(len(trans), j + 5)) if tts._mirip(trans[x], k)), None)
        if hit is None:
            waktu.append(None)
        else:
            waktu.append((marks[hit]["start"], marks[hit]["end"]))
            j = hit + 1
    cocok = sum(w is not None for w in waktu) / len(waktu)
    if cocok < 0.6:
        return None
    hasil = []
    for i in range(len(baris)):
        w = [waktu[n] for n, (bi, _) in enumerate(kata) if bi == i and waktu[n]]
        if not w:
            return None
        hasil.append((w[0][0], w[-1][1]))
    return hasil


def _gemini_tokoh(teks_baris: list[str], suara: str, arahan: str, mentah: Path, bahasa: str) -> tuple[str, list[dict]]:
    """Gemini akun 1 -> akun 2 (cadangan) untuk galat APA PUN (bukan hanya 429), lalu satu putaran lagi setelah jeda
    65 dtk (batas Gemini gratis per menit). Baru setelah semuanya gagal -> Edge. Galat asli dicatat di log produksi."""
    import time as _t
    galat = []
    for putaran in range(2):
        for model in MODEL_GEMINI:
            try:
                tts._synth_gemini(chr(10).join(teks_baris), {"gaya": arahan, "gemini_voice": suara, "gemini_model": model,
                                                            "gemini_bahasa": bahasa}, mentah)
                return model, tts.whisper_marks(mentah, "", bahasa)
            except Exception as e:
                galat.append(f"{model}: {str(e)[:160]}")
                print(f"   suara gemini gagal ({model}, putaran {putaran + 1}): {str(e)[:200]}", flush=True)
        if putaran == 0:
            _t.sleep(65)
    raise RuntimeError("; ".join(galat))


NADA_EDGE = {"narator": ("-6Hz", "+2%"), "pria": ("+0Hz", "+8%"), "wanita": ("+0Hz", "+6%"), "anak": ("+28Hz", "+4%")}


def _edge_baris(teks: str, suara: str, bahasa: str, out: Path, nada: str = "+0Hz", rate: str = "+8%") -> None:
    """Edge TTS dengan coba ulang (2026-11-22: satu channel EN gagal sekali "No audio was received" — gangguan sesaat):
    3× coba dengan jeda, lalu nada/kecepatan bawaan, lalu suara cadangan bahasa yang sama."""
    import time as _t
    mp3 = out.with_suffix(".mp3")
    cadangan = {"en": "en-US-GuyNeural", "id": "id-ID-ArdiNeural"}.get(bahasa, suara)
    percobaan = [(suara, nada, rate)] * 3 + [(suara, "+0Hz", "+0%"), (cadangan, "+0Hz", "+0%")]
    galat = None
    for i, (v, nd, rt) in enumerate(percobaan):
        try:
            asyncio.run(tts._synth(teks, {"voice": v, "rate": rt, "pitch": nd}, mp3))
            if mp3.is_file() and mp3.stat().st_size > 1000:
                _ffmpeg("-i", str(mp3), "-ar", "48000", "-ac", "1", str(out))
                mp3.unlink(missing_ok=True)
                return
        except Exception as e:
            galat = e
        _t.sleep(2 + 3 * i)
    raise RuntimeError(f"Edge TTS gagal setelah {len(percobaan)} percobaan: {galat}")


def buat_babak(babak: dict, pemeran: dict, bahasa: str, out: Path, mesin: str = "gemini") -> dict:
    out.mkdir(parents=True, exist_ok=True)
    baris = babak["baris"]
    potong = out / "baris"
    potong.mkdir(exist_ok=True)
    catatan = []
    pakai_edge: dict[str, int] = {}  # suara Edge yang sama dipakai beberapa tokoh → bedakan nadanya
    # 1) satu panggilan per tokoh → potong per baris
    for siapa, nada in dict.fromkeys((b["siapa"], nada_baris(b)) for b in baris):
        idx = [i for i, b in enumerate(baris) if b["siapa"] == siapa and nada_baris(b) == nada]
        if all((potong / f"{i + 1:02d}.wav").exists() for i in idx):
            continue
        g, e = _suara(pemeran, siapa, bahasa)
        teks = [baris[i]["teks"] for i in idx]
        waktu = None
        if mesin == "gemini":
            mentah = out / f"tokoh-{siapa}{'-' + nada if nada else ''}.wav"
            galat_g = ""
            for coba in range(2):  # tidak bisa diselaraskan → buat ulang sekali
                try:
                    if mentah.exists():
                        model, marks = "tersimpan", tts.whisper_marks(mentah, "", bahasa)
                    else:
                        model, marks = _gemini_tokoh(teks, g, _arahan(pemeran, siapa, bahasa, nada), mentah, bahasa)
                    waktu = selaraskan(marks, teks)
                    if waktu:
                        catatan.append(f"{siapa}{'/' + nada if nada else ''}: gemini {model}, {g}")
                        break
                    mentah.unlink(missing_ok=True)
                    galat_g = "tidak bisa diselaraskan"
                except Exception as err:
                    galat_g = str(err)[:200]
                    break
            if not waktu and not EDGE_NARASI:  # Bos 2026-11-22: Gemini saja — Edge jelek
                raise RuntimeError(f"suara Gemini {siapa} gagal di semua akun ({galat_g}) — dicoba lagi otomatis nanti")
        if waktu:
            for n, (i, (a, b)) in enumerate(zip(idx, waktu)):
                # ujung kata dari penyelaras sering terlalu cepat → beri ruang 0.3 dtk (tidak melewati awal kalimat berikutnya)
                sesudah = waktu[n + 1][0] - 0.05 if n + 1 < len(waktu) else b + 0.3
                sebelum = waktu[n - 1][1] + 0.05 if n > 0 else 0
                _ffmpeg("-ss", f"{max(0, sebelum, a - 0.08):.3f}", "-to", f"{max(b + 0.08, min(b + 0.3, sesudah)):.3f}", "-i", str(mentah),
                        "-af", "areverse,afade=t=in:d=0.03,areverse", "-ar", "48000", "-ac", "1", str(potong / f"{i + 1:02d}.wav"))
        else:
            jenis = pemeran.get(siapa, {}).get("jenis") or ("narator" if siapa == "narator" else "pria")
            nada, rate = NADA_EDGE.get(jenis, NADA_EDGE["pria"])
            ke = pakai_edge.get(e, 0)
            pakai_edge[e] = ke + 1
            nada = f"{int(nada[:-2]) + ke * 9:+d}Hz"
            for i in idx:
                _edge_baris(baris[i]["teks"], e, bahasa, potong / f"{i + 1:02d}.wav", nada, rate)
            catatan.append(f"{siapa}: edge {e} nada {nada}")
        efek = pemeran.get(siapa, {}).get("efek")
        if efek:  # mis. gema untuk tokoh ajaib
            for i in idx:
                f = potong / f"{i + 1:02d}.wav"
                tmp = f.with_suffix(".e.wav")
                _ffmpeg("-i", str(f), "-af", efek, str(tmp))
                tmp.replace(f)
    # 1b) percepat tiap potongan (atempo menjaga warna suara) lalu buang hening di ujung
    for i in range(len(baris)):
        f = potong / f"{i + 1:02d}.wav"
        tmp = f.with_suffix(".t.wav")
        try:
            _ffmpeg("-i", str(f), "-af", f"atempo={TEMPO},silenceremove=start_periods=1:start_threshold=-45dB:stop_periods=-1:stop_duration=0.25:stop_threshold=-45dB", str(tmp))
            if durasi(tmp) > 0.3:
                tmp.replace(f)
        except Exception:
            tmp.unlink(missing_ok=True)
    # 2) susun garis waktu (mulai di detik 0.05: langsung bicara)
    t, parts, words, sentences, lines = 0.05, [], [], [], []
    for i, b in enumerate(baris):
        if b.get("hening") and i > 0:
            t += HENING  # jeda dramatis sebelum fakta mengejutkan
        f = potong / f"{i + 1:02d}.wav"
        d = durasi(f)
        marks = tts.whisper_marks(f, b["teks"], bahasa)
        kata = b["teks"].split()
        if len(marks) == len(kata):
            wt = [(m["start"], m["end"]) for m in marks]
        else:  # cadangan: bagi menurut panjang kata
            tot = sum(len(k) for k in kata) or 1
            c, wt = 0, []
            for k in kata:
                wt.append((d * c / tot, d * (c + len(k)) / tot))
                c += len(k)
        for k, (a, z) in zip(kata, wt):
            words.append({"text": k, "sentence": i, "start": round(t + a, 2), "end": round(t + z, 2), "siapa": b["siapa"]})
        sentences.append({"start": round(t, 2), "end": round(t + d, 2), "siapa": b["siapa"], "teks": b["teks"]})
        lines.append({"t": round(t, 3), "end": round(t + d, 3), "text": b["teks"], "who": b["siapa"],
                      "words": [{"w": k, "t": round(t + a, 3), "end": round(t + z, 3)} for k, (a, z) in zip(kata, wt)]})
        parts.append((f, t))
        nx = baris[i + 1]["siapa"] if i + 1 < len(baris) else b["siapa"]
        ganti = nx != b["siapa"] and "narator" in (nx, b["siapa"])
        t += d + (JEDA_GANTI if ganti else JEDA_NARATOR if b["siapa"] == "narator" else JEDA)
    total = round(t + 0.6, 2)
    inp, flt = [], []
    for k, (f, mulai) in enumerate(parts):
        inp += ["-i", str(f)]
        ms = int(mulai * 1000)
        flt.append(f"[{k}]adelay={ms}|{ms},apad[a{k}]")
    flt.append("".join(f"[a{k}]" for k in range(len(parts))) +
               f"amix=inputs={len(parts)}:normalize=0,atrim=0:{total},loudnorm=I=-14:TP=-1.5[o]")
    _ffmpeg(*inp, "-filter_complex", ";".join(flt), "-map", "[o]", "-ar", "48000", "-ac", "2", str(out / "narasi.wav"))
    # 3) keras-pelan per frame (gerak mulut Remotion)
    import numpy as np
    pcm = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(out / "narasi.wav"), "-ac", "1", "-ar", "24000",
                          "-f", "s16le", "-"], capture_output=True, check=True).stdout
    a = np.frombuffer(pcm, np.int16).astype(np.float32) / 32768
    n = 24000 // FPS
    rms = [float(np.sqrt(np.mean(a[i:i + n] ** 2))) for i in range(0, len(a), n)]
    top = max(rms) or 1
    env = [round(min(1.0, x / top * 1.6), 2) for x in rms]
    hasil = {"words": words, "sentences": sentences, "durasi": total, "catatan": catatan}
    (out / "dialog.json").write_text(json.dumps(hasil, ensure_ascii=False, indent=1), encoding="utf-8")
    mulut = {"fps": FPS, "open": env, "wide": [0.45 if x > 0.1 else 0.0 for x in env]}  # untuk Subs.mouth (Animation Studio)
    (out / "voice.json").write_text(json.dumps({"engine": "kantor-dialog", "lines": lines, "mouth": mulut}, ensure_ascii=False), encoding="utf-8")
    (out / "env.json").write_text(json.dumps(env), encoding="utf-8")
    return hasil


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("naskah")
    ap.add_argument("keluaran")
    ap.add_argument("--mesin", default="gemini", choices=["gemini", "edge"])
    ap.add_argument("--babak", type=int, default=0, help="hanya babak ke-n (1..), bawaan semua")
    a = ap.parse_args()
    n = json.loads(Path(a.naskah).read_text(encoding="utf-8"))
    for i, b in enumerate(n["babak"], 1):
        if a.babak and i != a.babak:
            continue
        h = buat_babak(b, n.get("pemeran", {}), n.get("bahasa", "id"), Path(a.keluaran) / f"babak-{i}", a.mesin)
        print(f"babak {i}: {h['durasi']} dtk, {len(h['sentences'])} baris")
        for c in h["catatan"]:
            print("  ", c)
        for s in h["sentences"]:
            print(f"   {s['start']:6.2f}-{s['end']:6.2f} {s['siapa']:9} {s['teks'][:70]}")


if __name__ == "__main__":
    main()
