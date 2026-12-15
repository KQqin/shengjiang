import { preview } from 'vite'
import { readFile } from 'node:fs/promises'
import { execFile } from 'node:child_process'
import { promisify } from 'node:util'

const build = 'dist/build/h5'
const html = await readFile(build + '/index.html', 'utf8')
const base = 'http://127.0.0.1:5260/'
const test = process.env.DECK_TEST === '1'

// 只复用实际返回当前网站构建的本地服务。
async function ready(url) {
  try {
    const result = await fetch(url, { signal: AbortSignal.timeout(1200), redirect: 'error' })
    return result.ok && await result.text() === html
  } catch {
    return false
  }
}

let server
try {
  if (!await ready(base)) {
    server = await preview({
      configFile: false,
      build: { outDir: build },
      preview: { host: '127.0.0.1', port: 5260, strictPort: false, open: false },
    })
  }
  const url = server?.resolvedUrls.local[0] ?? base
  if (!await ready(url)) throw new Error('Local preview did not respond: ' + url)
  const classroom = url + '#/pages/classroom?course=12'
  console.log(classroom)
  if (server) console.log('Keep this window open during class. Press Ctrl+C to stop.')
  if (!test) {
    await promisify(execFile)('powershell.exe', [
      '-NoProfile', '-NonInteractive', '-Command', 'Start-Process -FilePath $env:CLASSROOM_URL',
    ], { windowsHide: true, env: { ...process.env, CLASSROOM_URL: classroom } })
  }
} catch (error) {
  server?.httpServer.close()
  throw error
}
