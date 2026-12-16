"""tts.py — tahap Bayu: naskah → narasi (Gemini TTS / ElevenLabs / Edge TTS) + timestamp per kata + normalisasi -14 LUFS.

Mesin per channel diatur di profil suara (`- mesin: gemini|elevenlabs|edge`). Mesin utama gagal/kuota habis → otomatis
Edge TTS. Gemini tidak memberi timestamp kata → dicocokkan dengan faster-whisper (CPU) terhadap naskah yang diketahui.

Membaca pengaturan dari catatan Bayu (profil-suara.md & kamus-pelafalan.md) dan memeriksa hasil
terhadap skill `standar-audio`. Dijalankan dengan Python venv ~/kantor-tools/.venv (edge-tts).
"""
from __future__ import annotations

import asyncio
import base64
import difflib
import json
import urllib.error
import urllib.request
import re
import subprocess
from pathlib import Path

import konfigurasi as konf  # noqa: E402

import edge_tts

TARGET_LUFS = -14.0
TARGET_TP = -1.5
LEAD_KEEP = 0.12   # detik hening yang disisakan sebelum kata pertama
TAIL_KEEP = 0.6    # detik setelah kata terakhir


def parse_profile(path: Path, channel: str = "default") -> dict:
    text = path.read_text(encoding="utf-8")
    m = re.search(rf"^## {re.escape(channel)}\s*$(.*?)(?=^## |\Z)", text, re.M | re.S)
    if not m:
        raise ValueError(f"profil suara '{channel}' tidak ada di {path}")
    get = lambda key, default: (re.search(rf"^- {key}:\s*(\S+)", m.group(1), re.M) or [None, default])[1]
    return {"voice": get("suara", "id-ID-ArdiNeural"), "rate": get("rate", "+8%"), "pitch": get("pitch", "+0Hz"),
            "mesin": get("mesin", "edge"), "voice_id": get("voice_id", ""), "model": get("model", "eleven_multilingual_v2"),
            "stability": float(get("stability", "0.45")), "similarity": float(get("similarity", "0.8")),
            "style": float(get("style", "0.25")), "speed": float(get("speed", "1.0")),
            "gemini_voice": get("gemini_voice", "Achird"), "gemini_model": get("gemini_model", "gemini-3.8-flash-tts"),
            "gaya": (re.search(r"^- gaya:\s*(.+)$", m.group(1), re.M) or [None, GAYA_DEFAULT])[1].strip()}


# Arahan gaya = satu kalimat perintah diakhiri titik dua (pola dokumentasi Gemini TTS: "Say cheerfully: …").
# Paragraf panjang sempat ikut DIBACAKAN (2026-10-20) — selain itu ada penjaga potong_bocoran() setelah Whisper.
GAYA_DEFAULT = ("Bacakan teks berikut dengan logat Indonesia yang natural, seperti pendongeng YouTube yang hangat dan santai, "
                "jeda dramatis, nada penasaran, tempo sedang cenderung cepat")
GAYA_BAHASA = {
    "en": ("Read the following aloud with a native American English accent, like a warm and curious American YouTube "
           "storyteller, with dramatic pauses and a medium-fast pace"),
}
EDGE_BAHASA = {"en": "en-US-AndrewMultilingualNeural"}
# Cadangan bila narasi Gemini tidak bisa dipakai: ElevenLabs (paket berbayar), penutur asli dengan logat yang sama
# dengan arahan Gemini (Inggris = Amerika). Timestamp per huruf langsung dari ElevenLabs → tidak butuh Whisper.
ELEVEN_CADANGAN = {"en": ("nPczCjzI2devNBz1zQrb", "Brian, American"), "id": ("ns6yZ71lNARqZPl46Ccn", "Olish, Indonesia")}
GEMINI_KEY = konf.rahasia("gemini") / "api_key"
GEMINI_KEY_2 = konf.rahasia("gemini") / "api_key_2"  # cadangan: dipakai saat key utama kena batas kuota (429)
# Bos 2026-11-22: Gemini saja (Edge jelek) → sampai 4 akun, dipakai bergiliran saat satu akun kena batas/galat
GEMINI_KEYS = [GEMINI_KEY, GEMINI_KEY_2, konf.rahasia("gemini") / "api_key_3", konf.rahasia("gemini") / "api_key_4"]
_whisper = None


def _catat_gemini(model: str, hasil: str) -> None:
    try:
        import pemakaian
        pemakaian.catat("gemini", model=model, hasil=hasil)
    except Exception:
        pass


def _synth_gemini(text: str, prof: dict, out_wav: Path) -> None:
    """Gemini TTS (generateContent, modalitas AUDIO) → WAV."""
    arahan = prof["gaya"].strip().rstrip(".:").strip()
    if len(arahan) > 220 or ":" in arahan:  # arahan panjang/berparagraf mudah ikut DIBACAKAN → pakai versi satu kalimat
        arahan = GAYA_DEFAULT if prof.get("gemini_bahasa", "id") == "id" else GAYA_BAHASA["en"]
    body = {"contents": [{"parts": [{"text": f"{arahan}:\n{text}"}]}],
            "generationConfig": {"responseModalities": ["AUDIO"],
                                 "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": prof["gemini_voice"]}}}}}
    kunci = [k.read_text().strip() for k in GEMINI_KEYS if k.is_file() and k.read_text().strip()]
    for ke, key in enumerate(kunci):
        req = urllib.request.Request(
            f"https://generativelanguage.googleapis.com/v1beta/models/{prof['gemini_model']}:generateContent",
            data=json.dumps(body).encode(), method="POST",
            headers={"x-goog-api-key": key, "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=240) as r:
                data = json.loads(r.read())
            break
        except urllib.error.HTTPError as e:
            _catat_gemini(prof["gemini_model"] + (f" (cadangan {ke + 1})" if ke else ""), f"HTTP {e.code}")
            if ke + 1 < len(kunci):
                continue  # akun ini kena batas/galat → coba akun berikutnya
            raise RuntimeError(f"Gemini HTTP {e.code}: {e.read().decode(errors='replace')[:200]}")
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            _catat_gemini(prof["gemini_model"] + (f" (cadangan {ke + 1})" if ke else ""), f"galat {str(e)[:40]}")
            if ke + 1 < len(kunci):
                continue
            raise RuntimeError(f"Gemini tidak terjangkau: {e}")
    else:
        raise RuntimeError("Gemini: API key belum diatur")
    _catat_gemini(prof["gemini_model"] + (f" (cadangan {ke + 1})" if ke else ""), "ok")
    part = data["candidates"][0]["content"]["parts"][0]["inlineData"]
    mime = part.get("mimeType", "")
    raw = out_wav.with_suffix(".raw")
    raw.write_bytes(base64.b64decode(part["data"]))
    if "wav" in mime or "mpeg" in mime or "mp3" in mime:
        src = ["-i", str(raw)]
    else:
        rate = mime.split("rate=")[-1].split(";")[0] if "rate=" in mime else "24000"
        src = ["-f", "s16le", "-ar", rate, "-ac", "1", "-i", str(raw)]
    ffmpeg(*src, "-ar", "48000", "-ac", "1", str(out_wav))
    raw.unlink(missing_ok=True)


def glosarium(sentences: list[str]) -> str:
    """Petunjuk PENDEK untuk Whisper: hanya nama/istilah/angka (bukan seluruh naskah). Naskah utuh sebagai petunjuk
    membuat Whisper berhalusinasi & melompati separuh audio (terbukti 2026-10-21: 37/117 kata vs 113/117 tanpa)."""
    kata = []
    for s in sentences:
        for i, w in enumerate(s.split()):
            b = re.sub(r"[^\w'-]", "", w)
            if b and (any(c.isdigit() for c in b) or (i > 0 and b[0].isupper())) and b not in kata:
                kata.append(b)
    return ", ".join(kata)[:200]


def selaraskan(wav: Path, sentences: list[str], display: list[dict], tts_tokens: list, bahasa: str) -> tuple[list[dict], float]:
    """Timestamp kata dari audio dengan beberapa cara Whisper berurutan sampai ≥ 90% kata naskah cocok.
    Kembalikan (marks terbaik, cakupan 0–1)."""
    import copy
    terbaik, cakup = [], 0.0
    for prompt, beam in ((glosarium(sentences), 1), ("", 1), ("", 5)):
        try:
            m = whisper_marks(wav, prompt, bahasa, beam)
        except Exception as e:
            print(f"   whisper gagal ({e})")
            continue
        c = align(copy.deepcopy(display), tts_tokens, m) / max(1, len(display))
        print(f"   penyelarasan {'glosarium' if prompt else 'tanpa petunjuk'} beam{beam}: {c:.0%}")
        if c > cakup:
            terbaik, cakup = m, c
        if c >= 0.9:
            break
    return terbaik, cakup


def whisper_marks(audio: Path, prompt: str, bahasa: str = "id", beam: int = 1) -> list[dict]:
    """Timestamp per kata dari audio (faster-whisper, CPU int8). Dicocokkan ke naskah oleh align().
    `prompt` sebaiknya pendek (glosarium nama/istilah) — jangan seluruh naskah."""
    global _whisper
    if _whisper is None:
        from faster_whisper import WhisperModel
        _whisper = WhisperModel("small", device="cpu", compute_type="int8", cpu_threads=2)
    import numpy as np  # audio dibaca lewat ffmpeg (hindari dekoder PyAV yang versinya sering tidak cocok)
    pcm = subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-i", str(audio), "-f", "s16le", "-ac", "1",
                          "-ar", "16000", "-"], capture_output=True, check=True).stdout
    samples = np.frombuffer(pcm, np.int16).astype(np.float32) / 32768.0
    segs, _ = _whisper.transcribe(samples, language=bahasa, word_timestamps=True, beam_size=beam,
                                  initial_prompt=(prompt[:200] or None), vad_filter=False)
    return [{"text": w.word.strip(), "start": float(w.start), "end": float(w.end)}
            for seg in segs for w in (seg.words or []) if w.word.strip()]


def _norm(s: str) -> str:
    return re.sub(r"[^\w]", "", s.casefold())


def _mirip(a: str, b: str) -> bool:
    import difflib
    a, b = _norm(a), _norm(b)
    return bool(a and b) and (a == b or difflib.SequenceMatcher(None, a, b).ratio() >= 0.6)


def _cari_urut(trans: list[str], target: list[str], dari_belakang: bool = False) -> int | None:
    """Indeks di transkrip tempat ≥3 dari 4 kata target muncul berurutan (toleran salah dengar Whisper)."""
    n = len(target)
    idxs = range(len(trans) - n, -1, -1) if dari_belakang else range(0, len(trans) - n + 1)
    for i in idxs:
        if sum(_mirip(trans[i + k], target[k]) for k in range(n)) >= max(2, n - 1):
            return i
    return None


def potong_bocoran(wav: Path, marks: list[dict], sentences: list[str], bahasa: str) -> list[dict]:
    """Gemini kadang ikut MEMBACAKAN arahan gaya. Bandingkan transkrip dengan naskah: kata ekstra sebelum awal naskah
    atau sesudah akhirnya dipotong dari audio, lalu timestamp dihitung ulang."""
    kata = " ".join(sentences).split()
    trans = [m["text"] for m in marks]
    if len(kata) < 8 or len(trans) < 8:
        return marks
    awal = _cari_urut(trans[:80], kata[:4])
    akhir = _cari_urut(trans, kata[-4:], dari_belakang=True)
    mulai = marks[awal]["start"] - 0.08 if awal and awal >= 3 else None
    selesai = marks[akhir + 3]["end"] + 0.35 if akhir is not None and akhir + 4 <= len(trans) - 3 else None
    if mulai is None and selesai is None:
        return marks
    args = ["-ss", f"{max(0.0, mulai):.3f}"] if mulai else []
    if selesai:
        args += ["-to", f"{selesai:.3f}"]
    tmp = wav.with_name(wav.stem + "-potong.wav")
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(wav), *args, str(tmp)], check=True)
    tmp.replace(wav)
    print(f"   arahan gaya ikut terbaca — dipotong ({'awal ' + f'{mulai:.1f}s' if mulai else ''} "
          f"{'akhir ' + f'{selesai:.1f}s' if selesai else ''})".strip())
    return whisper_marks(wav, glosarium(sentences), bahasa)


ELEVEN_KEY = konf.rahasia("elevenlabs") / "api_key"


def _synth_eleven(text: str, prof: dict, out_mp3: Path) -> list[dict]:
    """ElevenLabs /with-timestamps → mp3 + timestamp per kata (dari timestamp per huruf)."""
    key = ELEVEN_KEY.read_text().strip()
    body = {"text": text, "model_id": prof["model"],
            "voice_settings": {"stability": prof["stability"], "similarity_boost": prof["similarity"], "style": prof["style"],
                               "speed": prof["speed"], "use_speaker_boost": True}}
    req = urllib.request.Request(
        f"https://api.elevenlabs.io/v1/text-to-speech/{prof['voice_id']}/with-timestamps?output_format=mp3_44100_128",
        data=json.dumps(body).encode(), method="POST", headers={"xi-api-key": key, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            data = json.loads(r.read())
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"ElevenLabs HTTP {e.code}: {e.read().decode(errors='replace')[:300]}")
    out_mp3.write_bytes(base64.b64decode(data["audio_base64"]))
    al = data.get("alignment") or data.get("normalized_alignment") or {}
    marks, cur = [], None
    for ch, a, b in zip(al.get("characters", []), al.get("character_start_times_seconds", []), al.get("character_end_times_seconds", [])):
        if ch.isspace():
            if cur:
                marks.append(cur)
            cur = None
        elif cur is None:
            cur = {"text": ch, "start": a, "end": b}
        else:
            cur["text"] += ch
            cur["end"] = b
    if cur:
        marks.append(cur)
    return marks


def parse_kamus(path: Path) -> list[tuple[str, str]]:
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) >= 2 and line.startswith("|") and not set(cells[0]) <= set("-: ") and cells[0] != "Kata di naskah":
            rows.append((cells[0], cells[1]))
    return rows


def sentences_for_tts(sentences: list[str], kamus: list[tuple[str, str]]) -> list[str]:
    """Kalimat utuh (tanda baca terjaga → intonasi alami) setelah kamus pelafalan."""
    out = []
    for sent in sentences:
        for kata, ejaan in kamus:
            sent = re.sub(rf"(?<!\w){re.escape(kata)}(?!\w)", ejaan, sent)
        out.append(sent)
    return out


def norm(s: str) -> str:
    return re.sub(r"[^\w]", "", s.lower())


def build_tokens(sentences: list[str], kamus: list[tuple[str, str]]):
    """Kata tampilan (subtitle) + token TTS (setelah kamus), masing-masing tahu pemilik kata tampilannya."""
    display: list[dict] = []
    tts_tokens: list[tuple[str, int]] = []
    for si, sent in enumerate(sentences):
        for w in sent.split():
            di = len(display)
            display.append({"text": w, "sentence": si})
            spoken = w
            for kata, ejaan in kamus:
                spoken = re.sub(rf"(?<!\w){re.escape(kata)}(?!\w)", ejaan, spoken)
            for t in spoken.split():
                if norm(t):
                    tts_tokens.append((t, di))
    return display, tts_tokens


async def _synth(text: str, prof: dict, out_mp3: Path) -> list[dict]:
    comm = edge_tts.Communicate(text, prof["voice"], rate=prof["rate"], pitch=prof["pitch"], boundary="WordBoundary")
    marks = []
    with out_mp3.open("wb") as f:
        async for chunk in comm.stream():
            if chunk["type"] == "audio":
                f.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                marks.append({"text": chunk["text"], "start": chunk["offset"] / 1e7,
                              "end": (chunk["offset"] + chunk["duration"]) / 1e7})
    return marks


def upgrade_edge_tts() -> None:
    """Perbarui edge-tts di venv yang sedang berjalan lalu muat ulang modulnya."""
    global edge_tts
    import importlib
    import sys
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--upgrade", "edge-tts"], capture_output=True, timeout=180)
    for name in [m for m in sys.modules if m == "edge_tts" or m.startswith("edge_tts.")]:
        del sys.modules[name]
    edge_tts = importlib.import_module("edge_tts")


def ffmpeg(*args: str) -> str:
    p = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-y", *args], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if p.returncode != 0:
        raise RuntimeError(f"ffmpeg gagal: {p.stderr[-400:]}")
    return p.stderr


def loudnorm_json(stderr: str) -> dict:
    return json.loads(stderr[stderr.rindex("{"): stderr.rindex("}") + 1])


def align(display, tts_tokens, marks):
    """Pasangkan WordBoundary ke token TTS (difflib), lalu ke kata tampilan; kata tanpa pasangan diinterpolasi."""
    a = [norm(t) for t, _ in tts_tokens]
    b = [norm(m["text"]) for m in marks]
    times: dict[int, list[float]] = {}
    for blk in difflib.SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks():
        for k in range(blk.size):
            di = tts_tokens[blk.a + k][1]
            m = marks[blk.b + k]
            t = times.setdefault(di, [m["start"], m["end"]])
            t[0], t[1] = min(t[0], m["start"]), max(t[1], m["end"])
    matched = len(times)
    for i, w in enumerate(display):
        if i in times:
            w["start"], w["end"] = times[i]
    # interpolasi kata yang tidak ketemu
    for i, w in enumerate(display):
        if "start" not in w:
            prev_end = next((display[j]["end"] for j in range(i - 1, -1, -1) if "end" in display[j]), 0.0)
            nxt = next((display[j]["start"] for j in range(i + 1, len(display)) if "start" in display[j]), prev_end + 0.4)
            w["start"], w["end"] = prev_end, max(prev_end + 0.05, nxt)
    return matched


def make_narration(sentences: list[str], bayu_dir: Path, out_dir: Path, channel: str = "default", retries: int = 3,
                   dur_range: tuple[float, float] = (30, 60), bahasa: str = "id") -> dict:
    try:
        prof = parse_profile(bayu_dir / "catatan/profil-suara.md", channel)
    except ValueError:
        if bahasa == "id":
            raise
        prof = parse_profile(bayu_dir / "catatan/profil-suara.md", "default")  # channel bahasa lain tanpa profil sendiri
    if bahasa != "id":
        # versi bahasa lain (mis. channel turunan Inggris): gaya baca & cadangan Edge mengikuti bahasanya
        # SELALU arahan penutur asli bahasa itu — jangan pakai gaya profil Bayu ("logat Indonesia") untuk versi Inggris
        prof = dict(prof, gaya=GAYA_BAHASA.get(bahasa, GAYA_BAHASA["en"]))
        if prof["voice"].startswith("id-"):
            prof.update(voice=EDGE_BAHASA.get(bahasa, EDGE_BAHASA["en"]), rate="+0%")
    prof = dict(prof, gemini_bahasa=bahasa)
    kamus = parse_kamus(bayu_dir / "catatan/kamus-pelafalan.md") if bahasa == "id" else []
    display, tts_tokens = build_tokens(sentences, kamus)
    tts_text = " ".join(t for t, _ in tts_tokens)

    raw = out_dir / "narasi-mentah.mp3"
    last_err = None
    mesin, fallback = "edge", ""
    marks = []
    if prof["mesin"] == "gemini":
        if not GEMINI_KEY.is_file():
            fallback = "API key Gemini belum ada — memakai Edge TTS"
        else:
            wav_raw = out_dir / "narasi-mentah.wav"
            spoken = " ".join(sentences_for_tts(sentences, kamus))
            errs = []
            # rantai model: kuota harian gratis tiap model terpisah (mis. ±10 permintaan/hari) → pindah model bila habis
            for model in [x for x in prof["gemini_model"].split(",") if x]:
                try:
                    _synth_gemini(spoken, dict(prof, gemini_model=model), wav_raw)  # sekali per model (hemat kuota)
                except Exception as e:
                    errs.append(f"{model}: {str(e)[:90]}")
                    continue
                try:
                    marks = whisper_marks(wav_raw, glosarium(sentences), bahasa)
                    marks = potong_bocoran(wav_raw, marks, sentences, bahasa)
                    marks, cakup = selaraskan(wav_raw, sentences, display, tts_tokens, bahasa)
                except Exception as e:
                    errs.append(f"pencocokan Whisper: {str(e)[:90]}")
                    break
                if marks and cakup >= 0.9:
                    mesin, raw = "gemini", wav_raw
                    prof = dict(prof, gemini_model=model)
                    break
                errs.append(f"{model}: timestamp kata hanya {cakup:.0%} cocok")
                break  # audio Gemini ada tapi tak bisa diselaraskan → cadangan ElevenLabs (jangan habiskan kuota Gemini)
            if mesin != "gemini":
                fallback = "Gemini gagal (" + "; ".join(errs) + ")"
                try:  # pilihan Bos di panel (Tim & AI → Suara cadangan); None = cadangan dimatikan
                    import pengaturan
                    cadangan = pengaturan.cadangan_suara(bahasa)
                except Exception:
                    cadangan = ELEVEN_CADANGAN.get(bahasa)
                if ELEVEN_KEY.is_file() and cadangan:  # cadangan utama: ElevenLabs, penutur asli bahasa itu
                    try:
                        marks = _synth_eleven(" ".join(sentences_for_tts(sentences, kamus)),
                                              dict(prof, voice_id=cadangan[0], model="eleven_multilingual_v2"), raw)
                        if marks:
                            mesin = "elevenlabs"
                            prof = dict(prof, voice_id=cadangan[0], voice=f"elevenlabs-{bahasa}-{cadangan[1].split(',')[0]}")
                            fallback += f" — memakai ElevenLabs ({cadangan[1]})"
                    except Exception as e:
                        fallback += f"; ElevenLabs gagal ({str(e)[:120]})"
                if mesin != "elevenlabs":
                    fallback += " — memakai Edge TTS"
    if prof["mesin"] == "elevenlabs":
        if not (ELEVEN_KEY.is_file() and prof["voice_id"]):
            fallback = "ElevenLabs belum diatur (API key / voice_id) — memakai Edge TTS"
        else:
            for attempt in (1, 2):
                try:
                    marks = _synth_eleven(" ".join(sentences_for_tts(sentences, kamus)), prof, raw)
                    if marks:
                        mesin = "elevenlabs"
                        break
                except Exception as e:
                    fallback = f"ElevenLabs gagal ({str(e)[:160]}) — memakai Edge TTS"
                    if "quota" in str(e).lower() or "401" in str(e):
                        break
    for attempt in range(1, retries + 1):
        if mesin in ("elevenlabs", "gemini"):
            break
        try:
            marks = asyncio.run(_synth(tts_text, prof, raw))
            if marks:
                break
            raise RuntimeError("Edge TTS tidak mengirim timestamp kata")
        except Exception as e:  # jaringan sering sementara → ulangi (skill suara-edge-tts)
            last_err = e
            if "403" in str(e) and attempt == 1:
                upgrade_edge_tts()  # Microsoft mengubah protokol → versi edge-tts baru biasanya sudah menyesuaikan
            if attempt == retries:
                raise RuntimeError(f"TTS gagal {retries}×: {last_err}")
            asyncio.run(asyncio.sleep(5 * attempt))

    matched = align(display, tts_tokens, marks)

    # potong hening awal/akhir, geser timestamp
    first, last = display[0]["start"], max(w["end"] for w in display)
    cut = max(0.0, first - LEAD_KEEP)
    length = (last - cut) + TAIL_KEEP
    for w in display:
        w["start"] = round(w["start"] - cut, 3)
        w["end"] = round(w["end"] - cut, 3)

    # normalisasi dua tahap (ukur → terapkan)
    trimmed = ["-ss", f"{cut:.3f}", "-t", f"{length:.3f}", "-i", str(raw)]
    m = loudnorm_json(ffmpeg(*trimmed, "-af", f"loudnorm=I={TARGET_LUFS}:TP={TARGET_TP}:LRA=11:print_format=json", "-f", "null", "-"))
    wav = out_dir / "narasi.wav"
    ffmpeg(*trimmed, "-af",
           f"loudnorm=I={TARGET_LUFS}:TP={TARGET_TP}:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
           f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true:print_format=json",
           "-ar", "48000", "-ac", "1", str(wav))
    final = loudnorm_json(ffmpeg("-i", str(wav), "-af", "loudnorm=print_format=json", "-f", "null", "-"))
    if abs(float(final["input_i"]) - TARGET_LUFS) > 0.8:
        # Puncak tinggi (mis. suara Gemini) membuat mode linear tidak bisa mencapai target → limiter ringan + loudnorm dinamis
        ffmpeg(*trimmed, "-af", f"alimiter=limit=0.7:level=false,loudnorm=I={TARGET_LUFS}:TP={TARGET_TP}:LRA=11",
               "-ar", "48000", "-ac", "1", str(wav))
        final = loudnorm_json(ffmpeg("-i", str(wav), "-af", "loudnorm=print_format=json", "-f", "null", "-"))
    for _ in range(3):  # koreksi akhir: naikkan/turunkan gain sesuai selisih, limiter menjaga puncak ≤ -1,5 dBTP
        diff = TARGET_LUFS - float(final["input_i"])
        if abs(diff) <= 0.6:
            break
        tmp = wav.with_name("narasi-koreksi.wav")
        ffmpeg("-i", str(wav), "-af", f"volume={diff:.2f}dB,alimiter=limit=0.78:attack=2:release=60:level=false",
               "-ar", "48000", "-ac", "1", str(tmp))
        tmp.replace(wav)
        final = loudnorm_json(ffmpeg("-i", str(wav), "-af", "loudnorm=print_format=json", "-f", "null", "-"))
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(wav)],
                               capture_output=True, text=True, encoding="utf-8", errors="replace").stdout.strip())

    spans = []
    for si in range(len(sentences)):
        ws = [w for w in display if w["sentence"] == si]
        spans.append({"start": ws[0]["start"], "end": ws[-1]["end"]})
    gaps = [display[i + 1]["start"] - display[i]["end"] for i in range(len(display) - 1)]
    report = {
        "mesin": mesin,
        "catatan_mesin": fallback,
        "profil": prof,
        "durasi_dtk": round(dur, 2),
        "loudness_lufs": float(final["input_i"]),
        "true_peak_dbtp": float(final["input_tp"]),
        "kata_naskah": len(display),
        "kata_bertimestamp": matched,
        "jeda_terpanjang_dtk": round(max(gaps) if gaps else 0.0, 2),
        "hening_awal_dtk": round(display[0]["start"], 2),
        "hening_akhir_dtk": round(dur - display[-1]["end"], 2),
        "kamus_dipakai": [k for k, _ in kamus if re.search(rf"(?<!\w){re.escape(k)}(?!\w)", " ".join(sentences))],
    }
    report["masalah"] = check_audio(report, dur_range)
    (out_dir / "words.json").write_text(json.dumps({"words": display, "sentences": spans}, ensure_ascii=False, indent=1), encoding="utf-8")
    (out_dir / "audio-report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    raw.unlink(missing_ok=True)
    return {"report": report, "words": display, "sentences": spans, "wav": wav}


def check_audio(r: dict, dur_range: tuple[float, float] = (30, 60)) -> list[str]:
    """Butir skill standar-audio (rentang durasi mengikuti format video)."""
    out = []
    lo, hi = dur_range
    if not lo <= r["durasi_dtk"] <= hi:
        out.append(f"durasi {r['durasi_dtk']} dtk di luar {lo:g}–{hi:g} dtk")
    if abs(r["loudness_lufs"] - TARGET_LUFS) > 1:
        out.append(f"kenyaringan {r['loudness_lufs']} LUFS (target -14 ± 1)")
    if r["true_peak_dbtp"] > -1:
        out.append(f"true peak {r['true_peak_dbtp']} dBTP (> -1)")
    if r["jeda_terpanjang_dtk"] > 1.2:
        out.append(f"ada jeda {r['jeda_terpanjang_dtk']} dtk (> 1,2)")
    if r["kata_bertimestamp"] < 0.9 * r["kata_naskah"]:
        out.append(f"timestamp hanya {r['kata_bertimestamp']}/{r['kata_naskah']} kata")
    return out
