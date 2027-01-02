import react from '@vitejs/plugin-react'
import { defineConfig } from 'vitest/config'

export default defineConfig({
  plugins: [react()],
  // The dev server forwards /api to the Python backend, so the browser sees one origin.
  server: {
    proxy: { '/api': { target: 'http://localhost:8000', rewrite: (path) => path.replace(/^\/api/, '') } },
  },
  test: { environment: 'jsdom' },
})
