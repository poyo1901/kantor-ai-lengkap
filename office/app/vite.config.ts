import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  build: { target: 'es2022' },  // App memakai top-level await (office.config.json opsional)
  server: {
    port: 3333,
    proxy: {
      '/api': {
        target: 'http://localhost:3334',
        rewrite: (p) => p.replace(/^\/api/, ''),
      },
      // Kantor AI: API panel web (web/kantor_api.py) — di belakang gerbang login yang sama
      '/kantor-api': {
        target: 'http://localhost:3500',
      },
      '/ws': {
        target: 'ws://localhost:3334',
        ws: true,
      },
    },
  },
})
