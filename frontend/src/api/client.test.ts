import { describe, expect, it, vi } from 'vitest'
import { ApiError, createClient } from './client'

function jsonResponse(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json' },
  })
}

describe('api client', () => {
  it('sends bearer token and parses metrics', async () => {
    const payload = {
      total: 3,
      byDecision: { allow: 1, block: 1, review: 1 },
      byLanguage: { english: 3 },
      maskedEntityCounts: { PAN: 1 },
      p95LatencyMs: 12,
    }
    const fetchImpl = vi.fn().mockResolvedValue(jsonResponse(payload))
    const client = createClient({ baseUrl: 'http://x/', fetchImpl })

    const res = await client.getMetrics('tok')

    expect(res).toEqual(payload)
    const [url, init] = fetchImpl.mock.calls[0] as [string, RequestInit]
    expect(url).toBe('http://x/v1/metrics')
    expect((init.headers as Record<string, string>).Authorization).toBe('Bearer tok')
  })

  it('requests audit with limit', async () => {
    const fetchImpl = vi.fn().mockResolvedValue(jsonResponse({ items: [] }))
    const client = createClient({ fetchImpl })
    await client.getAudit('tok', 25)
    expect((fetchImpl.mock.calls[0] as [string])[0]).toBe('/v1/audit?limit=25')
  })

  it('does not send Authorization on /health without token', async () => {
    const fetchImpl = vi.fn().mockResolvedValue(jsonResponse({ status: 'ok' }))
    await createClient({ fetchImpl }).getHealth()
    const init = (fetchImpl.mock.calls[0] as [string, RequestInit])[1]
    expect((init.headers as Record<string, string>).Authorization).toBeUndefined()
  })

  it.each([
    [401, 'unauthorized'],
    [403, 'forbidden'],
    [422, 'validation'],
    [503, 'unavailable'],
    [500, 'unknown'],
  ])('maps status %i to kind %s using the error body', async (status, kind) => {
    const fetchImpl = vi
      .fn()
      .mockResolvedValue(jsonResponse({ error: { code: 'X', message: 'boom' } }, status))
    const err = await createClient({ fetchImpl })
      .getMetrics('t')
      .catch((e: unknown) => e)
    expect(err).toBeInstanceOf(ApiError)
    expect(err).toMatchObject({ kind, status, code: 'X', message: 'boom' })
  })

  it('falls back to a generic message for non-JSON error bodies', async () => {
    const fetchImpl = vi.fn().mockResolvedValue(new Response('<html>', { status: 401 }))
    const err = await createClient({ fetchImpl })
      .getMetrics('t')
      .catch((e: unknown) => e)
    expect(err).toMatchObject({ kind: 'unauthorized', code: null })
  })

  it('maps fetch failure to a network error without leaking details', async () => {
    const fetchImpl = vi.fn().mockRejectedValue(new TypeError('Failed to fetch'))
    const err = await createClient({ fetchImpl })
      .getMetrics('secret-token')
      .catch((e: unknown) => e)
    expect(err).toMatchObject({ kind: 'network' })
    expect((err as Error).message).not.toContain('secret-token')
  })

  it('rethrows aborts as-is', async () => {
    const ctrl = new AbortController()
    const abortErr = new DOMException('aborted', 'AbortError')
    const fetchImpl = vi.fn().mockImplementation(() => {
      ctrl.abort()
      return Promise.reject(abortErr)
    })
    const err = await createClient({ fetchImpl })
      .getMetrics('t', { signal: ctrl.signal })
      .catch((e: unknown) => e)
    expect(err).toBe(abortErr)
  })

  it('reads the LLM config with the bearer token', async () => {
    const cfg = {
      provider: 'openai',
      classifierModel: 'a',
      chatModel: 'b',
      keyConfigured: true,
      source: 'env',
    }
    const fetchImpl = vi.fn().mockResolvedValue(jsonResponse(cfg))
    const res = await createClient({ fetchImpl }).getLlmConfig('tok')
    expect(res).toEqual(cfg)
    const [url, init] = fetchImpl.mock.calls[0] as [string, RequestInit]
    expect(url).toBe('/v1/admin/llm')
    expect(init.method).toBe('GET')
    expect((init.headers as Record<string, string>).Authorization).toBe('Bearer tok')
  })

  it('posts a new LLM config as JSON', async () => {
    const fetchImpl = vi.fn().mockResolvedValue(jsonResponse({}))
    await createClient({ fetchImpl }).setLlmConfig('tok', {
      provider: 'anthropic',
      apiKey: 'sk-dummy',
    })
    const [url, init] = fetchImpl.mock.calls[0] as [string, RequestInit]
    expect(url).toBe('/v1/admin/llm')
    expect(init.method).toBe('POST')
    expect((init.headers as Record<string, string>)['Content-Type']).toBe('application/json')
    expect(JSON.parse(init.body as string)).toEqual({ provider: 'anthropic', apiKey: 'sk-dummy' })
  })

  it('omits an empty key so the backend can use its .env key', async () => {
    const fetchImpl = vi.fn().mockResolvedValue(jsonResponse({}))
    await createClient({ fetchImpl }).setLlmConfig('tok', { provider: 'openai', apiKey: '' })
    const init = (fetchImpl.mock.calls[0] as [string, RequestInit])[1]
    expect(JSON.parse(init.body as string)).toEqual({ provider: 'openai' })
  })

  it('maps a rejected key (400) to an error without echoing the key', async () => {
    const fetchImpl = vi.fn().mockResolvedValue(
      jsonResponse({ error: { code: 'LLM_CHECK_FAILED', message: 'rejected' } }, 400),
    )
    const err = await createClient({ fetchImpl })
      .setLlmConfig('tok', { provider: 'openai', apiKey: 'sk-dummy-secret' })
      .catch((e: unknown) => e)
    expect(err).toMatchObject({ status: 400, code: 'LLM_CHECK_FAILED' })
    expect((err as Error).message).not.toContain('sk-dummy-secret')
  })
})
