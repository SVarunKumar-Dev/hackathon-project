/// <reference types="vitest/config" />
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

const backend = process.env.KAVAL_BACKEND_URL ?? 'http://localhost:8000'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  server: {
    // Matches KAVAL_CORS_ORIGINS in backend/.env.example (only needed without the proxy).
    port: 5173,
    // Same-origin in dev: no CORS needed.
    proxy: {
      '/v1': backend,
      '/health': backend,
      '/docs': backend,
      '/openapi.json': backend,
    },
  },
  test: {
    environment: 'jsdom',
    setupFiles: ['./src/test/setup.ts'],
    globals: false,
    restoreMocks: true,
  },
})
