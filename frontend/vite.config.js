import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import tailwindcss from '@tailwindcss/vite'
import path from 'path'
import { PrimeVueResolver } from '@primevue/auto-import-resolver'
import Components from 'unplugin-vue-components/vite'

// https://vite.dev/config/
export default defineConfig({
  plugins: [
    vue(),
    tailwindcss(),
    Components({
      resolvers: [
        PrimeVueResolver()
      ]
    }),
  ],
  build: {
    outDir: path.resolve(__dirname, '../dist'),
  },
  // Dev only (`npm run dev`): forward /api calls to Flask so the browser only
  // ever talks to the Vite server. Same origin = the jc_session cookie and the
  // backend's Origin check work exactly like production, with no CORS.
  // Run Flask on another port? `API_TARGET=http://127.0.0.1:5001 npm run dev`
  server: {
    proxy: {
      '/api': {
        target: process.env.API_TARGET || 'http://127.0.0.1:5000',
        changeOrigin: false, // keep Host as localhost:5173 so it matches Origin
      },
    },
  },
})
