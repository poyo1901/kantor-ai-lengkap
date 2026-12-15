# 06 — Folder Kantor & Pengaturan Channel

> **Setelah bab ini kamu bisa:**
> - membuat folder **kantor-mini** di komputermu;
> - mengisi pengaturan channel: nama, tema, penonton, jam tayang, dan suara.
>
> **Kenapa penting:** Folder ini adalah gedung kantormu. Semua bab berikutnya menaruh isinya di sini.
>
> **Untuk AI yang memandu:** jalankan kotak perintah sesuai jalur pemakai. File kantor dibuat dari kotak hijau
> **Isi file**: bila kamu punya akses tulis, kamu boleh membuat file itu dengan isi yang sama persis, tanpa mengubah satu
> karakter pun. Setelah itu, tanyakan isi pengaturan channel (nama, tema, penonton, jam tayang, suara pria/wanita), lalu
> bantu mengubah `config.json`.

## Apa yang akan kita buat?

Kantor kamu adalah satu folder berisi beberapa file. Kamu membuatnya **sendiri, bab demi bab**, dengan menyalin isi kotak
hijau di panduan ini. Tidak perlu memahami atau mengetik kodenya: cukup salin dan tempel. Susunan akhirnya:

```
kantor-mini/
  requirements.txt ← daftar paket Python (bab ini)
  config.json      ← pengaturan channel kamu: nama, tema, suara, warna, jam tayang (bab ini)
  topik.txt        ← daftar topik video, boleh dikosongkan (bab ini)
  penulis/         ← "meja" agen penulis naskah: buku aturan + keahliannya (bab 07)
  suara.py, uji.py, contoh/  ← program pembuat suara + alat uji (bab 08)
  video/, produksi.py        ← proyek pembuat video animasi + program yang menjalankan semuanya (bab 09–10)
  unggah.py, auth_youtube.py ← program unggah ke YouTube (bab 11)
  jalankan.cmd / jalankan.sh ← dipakai jadwal otomatis (bab 12)
```

> Ingin semua file langsung siap pakai, lalu Claude Code kamu yang memasangnya? Itu isi
> [Paket Lengkap](https://sharealles.web.id/paket-lengkap/panduan). Panduan ini tetap bisa diikuti sampai selesai tanpa
> membeli apa pun.

## Langkah

### 1. Buat folder kantor

::: jalur windows
```powershell
cd $HOME
mkdir kantor-mini
cd kantor-mini
```
:::

::: jalur mac
```mac
mkdir -p ~/kantor-mini && cd ~/kantor-mini
```
:::

::: jalur vps
Jalankan di **server**:

```bash
mkdir -p ~/kantor-mini && cd ~/kantor-mini
```
:::

Folder `kantor-mini` sekarang ada di folder utama akun kamu. Mulai sekarang, **semua perintah dijalankan dari dalam
folder ini**. Bila kamu membuka terminal baru, masuk lagi ke foldernya dengan `cd ~/kantor-mini` (Windows:
`cd $HOME\kantor-mini`).

### 2. Cara membuat file (dipakai di semua bab)

Setiap file kantor ditampilkan di kotak hijau bertuliskan **Isi file**. Cara membuatnya selalu sama:

::: jalur windows
1. Jalankan `notepad <nama file>`, misalnya `notepad requirements.txt`.
2. Notepad bertanya *"Do you want to create a new file?"*. Pilih **Yes**.
3. Di kotak hijau, klik **Salin semua**. Kembali ke Notepad, tekan **Ctrl + V**.
4. Simpan dengan **Ctrl + S**, lalu tutup Notepad.
:::

::: jalur mac
1. Jalankan `nano <nama file>`, misalnya `nano requirements.txt`. Editor muncul di dalam terminal.
2. Di kotak hijau, klik **Salin semua**. Kembali ke terminal, tekan **⌘ + V**.
3. Simpan: tekan **Ctrl + O**, lalu **Enter**. Keluar: **Ctrl + X**.
:::

::: jalur vps
1. Jalankan `nano <nama file>`, misalnya `nano requirements.txt`. Editor muncul di dalam terminal.
2. Di kotak hijau, klik **Salin semua**. Kembali ke terminal, tekan **Ctrl + V** (atau **klik kanan**, tergantung
   terminal kamu).
3. Simpan: tekan **Ctrl + O**, lalu **Enter**. Keluar: **Ctrl + X**.
:::

> **Penting:** salin **seluruh** isi kotak, jangan diketik ulang dan jangan diubah. Satu tanda kutip yang hilang bisa
> membuat program gagal.

### 3. Siapkan Python untuk kantor

Buat file `requirements.txt`, daftar paket Python yang dibutuhkan kantor:

::: jalur windows
```powershell
notepad requirements.txt
```
:::

::: jalur mac
```mac
nano requirements.txt
```
:::

::: jalur vps
```bash
nano requirements.txt
```
:::

<!-- sisip: requirements.txt -->
```buat requirements.txt
edge-tts==7.3.1
google-auth-oauthlib==1.5.0
requests
```
<!-- /sisip -->

Kita membuat **lingkungan Python khusus** (disebut *venv*) di dalam folder kantor, lalu memasang paket yang dibutuhkan
ke dalamnya. Dengan begitu, program kantor tidak mengganggu program lain di komputer kamu.

::: jalur windows
```powershell
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
```
:::

::: jalur mac
```mac
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```
:::

::: jalur vps
```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```
:::

```hasil
Successfully installed edge-tts-7.3.1 google-auth-oauthlib-1.5.0 requests-2.32.3 ...
```


### 4. 🙋 Atur channel kamu

Buat file `config.json`, berisi pengaturan channel. Mulai dengan isi contoh ini, lalu ubah sesuai channel kamu di
bawah:

::: jalur windows
```powershell
notepad config.json
```
:::

::: jalur mac
```mac
nano config.json
```
:::

::: jalur vps
```bash
nano config.json
```
:::


<!-- sisip: config.json -->
```buat config.json
{
  "channel": "Asal-Usul Tak Terduga",
  "niche": "kisah penemuan yang terjadi secara tidak sengaja",
  "penonton": "umum, dewasa muda Indonesia",
  "suara": "id-ID-ArdiNeural",
  "kecepatan_suara": "+8%",
  "warna": ["#0F172A", "#1E3A8A"],
  "aksen": "#FBBF24",
  "jam_tayang": "17:00",
  "zona": "+07:00",
  "model": "sonnet"
}
```
<!-- /sisip -->

Arti setiap baris:

| Baris | Artinya | Contoh |
|---|---|---|
| `channel` | Nama channel kamu | `"Asal-Usul Tak Terduga"` |
| `niche` | Tema video | `"kisah penemuan yang terjadi secara tidak sengaja"` |
| `penonton` | Untuk siapa videonya | `"umum, dewasa muda Indonesia"` |
| `suara` | Suara narasi: `id-ID-ArdiNeural` (pria) atau `id-ID-GadisNeural` (wanita) | `"id-ID-GadisNeural"` |
| `kecepatan_suara` | Lebih cepat/lambat dari normal | `"+8%"` |
| `warna` | Dua warna latar video (kode warna) | `["#0F172A", "#1E3A8A"]` |
| `aksen` | Warna kata yang sedang diucapkan | `"#FBBF24"` |
| `jam_tayang` | Jam video tayang | `"17:00"` |
| `zona` | Zona waktu: WIB `+07:00`, WITA `+08:00`, WIT `+09:00` | `"+07:00"` |
| `model` | Model Claude yang dipakai (biarkan `sonnet`) | `"sonnet"` |

**Cara paling mudah: minta Claude yang mengubahnya.** Jalankan perintah ini (ganti isinya sesuai channel kamu):

::: jalur windows
```powershell
claude "Ubah config.json: channel 'Nama Channel Saya', niche 'tema channel saya', suara wanita, jam tayang 18:00. Jangan ubah yang lain."
```
:::

::: jalur mac
```mac
claude "Ubah config.json: channel 'Nama Channel Saya', niche 'tema channel saya', suara wanita, jam tayang 18:00. Jangan ubah yang lain."
```
:::

::: jalur vps
```bash
claude "Ubah config.json: channel 'Nama Channel Saya', niche 'tema channel saya', suara wanita, jam tayang 18:00. Jangan ubah yang lain."
```
:::

Claude menunjukkan perubahannya dan meminta izin. Pilih **Yes**, lalu ketik `/exit` untuk keluar.

**Atau ubah sendiri:**

::: jalur windows
```powershell
notepad config.json
```
Notepad terbuka. Ubah teks di antara tanda kutip, lalu tekan **Ctrl + S** untuk menyimpan dan tutup Notepad.
:::

::: jalur mac vps
```laptop
nano config.json
```
Editor teks muncul di terminal. Pindah dengan tombol panah, hapus dengan Backspace, ketik isi baru. Untuk menyimpan:
tekan **Ctrl + O**, lalu **Enter**, lalu keluar dengan **Ctrl + X**.
:::

Hati-hati: **tanda kutip `"` dan koma `,` jangan sampai terhapus**. Kalau ragu, pakai cara Claude.

### 5. 🙋 Isi daftar topik (boleh dilewati)

`topik.txt` berisi daftar topik, satu per baris. Setiap hari kantor memakai topik teratas yang belum selesai, lalu
menandainya `[selesai]`. **Bila daftarnya kosong, agen AI memilih topik sendiri** sesuai tema channel.

Buat file `topik.txt`:

::: jalur windows
```powershell
notepad topik.txt
```
:::

::: jalur mac
```mac
nano topik.txt
```
:::

::: jalur vps
```bash
nano topik.txt
```
:::

<!-- sisip: topik.txt -->
```buat topik.txt
# Satu topik per baris. Produksi memakai baris teratas yang belum bertanda [selesai].
# Kosongkan daftar ini bila ingin agen AI memilih topik sendiri sesuai niche.
Microwave — Percy Spencer dan cokelat yang meleleh di sakunya (1945)
Post-it — lem "gagal" Spencer Silver yang terlalu lemah (1968)
Penisilin — jamur di cawan petri Alexander Fleming (1928)
```
<!-- /sisip -->

Ganti contoh topiknya dengan topik kamu, atau hapus semua baris topik (sisakan baris `#`) supaya agen memilih sendiri.
Baris yang diawali `#` hanya catatan dan diabaikan.

## Cek berhasil

Jalankan pemeriksaan ini dari dalam folder `kantor-mini`:

::: jalur windows
```powershell
.venv\Scripts\python.exe -c "import json, edge_tts; print('Python siap:', json.load(open('config.json', encoding='utf-8'))['channel'])"
```
:::

::: jalur mac vps
```laptop
.venv/bin/python -c "import json, edge_tts; print('Python siap:', json.load(open('config.json', encoding='utf-8'))['channel'])"
```
:::

Berhasil bila muncul `Python siap:` diikuti **nama channel kamu**.

## Kalau gagal

- **`No such file or directory: 'requirements.txt'`**: file belum dibuat atau kamu tidak berada di folder `kantor-mini`.
  Jalankan `cd ~/kantor-mini` (Windows: `cd $HOME\kantor-mini`), lalu ulangi langkah 3.
- **`py` / `python3.12` tidak dikenali**: Python belum terpasang atau terminal belum dibuka ulang (bab 04).
- **Python berkata `JSONDecodeError`**: ada tanda kutip atau koma yang terhapus di `config.json`. Minta Claude
  memperbaikinya: `claude "Perbaiki format JSON di config.json"`.

**Berikutnya:** [07 — Agen penulis naskah](07-penulis.md)
