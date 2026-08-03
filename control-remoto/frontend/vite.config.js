import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    // En desarrollo el backend corre aparte: `uvicorn app.main:app --port 8000`
    proxy: { '/api': 'http://127.0.0.1:8000' },
  },
})
