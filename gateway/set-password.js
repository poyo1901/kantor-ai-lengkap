// Membuat/mengganti akun login Kantor AI. Jalankan di server:
//   node set-password.js
// Password diketik tersembunyi dan hanya disimpan sebagai hash scrypt.

import fs from 'node:fs'
import path from 'node:path'
import crypto from 'node:crypto'
import readline from 'node:readline'

const HOME = process.env.KANTOR_GW_HOME || path.join(process.env.HOME || '.', '.kantor-gateway')
fs.mkdirSync(HOME, { recursive: true, mode: 0o700 })

function ask(question, hidden = false) {
  return new Promise(resolve => {
    const rl = readline.createInterface({ input: process.stdin, output: process.stdout, terminal: true })
    if (hidden) {
      rl._writeToOutput = s => { if (s.includes(question)) rl.output.write(s); else rl.output.write('') }
    }
    rl.question(question, answer => { rl.close(); if (hidden) process.stdout.write('\n'); resolve(answer) })
  })
}

const user = (await ask('Nama pengguna: ')).trim()
if (!user) { console.error('Nama pengguna wajib diisi.'); process.exit(1) }
const pw1 = await ask('Kata sandi (min. 12 karakter): ', true)
if (pw1.length < 12) { console.error('Kata sandi terlalu pendek.'); process.exit(1) }
const pw2 = await ask('Ulangi kata sandi: ', true)
if (pw1 !== pw2) { console.error('Kata sandi tidak sama.'); process.exit(1) }

const salt = crypto.randomBytes(16)
const hash = crypto.scryptSync(pw1, salt, 64)
fs.writeFileSync(path.join(HOME, 'credentials.json'), JSON.stringify({ user, salt: salt.toString('hex'), hash: hash.toString('hex') }), { mode: 0o600 })
console.log(`Akun "${user}" tersimpan dan langsung berlaku.`)
