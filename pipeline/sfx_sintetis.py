"""sfx_sintetis.py — "pabrik efek" kartun gratis (Bos 2026-11-22: ElevenLabs belum dibayar, efek harus tetap banyak).

Bunyi kartun sederhana disusun dari rumus (ffmpeg aevalsrc/anoisesrc), tanpa layanan berbayar: pop, ding, boing, klik, tuk,
dentum, kilau, langkah, gelembung, peluit naik/turun, getar, salah/benar, jatuh, swish. Tiap jenis dibuat 3 variasi nada
supaya tidak monoton, lalu didaftarkan ke pustaka Bayu (index.json, paket "sintetis") sehingga Nadia/Sekar bisa memilih id-nya
dan pencocok kata otomatis ikut menemukannya. Bunyi alam/nyata yang rumit tetap memakai pustaka rekaman yang ada.

  python sfx_sintetis.py          → buat yang belum ada + daftarkan
"""
from __future__ import annotations

import datetime as dt
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import sfx as efek  # noqa: E402

# nama: (durasi, rumus aevalsrc dengan {f} = pengali nada, deskripsi untuk pencocok kata)
RESEP: dict[str, tuple[float, str, str]] = {
    "pop-kartun": (0.16, "sin(2*PI*(500*{f}+7000*{f}*t)*t)*exp(-28*t)", "pop kartun muncul benda teks cepat"),
    "ding-terang": (0.9, "(0.7*sin(2*PI*1568*{f}*t)+0.3*sin(2*PI*3136*{f}*t))*exp(-5*t)", "ding lonceng kecil terang ide muncul"),
    "boing-pegas": (0.6, "sin(2*PI*(220*{f}+110*{f}*sin(2*PI*14*t))*t)*exp(-4*t)", "boing pegas lompat pantul kartun"),
    "klik-kecil": (0.05, "(random(0)*2-1)*exp(-120*t)", "klik kecil tombol ketuk ringan"),
    "tuk-kayu": (0.14, "(0.8*sin(2*PI*520*{f}*t)+0.2*(random(0)*2-1))*exp(-38*t)", "tuk kayu ketuk taruh benda"),
    "dentum-kartun": (0.5, "(sin(2*PI*(90*{f}-60*{f}*t)*t)+0.25*(random(0)*2-1)*exp(-20*t))*exp(-7*t)", "dentum benturan jatuh berat kartun"),
    "kilau-bintang": (0.9, "(sin(2*PI*2093*{f}*t)*exp(-6*t)+sin(2*PI*2637*{f}*t)*exp(-6*max(0,t-0.08))*gte(t,0.08)+sin(2*PI*3136*{f}*t)*exp(-6*max(0,t-0.16))*gte(t,0.16))*0.4", "kilau bintang ajaib berkilau sihir"),
    "langkah-kartun": (0.32, "(sin(2*PI*180*{f}*t)*exp(-40*t)+sin(2*PI*160*{f}*t)*exp(-40*max(0,t-0.16))*gte(t,0.16))", "langkah kaki kartun jalan lari"),
    "gelembung-pop": (0.2, "sin(2*PI*(300*{f}+2200*{f}*t)*t)*exp(-18*t)", "gelembung air pop blub"),
    "peluit-naik": (0.5, "0.6*sin(2*PI*(400*{f}+1400*{f}*t)*t)*exp(-2*t)", "peluit naik melayang terbang ke atas"),
    "peluit-turun": (0.55, "0.6*sin(2*PI*(1600*{f}-1300*{f}*t)*t)*exp(-2*t)", "peluit turun jatuh meluncur ke bawah"),
    "getar-kartun": (0.45, "0.5*sin(2*PI*(160*{f})*t)*sin(2*PI*30*t)", "getar gemetar takut dingin kartun"),
    "salah-buzzer": (0.45, "0.35*(2*gte(sin(2*PI*150*{f}*t),0)-1)*exp(-3*t)", "salah buzzer gagal keliru"),
    "benar-ding": (0.6, "(sin(2*PI*880*{f}*t)*lt(t,0.12)+sin(2*PI*1318*{f}*t)*gte(t,0.12))*exp(-4*t)", "benar berhasil ding dua nada"),
    "jatuh-kartun": (0.7, "sin(2*PI*(900*{f}-1100*{f}*t)*t)*exp(-3*t)*lt(t,0.5)+sin(2*PI*120*t)*exp(-30*max(0,t-0.5))*gte(t,0.5)", "jatuh kartun meluncur lalu bunyi tuk"),
    "swish-cepat": (0.3, "(random(0)*2-1)*sin(PI*t/0.3)", "swish kibas cepat gerak tangan"),
}
VARIASI = (1.0, 0.85, 1.18)


def buat(nama: str, f: float, keluar: Path) -> bool:
    dur, rumus, _ = RESEP[nama]
    ekspr = rumus.replace("{f}", str(f))
    saring = "highpass=f=800," if nama in ("klik-kecil", "swish-cepat") else ""
    saring += "bandpass=f=2500:w=3000," if nama == "swish-cepat" else ""
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"aevalsrc='{ekspr}':s=44100:d={dur}",
                        "-af", f"{saring}afade=t=out:st={max(0.0, dur - 0.04):.2f}:d=0.04,loudnorm=I=-16:TP=-2,aresample=44100",
                        "-ac", "2", "-b:a", "160k", str(keluar)], capture_output=True, text=True)
    return r.returncode == 0 and keluar.is_file() and keluar.stat().st_size > 1000


def pastikan(log=print) -> int:
    idx = efek.index()
    baru = 0
    for nama, (dur, _, desk) in RESEP.items():
        for k, f in enumerate(VARIASI, 1):
            sid = f"{nama}-{k}"
            file = efek.SFX_DIR / f"{sid}.mp3"
            if sid in idx and file.is_file():
                continue
            if buat(nama, f, file):
                idx[sid] = {"file": file.name, "prompt": f"{desk} (sintetis, variasi {k})", "jenis": "efek", "durasi": dur,
                            "paket": "sintetis", "dibuat": dt.date.today().isoformat()}
                baru += 1
            else:
                log(f"   efek sintetis gagal dibuat: {sid}")
    if baru:
        efek.save_index(idx)
    return baru


if __name__ == "__main__":
    print(f"efek sintetis baru: {pastikan()}")
