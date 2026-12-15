"""kurva_mingguan.py — laporan kurva retensi mingguan untuk Tari (hanya membaca YouTube Analytics).

Untuk setiap video yang tayang 2–30 hari lalu: views, retensi rata-rata, dan kurva penonton (bertahan di 10%, 30%, 95%).
Juga memeriksa dugaan hasil kalibrasi 2026-11-18: penonton paling banyak pergi di 10–30% video (kalimat 2–4);
kalimat 2–3 yang langsung melanjutkan kejadian (Tapi/Lalu/Padahal...) cenderung lebih laris daripada kalimat
keterangan (Ini X / Namanya / Tahun...).

Keluaran: ~/kantor-ai/tari/catatan/analisis/kurva-YYYY-MM-DD.md + satu baris ringkasan di catatan/pelajaran.md.
Jalankan: python kurva_mingguan.py [--kering]   (--kering = cetak saja, tidak menulis file)
"""
from __future__ import annotations

import datetime as dt
import glob
import json
import re
import statistics as st
import sys
import time
from pathlib import Path

H = Path.home()
sys.path.insert(0, str(H / "kantor-pipeline"))
import publish  # noqa: E402
import konfigurasi as konf  # noqa: E402

TARI = H / "kantor-ai/tari/catatan"
API = "https://youtubeanalytics.googleapis.com/v2/reports"
AKSI = {"id": r"^(tapi|lalu|sampai|padahal|namun|bukannya|anehnya)\b", "en": r"^(but|then|until|instead|so|yet)\b"}
KET = {"id": r"^(ini|namanya|tahun|pada tahun|letak|lokasi)\b", "en": r"^(this is|it's called|its name|in \d{4}|located)\b"}


def norm(t: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", (t or "").lower())


def profil() -> dict:
    hasil = {}
    for f in glob.glob(str(H / "kantor-ai/docs/kanal/*.json")):
        try:
            j = json.load(open(f, encoding="utf-8"))
        except ValueError:
            continue
        hasil[Path(f).stem] = j
    return hasil


def naskah() -> dict:
    hasil = {}
    for f in glob.glob(str(H / "kantor-ai/*/catatan/naskah/*.storyboard.json")):
        try:
            j = json.load(open(f, encoding="utf-8"))
        except ValueError:
            continue
        hasil[norm(j.get("judul"))] = j.get("naskah") or []
    return hasil


def ribu(n: float) -> str:
    return f"{n:,.0f}".replace(",", ".")


def nama_kanal(k: str) -> str:
    try:
        return json.load(open(H / ".kantor-youtube/kanal" / k / "info.json", encoding="utf-8")).get("judul") or k
    except (OSError, ValueError):
        return k


def ambil(s, params: dict):
    """GET ke Analytics API; satu kali coba ulang bila server Google galat 5xx."""
    for coba in range(2):
        r = s.get(API, params=params)
        if r.status_code < 500 or coba:
            return r
        time.sleep(5)


def at(rows: list, t: float) -> float:
    return min(rows, key=lambda r: abs(r[0] - t))[1] if rows else 0.0


def jenis_lanjutan(n: list, bahasa: str) -> str:
    kal = [s.lower() for s in n[1:3]]
    if any(re.search(AKSI[bahasa], s) for s in kal):
        return "aksi"
    if any(re.search(KET[bahasa], s) for s in kal):
        return "keterangan"
    return "-"


def kumpul() -> list[dict]:
    kini = dt.datetime.now(dt.timezone.utc)
    prof, nas = profil(), naskah()
    vid = []
    for f in glob.glob(str(H / "kantor-output/*/youtube.json")):
        try:
            j = json.load(open(f, encoding="utf-8"))
        except ValueError:
            continue
        if not j.get("id") or j.get("status") != "public" or not j.get("kanal"):
            continue
        try:
            t = dt.datetime.fromisoformat(str(j.get("published_at") or j.get("publish_at")).replace("Z", "+00:00"))
        except ValueError:
            continue
        umur = (kini - t).total_seconds() / 86400
        if 2 <= umur <= 30:
            p = prof.get(j["kanal"], {})
            vid.append({"id": j["id"], "kanal": j["kanal"], "judul": j.get("judul") or "", "tayang": t.date().isoformat(),
                        "bahasa": p.get("bahasa") or "id", "status_kanal": p.get("status") or "",
                        "naskah": nas.get(norm(j.get("judul")), [])})
    akhir = (dt.date.today() - dt.timedelta(days=1)).isoformat()
    mulai = (dt.date.today() - dt.timedelta(days=32)).isoformat()
    sesi = {}
    for v in vid:
        k = v["kanal"]
        try:
            s = sesi.setdefault(k, publish.session(k))
            r = ambil(s, {"ids": "channel==MINE", "startDate": mulai, "endDate": akhir, "metrics":
                                   "views,averageViewPercentage", "filters": f"video=={v['id']}"})
            r.raise_for_status()
            baris = (r.json().get("rows") or [[0, 0]])[0]
            v["views"], v["retensi"] = int(baris[0]), float(baris[1])
            v["kurva"] = []
            if v["views"] >= 100:
                r = ambil(s, {"ids": "channel==MINE", "startDate": mulai, "endDate": akhir,
                                       "dimensions": "elapsedVideoTimeRatio", "metrics": "audienceWatchRatio",
                                       "filters": f"video=={v['id']}"})
                if r.ok:
                    v["kurva"] = r.json().get("rows") or []
        except Exception as g:  # satu channel gagal tidak menghentikan laporan
            print("gagal", v["id"], g, file=sys.stderr)
            v["views"], v["retensi"], v["kurva"] = None, None, []
    return [v for v in vid if v["views"] is not None]


def laporan(vid: list[dict], hari: str) -> tuple[str, str]:
    out = [f"# Kurva retensi mingguan — {hari}", "",
           "Dibuat otomatis oleh `kantor-pipeline/kurva_mingguan.py` dari YouTube Analytics (video tayang 2–30 hari lalu).",
           "Bertahan = penonton tersisa dibanding awal (bisa >1 karena tontonan ulang). **Sisa 10→30%** = bagian penonton",
           "yang bertahan dari detik-detik awal sampai 30% video (kalimat 2–4); ini penentu utama views di data kalibrasi 18 Nov.",
           "Lanjutan = jenis kalimat 2–3: *aksi* (Tapi/Lalu/Padahal…) atau *keterangan* (Ini X/Namanya/Tahun…).", ""]
    cek_aksi = cek_ket = 0
    n_aksi = n_ket = 0
    for k in sorted({v["kanal"] for v in vid}, key=lambda k: -sum(x["views"] for x in vid if x["kanal"] == k)):
        r = sorted([v for v in vid if v["kanal"] == k], key=lambda v: -v["views"])
        med = st.median(v["views"] for v in r)
        jeda = " (jeda)" if r[0]["status_kanal"] == "jeda" else ""
        out += [f"## {nama_kanal(k)}{jeda} · {len(r)} video · median {ribu(med)} views", "",
                "| Views | Retensi | 10% | 30% | 95% | Sisa 10→30% | Lanjutan | Judul |", "|---:|---:|---:|---:|---:|---:|---|---|"]
        for v in r:
            K = v["kurva"]
            j = jenis_lanjutan(v["naskah"], v["bahasa"]) if v["naskah"] else "?"
            if K:
                sisa = at(K, .3) / max(.01, at(K, .1))
                kol = f"{at(K, .1):.2f} | {at(K, .3):.2f} | {at(K, .95):.2f} | {sisa:.2f}"
            else:
                kol = "- | - | - | -"
            judul = v["judul"][:60].replace("|", "/")
            out.append(f"| {ribu(v['views'])} | {v['retensi']:.0f}% | {kol} | {j} | {judul} |")
            if len(r) >= 4 and j == "aksi":
                n_aksi += 1
                cek_aksi += v["views"] > med
            if len(r) >= 4 and j == "keterangan":
                n_ket += 1
                cek_ket += v["views"] < med
        out.append("")
    sisa_semua = [at(v["kurva"], .3) / max(.01, at(v["kurva"], .1)) for v in vid if v["kurva"]]
    ringkas = (f"Dugaan kalimat 2–3: lanjut-aksi {cek_aksi}/{n_aksi} di atas median channel; keterangan {cek_ket}/{n_ket} di bawah median. "
               f"Median sisa 10→30% semua video: {st.median(sisa_semua):.2f}." if sisa_semua else "Belum ada kurva yang cukup.")
    out += ["## Ringkasan dugaan", "", ringkas, "",
            "Catatan jujur: jumlah video per minggu kecil; anggap ini arah, bukan kepastian. Bandingkan dengan minggu sebelumnya.", ""]
    return "\n".join(out), ringkas


def main() -> None:
    hari = dt.date.today().isoformat()
    vid = kumpul()
    isi, ringkas = laporan(vid, hari)
    if "--kering" in sys.argv:
        print(isi)
        return
    (TARI / "analisis").mkdir(parents=True, exist_ok=True)
    (TARI / "analisis" / f"kurva-{hari}.md").write_text(isi, encoding="utf-8")
    pel = TARI / "pelajaran.md"
    if pel.is_file() and f"kurva-{hari}.md" not in pel.read_text(encoding="utf-8"):
        with pel.open("a", encoding="utf-8") as f:
            f.write(f"| {hari} | {ringkas} | analisis/kurva-{hari}.md | otomatis, tunggu tinjauan Tari |\n")
    print(f"kurva_mingguan: {len(vid)} video, laporan analisis/kurva-{hari}.md")
    try:
        analisis_tari(hari)
    except Exception as e:  # analisis agen gagal tidak boleh membatalkan laporan angka
        print(f"analisis Tari gagal: {e}")


def analisis_tari(hari: str) -> None:
    """Tari membaca laporan kurva minggu ini (skill yt-retention; yt-audit tiap Kamis pertama bulan) → maks 3 usulan upgrade
    berbasis data (jam tayang, hook/kalimat 2–4, judul & thumbnail, video panjang vs Short, topik) → Discord untuk ✅/❌ Bos."""
    import re
    import produksi as p
    audit = dt.date.fromisoformat(hari).day <= 7
    lalu = sorted((TARI / "analisis").glob("upgrade-*.md"))
    rel = f"catatan/analisis/upgrade-{hari}.md"
    p.working("tari", "Analisis upgrade mingguan")
    r = p.ask("tari", f"""ANALISIS UPGRADE MINGGUAN ({hari}) — channel aktif: {_daftar_kanal()}.
Pakai skill `yt-retention`{' dan `yt-audit` (audit bulanan menyeluruh)' if audit else ''}. Bahan: `catatan/analisis/kurva-{hari}.md` (angka asli
YouTube Analytics minggu ini){', laporan minggu lalu `catatan/analisis/' + lalu[-1].name + '`' if lalu else ''}, riwayat tayang `../yoga/catatan/`,
usulan yang berlaku `../raka/catatan/usulan/daftar.md`.
Jawab dengan data (jangan mengarang angka; sebut jumlah video tiap kesimpulan): (1) jam tayang mana yang lebih baik, (2) di detik
berapa penonton pergi & kenapa (kalimat 2–4), (3) video panjang: jam tonton, bab tempat penonton pergi, CTR thumbnail bila ada,
(4) Short → video panjang, (5) jenis cerita & pola judul yang menang, (6) ID vs EN, (7) progres monetisasi (jam tonton video panjang
menuju 4.000, subscriber), (8) apakah usulan yang berjalan membantu atau perlu dibatalkan.
Tulis `{rel}`: ringkasan angka, temuan, lalu **maksimal 3 usulan upgrade** (masing-masing: apa yang diubah, untuk agen siapa,
bukti, cara mengukur minggu depan).
Lalu tulis PESAN DISCORD untuk Bos (≤ 1.500 karakter, sopan & ringkas, sebut 3 usulan bernomor, minta Bos membalas ✅/❌ per nomor) di antara:
===PESAN BOS===
...
===SELESAI===""", [konf.TIM / "yoga/catatan", konf.TIM / "raka/catatan"])
    m = re.search(r"===PESAN BOS===\s*(.+?)\s*===SELESAI===", r, re.S)
    f = konf.TIM / "tari" / rel
    p.dc.result("tari", f"📈 Analisis upgrade mingguan · {hari}", "tunggu", (m.group(1).strip() if m else r.strip()[-1500:])[:3900],
                [], [f] if f.is_file() else [])
    p.done("tari", "Analisis upgrade mingguan dikirim ke Bos")


if __name__ == "__main__":
    main()
