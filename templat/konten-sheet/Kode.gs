/**
 * Kantor AI — penghubung Google Sheet "Content Pipeline - Riset Hook Caption".
 *
 * Cara memasang (sekali saja, di akun Google Bos sendiri):
 *  1. Buka Google Sheet-nya → menu Ekstensi → Apps Script.
 *  2. Hapus isi Kode.gs, tempel SELURUH isi berkas ini, klik Simpan.
 *  3. Klik Terapkan (Deploy) → Penerapan baru → jenis "Aplikasi web".
 *     Jalankan sebagai: Saya · Yang memiliki akses: Siapa saja → Terapkan → izinkan akses.
 *  4. Salin "URL aplikasi web" (diawali https://script.google.com/macros/s/…/exec).
 *  5. Simpan URL itu ke berkas  %USERPROFILE%\KantorAI\.kantor-sheets\webapp.txt
 * URL itu seperti kunci: siapa pun yang tahu bisa membaca & menambah baris. Jangan dibagikan.
 */

const TAB_BACA = ['Input_Brief', 'Prompt_Library'];
const TAB_OUTPUT = 'Output';

function _balas(obj) {
  return ContentService.createTextOutput(JSON.stringify(obj)).setMimeType(ContentService.MimeType.JSON);
}

function doGet(e) {
  try {
    const ss = SpreadsheetApp.getActive();
    const hasil = { ok: true };
    TAB_BACA.forEach(function (nama) {
      const sh = ss.getSheetByName(nama);
      hasil[nama] = sh ? sh.getDataRange().getDisplayValues() : [];
    });
    return _balas(hasil);
  } catch (err) {
    return _balas({ ok: false, pesan: String(err) });
  }
}

function doPost(e) {
  const kunci = LockService.getScriptLock();
  kunci.waitLock(30000);
  try {
    const data = JSON.parse(e.postData.contents);
    if (data.aksi !== 'tulis' || !data.baris) return _balas({ ok: false, pesan: 'aksi tidak dikenal' });
    const sh = SpreadsheetApp.getActive().getSheetByName(TAB_OUTPUT);
    if (!sh) return _balas({ ok: false, pesan: 'tab Output tidak ada' });
    const kepala = sh.getRange(1, 1, 1, sh.getLastColumn()).getValues()[0];
    // kolom diisi menurut NAMA judul kolom, jadi urutan kolom boleh diubah
    sh.appendRow(kepala.map(function (k) { const v = data.baris[k]; return v === undefined ? '' : v; }));
    return _balas({ ok: true, baris: sh.getLastRow() });
  } catch (err) {
    return _balas({ ok: false, pesan: String(err) });
  } finally {
    kunci.releaseLock();
  }
}
