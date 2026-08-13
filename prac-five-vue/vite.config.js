import { fileURLToPath, URL } from 'node:url'

import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import vueJsx from '@vitejs/plugin-vue-jsx'
import vueDevTools from 'vite-plugin-vue-devtools'

// https://vite.dev/config/
export default defineConfig({
  plugins: [
    vue(),
    vueJsx(),
    vueDevTools(),
  ],
  resolve: {
    alias: {
      '@': fileURLToPath(new URL('./src', import.meta.url)),
    },
  },
  server: {
    // 改为 5174，避免与测试前端 vue-app(5173) 端口冲突
    port: 5174,
    strictPort: true,
    proxy: {
      // 后端业务接口（Spring Boot 8081）
      '/api': {
        target: 'http://localhost:8081',
        changeOrigin: true,
      },
      '/user': {
        target: 'http://localhost:8081',
        changeOrigin: true,
      },
      '/uploads': {
        target: 'http://localhost:8081',
        changeOrigin: true,
      },
      // GeoServer 直连（8080），保留前端原有地图能力
      '/geoserver': {
        target: 'http://localhost:8080',
        changeOrigin: true,
      },
      // AI 对话服务（8001）
      '/agent': {
        target: 'http://localhost:8001',
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/agent/, '/api'),
      },
    },
  },
})
