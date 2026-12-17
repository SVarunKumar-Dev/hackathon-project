import type {
  ApiErrorBody,
  AuditResponse,
  HealthResponse,
  LlmConfig,
  LlmConfigUpdate,
  MetricsResponse,
} from './types'

export type ApiErrorKind =
  | 'unauthorized' // 401
  | 'forbidden' // 403
  | 'validation' // 422
  | 'unavailable' // 503
  | 'network' // fetch failed
  | 'unknown'

export class ApiError extends Error {
  readonly kind: ApiErrorKind
  readonly status: number | null
  readonly code: string | null

  constructor(
    kind: ApiErrorKind,
    message: string,
    status: number | null = null,
    code: string | null = null,
  ) {
    super(message)
    this.name = 'ApiError'
    this.kind = kind
    this.status = status
    this.code = code
  }
}

const STATUS_KIND: Record<number, ApiErrorKind> = {
  401: 'unauthorized',
  403: 'forbidden',
  422: 'validation',
  503: 'unavailable',
}

function isErrorBody(value: unknown): value is ApiErrorBody {
  if (typeof value !== 'object' || value === null) return false
  const err = (value as { error?: unknown }).error
  if (typeof err !== 'object' || err === null) return false
  const e = err as { code?: unknown; message?: unknown }
  return typeof e.code === 'string' && typeof e.message === 'string'
}

export interface ClientOptions {
  baseUrl?: string
  fetchImpl?: typeof fetch
}

export interface RequestOptions {
  token?: string
  signal?: AbortSignal
  method?: 'GET' | 'POST'
  body?: unknown
}

export interface KavalClient {
  getHealth(opts?: RequestOptions): Promise<HealthResponse>
  getMetrics(token: string, opts?: Pick<RequestOptions, 'signal'>): Promise<MetricsResponse>
  getAudit(
    token: string,
    limit?: number,
    opts?: Pick<RequestOptions, 'signal'>,
  ): Promise<AuditResponse>
  getLlmConfig(token: string, opts?: Pick<RequestOptions, 'signal'>): Promise<LlmConfig>
  /** The key goes to the backend only; it is never returned or stored by the client. */
  setLlmConfig(token: string, update: LlmConfigUpdate): Promise<LlmConfig>
}

export function createClient(options: ClientOptions = {}): KavalClient {
  const baseUrl = (options.baseUrl ?? '').replace(/\/+$/, '')
  // Resolve lazily so tests can stub global fetch.
  const doFetch = (input: string, init: RequestInit) =>
    (options.fetchImpl ?? fetch)(input, init)

  async function request<T>(
    path: string,
    { token, signal, method = 'GET', body }: RequestOptions,
  ): Promise<T> {
    const headers: Record<string, string> = { Accept: 'application/json' }
    if (token) headers.Authorization = `Bearer ${token}`
    const init: RequestInit = { method, headers, signal }
    if (body !== undefined) {
      headers['Content-Type'] = 'application/json'
      init.body = JSON.stringify(body)
    }

    let res: Response
    try {
      res = await doFetch(`${baseUrl}${path}`, init)
    } catch (err) {
      if (signal?.aborted) throw err // let callers treat aborts as cancellation
      throw new ApiError('network', 'Cannot reach the Kaval AI gateway.')
    }

    if (!res.ok) {
      let code: string | null = null
      let message = `Request failed with status ${res.status}.`
      try {
        const body: unknown = await res.json()
        if (isErrorBody(body)) {
          code = body.error.code
          message = body.error.message
        }
      } catch {
        // non-JSON error body; keep generic message
      }
      throw new ApiError(STATUS_KIND[res.status] ?? 'unknown', message, res.status, code)
    }

    try {
      return (await res.json()) as T
    } catch {
      throw new ApiError('unknown', 'Gateway returned an unreadable response.', res.status)
    }
  }

  return {
    getHealth: (opts = {}) => request<HealthResponse>('/health', opts),
    getMetrics: (token, opts = {}) =>
      request<MetricsResponse>('/v1/metrics', { token, signal: opts.signal }),
    getAudit: (token, limit = 50, opts = {}) =>
      request<AuditResponse>(`/v1/audit?limit=${encodeURIComponent(String(limit))}`, {
        token,
        signal: opts.signal,
      }),
    getLlmConfig: (token, opts = {}) =>
      request<LlmConfig>('/v1/admin/llm', { token, signal: opts.signal }),
    setLlmConfig: (token, update) =>
      request<LlmConfig>('/v1/admin/llm', {
        token,
        method: 'POST',
        // Omit apiKey when empty so the backend can reuse its .env key.
        body: update.apiKey ? update : { provider: update.provider },
      }),
  }
}

export const apiClient: KavalClient = createClient({
  baseUrl: import.meta.env.VITE_API_BASE_URL ?? '',
})
