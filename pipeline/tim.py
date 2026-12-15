"""tim.py — tugas & rapat yang diperintahkan Raka (manajer) atau Bos lewat panel.

  tim.py tugas <staf> "<instruksi>" [--kanal <id>] [--jenis riset-jam] [--dari "<permintaan asal>"]
  tim.py rapat "<topik>" [--peserta dimas,tari,yoga] [--dari "<permintaan asal>"]

Alur tugas: Raka menyampaikan tugas di #aktivitas → karyawan mengerjakan di ruang kerjanya (skill & pencarian web,
menulis hanya ke catatan/ miliknya) → kartu hasil di channel karyawan → Raka membaca hasil, menindaklanjuti (mis.
memperbarui Profil Channel lewat `kantor kanal atur`), lalu melapor ke Bos (#raka｜manajer + chat kantor).
Rapat: tiap peserta bergiliran memberi masukan (melihat masukan sebelumnya) → Raka menyimpulkan keputusan & tindak lanjut.

Pengaman: kedalaman perintah berantai dibatasi (KANTOR_KEDALAMAN) agar tugas tidak memicu tugas tanpa henti.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import subprocess
import sys
import time

import konfigurasi as konf  # noqa: E402

sys.path.insert(0, str(konf.KODE_CHAT))
import kantor_chat as kc  # noqa: E402

import discord_out as dc  # noqa: E402
import kanal  # noqa: E402
import kuota  # noqa: E402
import pemakaian  # noqa: E402

S = kc.BY_ID  # kunci = id karyawan (raka, dimas, …)
TEAM = konf.TIM
TIMEOUT = 1200
KEDALAMAN = int(os.environ.get("KANTOR_KEDALAMAN", "0"))


def log(msg: str) -> None:
    print(f"[{dt.datetime.now():%H:%M:%S}] {msg}", flush=True)


dc.set_logger(log)


def say(nama: str, teks: str, channel: str = "aktivitas") -> None:
    log(f"💬 {nama.title()}: {teks}")
    dc.say(nama, teks, channel=channel)
    kc.jurnal(nama, teks)


def konteks_kanal() -> str:
    try:
        return kanal.tulis_ringkasan()[:5000]
    except Exception as e:
        return f"(profil channel tidak terbaca: {e})"


def jalankan(nama: str, prompt: str, mode: str, timeout: int = TIMEOUT) -> str:
    """Satu giliran kerja karyawan lewat claude -p di ruang kerjanya; kembalikan balasan akhir."""
    staff = S[nama]
    system = kc.build_system(staff) + f"\n\n## {mode}\n"
    cmd, workdir = kc.build_cmd(staff, system, kc.work_context(staff) + prompt)
    env = dict(os.environ, KANTOR_KEDALAMAN=str(KEDALAMAN + 1))
    label = {"MODE TUGAS": "Mengerjakan tugas dari Raka", "MODE RAPAT": "Ikut rapat tim",
             "MODE TINDAK LANJUT": "Menindaklanjuti hasil tim", "MODE MEMIMPIN RAPAT": "Menyimpulkan rapat"}
    kc.office_event({"type": "agent_working", "agentId": staff.id, "status": label.get(mode.split(".")[0], "Bekerja"), "silent": True})
    kabari = lambda m: say("raka", m, channel="raka｜manajer")  # noqa: E731
    try:
        for _ in range(4):  # kuota habis → tunggu reset, lalu ulangi giliran ini saja (tugas/rapat tidak batal)
            t0 = time.time()
            try:
                proc = subprocess.run(cmd, cwd=workdir, capture_output=True, text=True, timeout=timeout, env=env)
                data = json.loads(proc.stdout)
                pemakaian.catat_claude(staff.name, data, "tugas")
            except subprocess.TimeoutExpired:
                raise RuntimeError(f"{staff.name} kehabisan waktu ({timeout // 60} menit)")
            except json.JSONDecodeError:
                teks = proc.stderr[-300:] or proc.stdout[-300:]
                if kuota.adalah_limit(teks) and kuota.tunggu(teks, staff.name, log, kabari):
                    continue
                raise RuntimeError(f"{staff.name}: keluaran tidak valid {proc.stderr[-300:]}")
            if data.get("is_error"):
                teks = str(data.get("result") or data.get("subtype"))
                if kuota.adalah_limit(teks) and kuota.tunggu(teks, staff.name, log, kabari):
                    continue
                raise RuntimeError(f"{staff.name}: {teks[:300]}")
            break
        else:
            raise RuntimeError(f"{staff.name}: kuota Claude masih habis setelah beberapa kali menunggu")
    finally:
        kc.office_event({"type": "agent_completed", "agentId": staff.id, "result": "selesai", "silent": True})
    log(f"   {staff.name} selesai dalam {time.time() - t0:.0f} dtk")
    return (data.get("result") or "").strip()


def ambil(teks: str, kunci: str) -> str | None:
    m = re.search(rf"^\s*\**{kunci}\**\s*:\s*(.+)$", teks, re.M | re.I)
    return m.group(1).strip().strip("*`").strip() if m else None


def lapor_raka(ringkasan: str, dari: str) -> None:
    """Raka menindaklanjuti hasil (boleh memakai perintah `kantor`), lalu melapor ke Bos."""
    prompt = (
        f"=== PROFIL CHANNEL ===\n{konteks_kanal()}\n\n"
        f"Permintaan asal: {dari or '(inisiatif tim)'}\n\nHASIL YANG MASUK:\n{ringkasan}\n\n"
        "Tindak lanjuti hasil ini sesuai permintaan asal. Bila hasilnya berupa keputusan/rekomendasi yang sudah jelas "
        "diminta Bos (mis. 'isi jadwal', 'atur jam tayang'), TERAPKAN sendiri dengan perintah `kantor kanal atur …` lalu "
        "cek dengan `kantor kanal lihat …`. Bila butuh keputusan Bos (mis. mengaktifkan channel yang belum diminta, "
        "biaya, perubahan besar), JANGAN terapkan — ajukan ke Bos. Jangan memberi tugas/rapat baru kecuali memang perlu.\n\n"
        "Lalu tulis laporan untuk Bos (bahasa santai, maks 120 kata): apa hasilnya, apa yang sudah kamu terapkan, "
        "apa yang perlu keputusan Bos. Tulis HANYA isi laporannya."
    )
    try:
        teks = jalankan("raka", prompt, "MODE TINDAK LANJUT. Kamu manajer yang menindaklanjuti hasil kerja tim.", 600)
    except Exception as e:
        teks = f"Bos, hasilnya sudah masuk tapi saya gagal menindaklanjuti otomatis ({e}). Ringkasnya: {ringkasan[:400]}"
    say("raka", teks, channel="raka｜manajer")
    try:
        kc.reply(kc.MANAGER, teks)
    except Exception:
        pass


# ------------------------------------------------------------------ tugas
def tugas(nama: str, instruksi: str, kid: str | None, jenis: str | None, dari: str) -> int:
    staff = S[nama]
    tid = dt.datetime.now().strftime("%Y%m%d-%H%M")
    p = kanal.baca(kid) if kid else None
    say("raka", f"{staff.name}, ada tugas{' untuk channel ' + p['nama'] if p else ''}: {instruksi}")
    format_akhir = "Tutup balasan dengan baris `RINGKASAN: <1–3 kalimat hasil utama>`."
    if jenis == "riset-jam":
        t = p["target"]
        format_akhir = (
            f"Tutup balasan dengan baris-baris PERSIS ini:\nJAM_WIB: <HH:MM jam tayang terbaik dalam WIB>\n"
            f"JAM_LOKAL: <jam yang sama di zona penonton ({t['zona']}), mis. '19:00 EST'>\n"
            "ALASAN: <2–4 kalimat: kapan penonton target aktif, sumber/data yang dipakai, hari terbaik bila ada>\n"
            "RINGKASAN: <1 kalimat>")
    prompt = (
        f"=== PROFIL CHANNEL ===\n{konteks_kanal()}\n\n"
        f"TUGAS dari Raka (manajer){' — permintaan Bos: ' + dari if dari else ''}:\n{instruksi}\n\n"
        + (f"Channel yang dimaksud: {p['nama']} · target {p['target']['negara']} ({p['target']['zona']}) · penonton "
           f"{p['target']['penonton']} · bahasa {p['bahasa']}.\n" if p else "")
        + f"Kerjakan dengan skill & pencarian web bila perlu (utamakan data/sumber tepercaya, sebutkan sumbernya). Simpan "
        f"hasil lengkap ke `catatan/tugas/{tid}.md`.\n{format_akhir}"
    )
    try:
        hasil = jalankan(nama, prompt, "MODE TUGAS. Kamu mengerjakan tugas dari manajer, bukan chat. Kerjakan sampai selesai.")
    except Exception as e:
        dc.result(nama, "Tugas gagal", "ditolak", str(e)[:500])
        say(nama, f"Raka, maaf tugasnya gagal: {e}")
        return 1
    ringkas = ambil(hasil, "RINGKASAN") or hasil[-400:]
    fields = []
    if jenis == "riset-jam" and kid:
        jam, lokal, alasan = ambil(hasil, "JAM_WIB"), ambil(hasil, "JAM_LOKAL"), ambil(hasil, "ALASAN")
        try:
            kanal.ubah(kid, {"riset_jam.rekomendasi": jam, "riset_jam.jam_lokal": lokal or "", "riset_jam.alasan": alasan or ringkas,
                             "riset_jam.oleh": staff.name}, oleh=staff.name)
            fields = [("Rekomendasi", f"{jam} WIB · {lokal or '-'}")]
        except Exception as e:
            ringkas += f" (rekomendasi tidak tersimpan otomatis: {e})"
    dc.result(nama, f"Tugas: {instruksi[:80]}", "ok", ringkas[:900], fields)
    say(nama, f"Raka, tugasnya beres. {ringkas}")
    if KEDALAMAN < 2:
        lapor_raka(f"Dari {staff.name} ({staff.jabatan}):\n{hasil[-3000:]}", dari or instruksi)
    return 0


# ------------------------------------------------------------------ rapat
def rapat(topik: str, peserta: list[str], dari: str) -> int:
    nama_peserta = ", ".join(S[n].name for n in peserta)
    say("raka", f"📋 Rapat dimulai: **{topik}**. Peserta: {nama_peserta}. Silakan masukan masing-masing, singkat dan sesuai bidang ya.")
    notulen: list[str] = []
    for n in peserta:
        prompt = (
            f"=== PROFIL CHANNEL ===\n{konteks_kanal()}\n\n"
            f"RAPAT yang dipimpin Raka. Topik: {topik}\n{'Permintaan Bos: ' + dari if dari else ''}\n\n"
            "Masukan peserta sebelumnya:\n" + ("\n".join(notulen) or "(kamu yang pertama)") + "\n\n"
            f"Beri masukanmu sebagai {S[n].name} ({S[n].jabatan}): usulan konkret sesuai bidangmu, tanggapi rekan bila perlu. "
            "Boleh cek data/sumber singkat. Maks 120 kata, gaya rekan kerja di rapat. Tulis HANYA masukannya.")
        try:
            teks = jalankan(n, prompt, "MODE RAPAT. Kamu peserta rapat tim.", 600)
        except Exception as e:
            teks = f"(tidak bisa ikut: {e})"
        notulen.append(f"- {S[n].name} ({S[n].jabatan}): {teks}")
        say(n, teks)
    isi = "\n".join(notulen)
    prompt = (
        f"=== PROFIL CHANNEL ===\n{konteks_kanal()}\n\nKamu memimpin rapat. Topik: {topik}\n"
        f"{'Permintaan Bos: ' + dari if dari else ''}\n\nMasukan peserta:\n{isi}\n\n"
        "Simpulkan rapat dalam format:\nKEPUTUSAN:\n- …\nTINDAK LANJUT:\n- <siapa>: <apa>\nPERLU KEPUTUSAN BOS:\n- … (atau '-')\n"
        "Bila keputusannya sudah jelas diminta Bos (mis. isi jadwal/jam tayang), terapkan dengan `kantor kanal atur …`. "
        "Maks 180 kata. Tulis HANYA kesimpulannya.")
    try:
        kesimpulan = jalankan("raka", prompt, "MODE MEMIMPIN RAPAT. Simpulkan dan tindak lanjuti.", 600)
    except Exception as e:
        kesimpulan = f"(kesimpulan gagal dibuat: {e})"
    say("raka", f"📋 Kesimpulan rapat **{topik}**:\n{kesimpulan}")
    f = TEAM / "raka/catatan/rapat" / f"{dt.date.today().isoformat()}-{re.sub(r'[^a-z0-9]+', '-', topik.lower())[:50].strip('-')}.md"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(f"# Rapat: {topik}\n\nTanggal: {dt.datetime.now():%Y-%m-%d %H:%M} · Peserta: Raka, {nama_peserta}\n"
                 f"Permintaan: {dari or '-'}\n\n## Masukan\n{isi}\n\n## Kesimpulan\n{kesimpulan}\n", encoding="utf-8")
    teks = f"Bos, rapat **{topik}** selesai.\n{kesimpulan}"
    dc.say("raka", teks, channel="raka｜manajer")
    try:
        kc.reply(kc.MANAGER, teks)
    except Exception:
        pass
    return 0


def main() -> int:
    import lisensi
    try:
        lisensi.wajib("tugas/rapat tim")
    except lisensi.TidakAktif as e:
        print(e)
        return 4
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("tugas")
    a.add_argument("staf", choices=[n for n in S if n != "raka"])
    a.add_argument("instruksi")
    a.add_argument("--kanal")
    a.add_argument("--jenis", choices=["riset-jam"])
    a.add_argument("--dari", default="")
    b = sub.add_parser("rapat")
    b.add_argument("topik")
    b.add_argument("--peserta", default="dimas,sekar,yoga,tari")
    b.add_argument("--dari", default="")
    x = ap.parse_args()
    if x.cmd == "tugas":
        return tugas(x.staf, x.instruksi, x.kanal, x.jenis, x.dari)
    peserta = [n.strip().lower() for n in x.peserta.split(",") if n.strip().lower() in S and n.strip().lower() != "raka"]
    return rapat(x.topik, peserta or ["dimas", "sekar", "yoga", "tari"], x.dari)


if __name__ == "__main__":
    sys.exit(main())
