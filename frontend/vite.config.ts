/// <reference types="vitest/config" />
import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    port: 5173,
    strictPort: true, // fail instead of silently switching to 5174 if 5173 is busy
    open: true, // open the app in your default browser when `npm run dev` starts
    proxy: {
      // React calls /api/... and Vite forwards it to Django.
      // The browser only ever talks to localhost:5173, so the httpOnly refresh cookie just works (no CORS).
      '/api': {
        target: 'http://127.0.0.1:8000',
        changeOrigin: true,
      },
    },
  },
  // Frontend tests (Phase 3): npm test. jsdom = a fake browser page, so components can render in Node.
  test: {
    environment: 'jsdom',
    setupFiles: './src/test/setup.ts',
  },
})
