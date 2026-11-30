import type { AgentInfo, Register } from 'claude-code'

const sgr = (code: string) => `\x1b[${code}m`
const PURPLE = sgr('00;35')
const RED = sgr('00;31')
const GREEN = sgr('00;32')
const CYAN = sgr('00;36')
const YELLOW = sgr('00;33')
const BLACK = sgr('30')
const DIM = sgr('2')
const RESET = sgr('0')

const SPARKS = '▁▂▃▄▅▆▇█'
const SPARK_WIDTH = 8
const DESCRIPTION_MAX = 60
const MODEL_FAMILIES = ['fable', 'opus', 'sonnet', 'haiku']
const LIVE_STATUSES: ReadonlySet<AgentInfo['status']> = new Set(['pending', 'running', 'waiting'])

export type RowFacts = Pick<
  AgentInfo,
  'model' | 'effort' | 'description' | 'name' | 'status' | 'startTime' | 'tokenCount' | 'tokenSamples' | 'contextWindowSize' | 'cost'
>

export const modelShort = (model: string): string => {
  const family = MODEL_FAMILIES.find(f => model.includes(f))
  return family ? family.charAt(0).toUpperCase() + family.slice(1) : model
}

export const formatTokens = (n: number): string => {
  if (n >= 1_000_000) {
    const tenths = Math.floor((n % 1_000_000) / 100_000)
    return `${Math.floor(n / 1_000_000)}${tenths > 0 ? `.${tenths}` : ''}M`
  }
  return n >= 1000 ? `${Math.floor(n / 1000)}k` : `${n}`
}

export const formatElapsed = (ms: number): string => {
  const s = Math.max(0, Math.floor(ms / 1000))
  if (s < 60) return `${s}s`
  const m = Math.floor(s / 60)
  if (m < 60) return `${m}m${String(s % 60).padStart(2, '0')}s`
  return `${Math.floor(m / 60)}h${String(m % 60).padStart(2, '0')}m`
}

export const activitySpark = (samples: readonly number[]): string => {
  const deltas = samples
    .slice(1)
    .map((v, i) => ({ v, prev: samples[i] ?? 0 }))
    .filter(({ prev }) => prev > 0)
    .map(({ v, prev }) => Math.max(0, v - prev))
    .slice(-SPARK_WIDTH)
  const peak = Math.max(0, ...deltas)
  if (peak === 0) return ''
  return deltas.map(d => SPARKS[Math.round((d / peak) * (SPARKS.length - 1))]).join('')
}

const pctColor = (pct: number) => (pct >= 80 ? RED : pct >= 60 ? YELLOW : GREEN)

const statusMark = (status: AgentInfo['status']): string => {
  switch (status) {
    case 'completed':
      return `${GREEN}✓${RESET}`
    case 'failed':
      return `${RED}✗ failed${RESET}`
    case 'killed':
      return `${RED}killed${RESET}`
    case 'waiting':
      return `${YELLOW}waiting${RESET}`
    case 'idle':
      return `${DIM}idle${RESET}`
    default:
      return ''
  }
}

const truncate = (text: string, max: number) =>
  text.length > max ? `${text.slice(0, max - 3)}...` : text

export const rowBody = (a: RowFacts, now: number): string | undefined => {
  if (!a.model) return undefined

  const effort = a.effort === undefined ? '' : `${DIM}·${a.effort}${RESET}`
  const parts = [`${PURPLE}${modelShort(a.model)}${RESET}${effort}`]

  const desc = truncate((a.description || a.name || '').replace(/[\n\r\t]/g, ' ').trim(), DESCRIPTION_MAX)
  if (desc) parts.push(`${CYAN}${desc}${RESET}`)

  const spark = activitySpark(a.tokenSamples)
  if (spark) parts.push(`${DIM}${spark}${RESET}`)

  if (a.tokenCount > 0 && a.contextWindowSize) {
    const pct = Math.floor((a.tokenCount * 100) / a.contextWindowSize)
    const color = pctColor(pct)
    parts.push(
      `${BLACK}[${RESET}${color}${formatTokens(a.tokenCount)}${BLACK}/${RESET}${formatTokens(a.contextWindowSize)}` +
        ` ${BLACK}|${RESET} ${color}${pct}%${RESET}${BLACK}]${RESET}`,
    )
  }

  if (a.cost) parts.push(`${DIM}~$${a.cost.usd.toFixed(2)}${a.cost.hasUnknownPrice ? '?' : ''}${RESET}`)

  if (LIVE_STATUSES.has(a.status)) parts.push(`${DIM}${formatElapsed(now - a.startTime)}${RESET}`)

  const mark = statusMark(a.status)
  if (mark) parts.push(mark)

  return parts.join(' ')
}

export const register: Register = on => {
  on('ui.render', { component: 'AgentRow' }, async ($, e, next) => {
    const body = rowBody(e.props, await $.clock.now())
    return body === undefined ? next(e) : next({ ...e, props: { ...e.props, body } })
  })
}
