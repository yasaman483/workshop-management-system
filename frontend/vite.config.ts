import react from '@vitejs/plugin-react'
import { defineConfig, loadEnv } from 'vite'

// https://vite.dev/config/
export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), '')
  const target = process.env.API_PROXY_TARGET || env.API_PROXY_TARGET || 'http://localhost:8000'
  const proxy = Object.fromEntries(
    ['/auth', '/workshops', '/media', '/vehicles', '/vehicle-brands'].map((path) => [path, { target, changeOrigin: true }]),
  )
  return {
    plugins: [react()],
    server: { proxy },
    preview: { proxy },
  }
})
