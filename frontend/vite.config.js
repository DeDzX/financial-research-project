import { defineConfig, loadEnv } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, '.', '')
  const backendUrl = env.VITE_API_BASE_URL || 'http://localhost:8000'
  const proxyOptions = { target: backendUrl, changeOrigin: true }

  return {
    plugins: [react(), tailwindcss()],
    server: {
      proxy: {
        '/health': proxyOptions,
        '/ask': proxyOptions,
        '/retrieve': proxyOptions,
        '/quant': proxyOptions,
        '/research': proxyOptions,
      },
    },
  }
})