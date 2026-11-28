import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// The API is served from the same origin (/api): Vite proxies it in development
// and nginx does the same in Docker, so no CORS setup is needed.
export default defineConfig({
  plugins: [react()],
  server: {
    proxy: { '/api': 'http://127.0.0.1:8000' },
  },
})
