import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// Сайт публикуется на GitHub Pages в подпапке (/Igor/), поэтому пути относительные,
// а маршруты — через # (HashRouter): так любая страница открывается по прямой ссылке.
export default defineConfig({
  base: './',
  plugins: [react()],
  server: { fs: { allow: ['..'] } },
  build: { chunkSizeWarningLimit: 900 },
})
