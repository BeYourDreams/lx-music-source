/*!
 * @name 聚合音源
 * @description v2.0.0 融合上游源：按优先级委托给仓库内其他可用音源（不再硬编码网关）
 * @version v2.0.0
 * @author pdone
 * @homepage https://github.com/BeYourDreams/lx-music-source
 * @preserve
 */

'use strict'

const { EVENT_NAMES, request, on, send, env, version } = globalThis.lx

// ponytail: hardcoded priority list; ceiling = doesn't adapt to new dirs automatically, upgrade = read a manifest.
const SOURCE_ORDER = ['huibq', 'jiexiang', 'doubao', 'qdy', 'xinghai', 'helloworld', 'fish', 'hyw', 'juhe', 'changqing', 'suyin', 'huanyin', 'yuningxi', 'qingliang', 'feichangdao', 'xinglan', 'flower', 'grass']
const RAW_BASES = [
  'https://raw.githubusercontent.com/BeYourDreams/lx-music-source/main/',
  'https://ghfast.top/https://raw.githubusercontent.com/BeYourDreams/lx-music-source/main/',
  'https://gh-proxy.com/https://raw.githubusercontent.com/BeYourDreams/lx-music-source/main/',
]
const QUALITIES = ['128k', '320k', 'flac', 'flac24bit']
const TIMEOUT = 12000
const CACHE = new Map() // name -> { api, expires }

const http = (url, opts = {}) => new Promise((resolve, reject) => {
  request(url, { method: opts.method || 'GET', timeout: opts.timeout || TIMEOUT, headers: opts.headers, body: opts.body, form: opts.form }, (err, resp) => {
    if (err) return reject(err)
    resolve(resp)
  })
})

function pickRaw(name) {
  let p = Promise.reject(new Error('no mirror'))
  for (const base of RAW_BASES) {
    const url = base + name + '/latest.js'
    p = p.catch(() => http(url, { timeout: 8000 }).then(r => {
      const body = typeof r.body === 'string' ? r.body : String(r.body || '')
      if (r.statusCode >= 200 && r.statusCode < 300 && body.includes('EVENT_NAMES')) return body
      throw new Error('bad ' + r.statusCode)
    }))
  }
  return p
}

function loadSource(name) {
  const hit = CACHE.get(name)
  if (hit && hit.expires > Date.now()) return Promise.resolve(hit.api)
  return pickRaw(name).then(code => {
    const api = runSource(code, name)
    CACHE.set(name, { api, expires: Date.now() + 10 * 60 * 1000 })
    return api
  })
}

function runSource(code, name) {
  let inited = null
  const handlers = []
  const fakeLx = {
    EVENT_NAMES,
    request,
    env,
    version,
    currentScriptInfo: {},
    utils: globalThis.lx.utils,
    on: (event, handler) => { if (event === EVENT_NAMES.request) handlers.push(handler) },
    send: (event, data) => { if (event === EVENT_NAMES.inited) inited = data },
  }
  const fn = new Function('globalThis', 'lx', '"use strict";\n' + code + '\n//# sourceURL=' + name + '.js')
  fn(Object.assign({}, globalThis, { lx: fakeLx }), fakeLx)
  return { name, inited, handler: handlers[0] || null }
}

function supportedSources(api) {
  const s = api && api.inited && api.inited.sources
  if (!s || typeof s !== 'object') return {}
  return s
}

async function callHandler(api, source, info) {
  if (!api.handler) throw new Error(api.name + ' 无请求处理器')
  const r = api.handler({ source, action: 'musicUrl', info: info.musicInfo ? info : { type: info.type, musicInfo: info } })
  const v = (r && typeof r.then === 'function') ? await r : r
  if (typeof v !== 'string' || !/^https?:\/\//i.test(v)) throw new Error(api.name + ' 返回无效链接')
  return v
}

async function resolve(source, info) {
  const errors = []
  for (const name of SOURCE_ORDER) {
    let api
    try { api = await loadSource(name) } catch (e) { errors.push(name + ':加载失败'); continue }
    const srcs = supportedSources(api)
    const cfg = srcs[source]
    if (!cfg) continue
    const actions = Array.isArray(cfg.actions) ? cfg.actions : ['musicUrl']
    if (!actions.includes('musicUrl')) continue
    const q = info.type || (info.musicInfo && info.musicInfo.type) || '128k'
    const qs = Array.isArray(cfg.qualitys) ? cfg.qualitys : QUALITIES
    // try requested quality then degrade
    const chain = qs.includes(q) ? [q, ...QUALITIES.filter(x => x !== q && qs.includes(x))] : QUALITIES.filter(x => qs.includes(x))
    for (const quality of chain) {
      try {
        const url = await callHandler(api, source, { type: quality, musicInfo: (info.musicInfo || info) })
        return url
      } catch (e) {
        errors.push(name + '/' + quality + ':' + String((e && e.message) || e).slice(0, 60))
      }
    }
  }
  throw new Error('聚合源未取到链接: ' + errors.slice(-6).join(' | '))
}

on(EVENT_NAMES.request, ({ source, action, info }) => {
  if (action !== 'musicUrl') return Promise.reject(new Error('不支持的操作: ' + action))
  return resolve(source, info)
})

send(EVENT_NAMES.inited, {
  status: true,
  openDevTools: false,
  sources: {
    kw: { type: 'music', actions: ['musicUrl'], qualitys: QUALITIES },
    kg: { type: 'music', actions: ['musicUrl'], qualitys: QUALITIES },
    tx: { type: 'music', actions: ['musicUrl'], qualitys: QUALITIES },
    wy: { type: 'music', actions: ['musicUrl'], qualitys: QUALITIES },
    mg: { type: 'music', actions: ['musicUrl'], qualitys: QUALITIES },
  },
})
