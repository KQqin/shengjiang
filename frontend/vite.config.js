import { fileURLToPath, URL } from 'node:url'
import path from 'node:path'
import fs from 'node:fs'

import { defineConfig } from 'vite'
import Uni from '@uni-helper/plugin-uni'

const sharedRoot = fileURLToPath(new URL('../shared', import.meta.url))

function sharedStaticPlugin() {
  return {
    name: 'shared-static-fallback',
    configureServer(server) {
      server.middlewares.use((req, res, next) => {
        const url = req.url?.split('?')[0] || ''
        if (!url.startsWith('/shared/')) return next()
        const rel = decodeURIComponent(url.slice('/shared/'.length))
        const filePath = path.join(sharedRoot, rel)
        if (!filePath.startsWith(sharedRoot) || !fs.existsSync(filePath) || fs.statSync(filePath).isDirectory()) {
          return next()
        }
        res.setHeader('Content-Type', filePath.endsWith('.png') ? 'image/png' : 'application/octet-stream')
        fs.createReadStream(filePath).pipe(res)
      })
    },
  }
}

function sharedProxyBypass(req) {
  const url = req.url?.split('?')[0] || ''
  if (!url.startsWith('/shared/')) return
  const rel = decodeURIComponent(url.slice('/shared/'.length))
  const filePath = path.join(sharedRoot, rel)
  if (filePath.startsWith(sharedRoot) && fs.existsSync(filePath) && fs.statSync(filePath).isFile()) {
    return filePath
  }
}

export default defineConfig({
  resolve: {
    alias: {
      '@': fileURLToPath(new URL('./src', import.meta.url))
    }
  },
  plugins: [Uni(), sharedStaticPlugin(), {
    // 将两款小游戏的共用图集嵌入按需加载的游戏模块，避免演示途中再次请求静态文件。
    name: 'long-road-art',
    resolveId(id) {
      if (id === 'virtual:road-art') return '\0virtual:road-art'
    },
    load(id) {
      if (id !== '\0virtual:road-art') return
      const file = fileURLToPath(new URL('./src/static/long-road/wheel.png', import.meta.url))
      this.addWatchFile(file)
      return "export default '" + fs.readFileSync(file, 'base64') + "'"
    },
  }],
  server: {
    host: true,
    port: 5173,
    proxy: {
      '/shared': {
        target: 'http://localhost:3001',
        changeOrigin: true,
        bypass: sharedProxyBypass,
      },
      '/health': {
        target: 'http://localhost:3001',
        changeOrigin: true,
      },
      '/ws-backend': {
        target: 'ws://localhost:3001',
        ws: true,
        changeOrigin: true,
        rewrite: () => '/',
      },
    },
  },
})


