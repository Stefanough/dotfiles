import { expect, test } from 'claude-code/testing'

import { activitySpark, formatElapsed, formatTokens, modelShort, rowBody } from '../hooks/register'
import type { RowFacts } from '../hooks/register'

const strip = (s: string | undefined) => s?.replace(/\x1b\[[0-9;]*m/g, '')

const AGENT: RowFacts = {
  model: 'claude-opus-5-5',
  effort: 'high',
  description: 'Review the auth middleware',
  status: 'running',
  startTime: 0,
  tokenCount: 130_000,
  tokenSamples: [100_000, 100_000, 110_000, 130_000],
  contextWindowSize: 200_000,
  cost: { usd: 0.4234 },
}

test('formats like the old subagent status line, plus the extras', async () => {
  expect(strip(rowBody(AGENT, 135_000))).toBe(
    'Opus·high Review the auth middleware ▁▅█ [130k/200k | 65%] ~$0.42 2m15s',
  )
})

test('no resolved model keeps the default row', async () => {
  expect(rowBody({ ...AGENT, model: undefined }, 0)).toBeUndefined()
})

test('finished agents drop elapsed time and show a mark', async () => {
  expect(strip(rowBody({ ...AGENT, status: 'failed', cost: undefined }, 999_999))).toBe(
    'Opus·high Review the auth middleware ▁▅█ [130k/200k | 65%] ✗ failed',
  )
})

test('helpers', async () => {
  expect(modelShort('claude-sonnet-5-5')).toBe('Sonnet')
  expect(modelShort('gpt-x')).toBe('gpt-x')
  expect(formatTokens(1_250_000)).toBe('1.2M')
  expect(formatTokens(1_000_000)).toBe('1M')
  expect(formatTokens(999)).toBe('999')
  expect(formatElapsed(3_725_000)).toBe('1h02m')
  expect(activitySpark([5, 5, 5])).toBe('')
})

test('the initial prompt load does not flatten the sparkline', async () => {
  expect(activitySpark([0, 0, 95_000, 95_000, 96_000, 98_000])).toBe('▁▅█')
})
