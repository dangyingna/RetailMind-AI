// RetailMind AI 临时演示静态服务器
// 作用：
// 1. 托管 frontend/dist 生产构建
// 2. 对 JS/CSS 做 Brotli/Gzip 压缩
// 3. 给带哈希的静态资源设置长缓存，让 Cloudflare 边缘可以缓存
// 4. 把 /api 反向代理到本机 FastAPI 8000
// 用法：node server-demo.mjs

import http from 'node:http'
import fs from 'node:fs'
import path from 'node:path'
import zlib from 'node:zlib'
import { fileURLToPath } from 'node:url'

const __dirname = path.dirname(fileURLToPath(import.meta.url))
const DIST = path.join(__dirname, 'dist')
const PORT = Number(process.env.PORT || 5173)
const API_HOST = '127.0.0.1'
const API_PORT = 8000

const MIME = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'application/javascript; charset=utf-8',
  '.mjs': 'application/javascript; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.svg': 'image/svg+xml',
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
  '.jpeg': 'image/jpeg',
  '.gif': 'image/gif',
  '.ico': 'image/x-icon',
  '.woff': 'font/woff',
  '.woff2': 'font/woff2',
  '.ttf': 'font/ttf',
  '.map': 'application/json; charset=utf-8',
  '.txt': 'text/plain; charset=utf-8',
}

const COMPRESSIBLE = new Set(['.html', '.js', '.mjs', '.css', '.json', '.svg', '.txt', '.map'])
const compressCache = new Map()

function compress(buffer, filePath, mtimeMs, encoding) {
  const key = `${filePath}:${mtimeMs}:${encoding}`
  const cached = compressCache.get(key)
  if (cached) return cached

  let result
  if (encoding === 'br') {
    result = zlib.brotliCompressSync(buffer, {
      params: { [zlib.constants.BROTLI_PARAM_QUALITY]: 6 },
    })
  } else {
    result = zlib.gzipSync(buffer, { level: 6 })
  }
  compressCache.set(key, result)
  return result
}

function sendJson(res, status, data) {
  const body = Buffer.from(JSON.stringify(data))
  res.writeHead(status, {
    'Content-Type': 'application/json; charset=utf-8',
    'Content-Length': body.length,
    'Cache-Control': 'no-store',
  })
  res.end(body)
}

function serveStatic(req, res) {
  let pathname
  try {
    pathname = decodeURIComponent(new URL(req.url, 'http://localhost').pathname)
  } catch {
    return sendJson(res, 400, { detail: '非法请求路径' })
  }

  if (pathname === '/') pathname = '/index.html'

  let filePath = path.normalize(path.join(DIST, pathname))
  if (!filePath.startsWith(DIST)) {
    return sendJson(res, 403, { detail: '禁止访问' })
  }

  let stat
  try {
    stat = fs.statSync(filePath)
  } catch {
    // 没有扩展名的路径交给 Vue Router，回退到 index.html
    if (path.extname(pathname)) {
      return sendJson(res, 404, { detail: '文件不存在' })
    }
    filePath = path.join(DIST, 'index.html')
    try {
      stat = fs.statSync(filePath)
    } catch {
      return sendJson(res, 500, { detail: '前端 dist 不存在，请先 npm run build' })
    }
  }

  if (stat.isDirectory()) {
    filePath = path.join(filePath, 'index.html')
    try {
      stat = fs.statSync(filePath)
    } catch {
      return sendJson(res, 404, { detail: '文件不存在' })
    }
  }

  const ext = path.extname(filePath).toLowerCase()
  const isHtml = ext === '.html'
  const isAsset = pathname.startsWith('/assets/')
  const cacheControl = isHtml
    ? 'no-cache'
    : isAsset
      ? 'public, max-age=31536000, immutable'
      : 'public, max-age=3600'

  let body = fs.readFileSync(filePath)
  const headers = {
    'Content-Type': MIME[ext] || 'application/octet-stream',
    'Cache-Control': cacheControl,
    'X-Content-Type-Options': 'nosniff',
    Vary: 'Accept-Encoding',
  }

  if (COMPRESSIBLE.has(ext) && body.length > 1024) {
    const accept = String(req.headers['accept-encoding'] || '')
    if (accept.includes('br')) {
      body = compress(body, filePath, stat.mtimeMs, 'br')
      headers['Content-Encoding'] = 'br'
    } else if (accept.includes('gzip')) {
      body = compress(body, filePath, stat.mtimeMs, 'gzip')
      headers['Content-Encoding'] = 'gzip'
    }
  }

  headers['Content-Length'] = body.length
  res.writeHead(200, headers)
  res.end(req.method === 'HEAD' ? undefined : body)
}

function proxyApi(req, res) {
  const headers = { ...req.headers, host: `${API_HOST}:${API_PORT}` }
  const proxyReq = http.request(
    {
      host: API_HOST,
      port: API_PORT,
      path: req.url,
      method: req.method,
      headers,
    },
    (proxyRes) => {
      res.writeHead(proxyRes.statusCode || 502, proxyRes.headers)
      proxyRes.pipe(res)
    },
  )

  proxyReq.on('error', (error) => {
    if (!res.headersSent) {
      sendJson(res, 502, { detail: `后端暂不可用：${error.message}` })
    } else {
      res.destroy(error)
    }
  })

  req.pipe(proxyReq)
}

const server = http.createServer((req, res) => {
  const url = req.url || '/'
  if (url.startsWith('/api/') || url === '/api') {
    return proxyApi(req, res)
  }
  if (req.method !== 'GET' && req.method !== 'HEAD') {
    return sendJson(res, 405, { detail: 'Method Not Allowed' })
  }
  return serveStatic(req, res)
})

server.listen(PORT, '127.0.0.1', () => {
  console.log(`RetailMind demo server: http://127.0.0.1:${PORT}`)
  console.log(`static: ${DIST}`)
  console.log(`api proxy: http://${API_HOST}:${API_PORT}/api`)
})
