/// <reference types="vitest/config" />
import react from '@vitejs/plugin-react'
import { defineConfig, loadEnv, type Plugin } from 'vite'

const backend = process.env.KAVAL_BACKEND_URL ?? 'http://localhost:8000'

/**
 * Strict Content-Security-Policy for the production dashboard only. It is a <meta> tag so
 * it covers the dashboard page and not Swagger (/docs, served by the backend). Dev is left
 * alone because Vite's hot reload uses an inline script. The admin token is kept in
 * localStorage, so blocking injected scripts matters. frame-ancestors cannot be set in a
 * meta tag; Hosting sends X-Frame-Options: DENY for that.
 */
function contentSecurityPolicy(apiBaseUrl: string): Plugin {
  let apiOrigin = ''
  try {
    apiOrigin = apiBaseUrl ? new URL(apiBaseUrl).origin : ''
  } catch {
    apiOrigin = ''
  }
  const policy = [
    "default-src 'self'",
    "script-src 'self'",
    "style-src 'self'",
    "font-src 'self'",
    "img-src 'self' data:",
    `connect-src 'self'${apiOrigin ? ` ${apiOrigin}` : ''}`,
    "object-src 'none'",
    "base-uri 'none'",
    "form-action 'self'",
  ].join('; ')
  return {
    name: 'kaval-csp',
    apply: 'build',
    transformIndexHtml: () => [
      { tag: 'meta', attrs: { 'http-equiv': 'Content-Security-Policy', content: policy }, injectTo: 'head-prepend' },
    ],
  }
}

// https://vite.dev/config/
export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), 'VITE_')
  return {
    plugins: [react(), contentSecurityPolicy(env.VITE_API_BASE_URL ?? '')],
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
  }
})
