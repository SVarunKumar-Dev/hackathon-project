import { useEffect } from 'react'
import { ApiError, apiClient, type KavalClient } from '../api/client'
import { usePolling } from '../hooks/usePolling'
import { AuditTable } from './AuditTable'
import { CountsPanel } from './CountsPanel'
import { LlmSettings } from './LlmSettings'
import { MetricCards } from './MetricCards'
import { StatusBanner } from './StatusBanner'

interface Props {
  token: string
  onAuthError: (kind: 'unauthorized' | 'forbidden') => void
  onSignOut: () => void
  client?: KavalClient
  intervalMs?: number
  docsUrl?: string
}

const DEFAULT_DOCS_URL = `${(import.meta.env.VITE_API_BASE_URL ?? '').replace(/\/+$/, '')}/docs`

export function Dashboard({
  token,
  onAuthError,
  onSignOut,
  client = apiClient,
  intervalMs = 5000,
  docsUrl = DEFAULT_DOCS_URL,
}: Props) {
  const { data, error, isLoading, lastUpdated } = usePolling(
    async (signal) => {
      // If one request fails, abort the other so nothing is still in flight
      // when the next poll starts (no overlapping requests).
      const both = new AbortController()
      const abortBoth = () => both.abort()
      signal.addEventListener('abort', abortBoth)
      const settleOrAbort = <T,>(p: Promise<T>) =>
        p.catch((e: unknown) => {
          both.abort()
          throw e
        })
      try {
        const [metrics, audit] = await Promise.all([
          settleOrAbort(client.getMetrics(token, { signal: both.signal })),
          settleOrAbort(client.getAudit(token, 50, { signal: both.signal })),
        ])
        return { metrics, items: audit.items }
      } finally {
        signal.removeEventListener('abort', abortBoth)
      }
    },
    intervalMs,
  )

  useEffect(() => {
    if (error instanceof ApiError && (error.kind === 'unauthorized' || error.kind === 'forbidden')) {
      onAuthError(error.kind)
    }
  }, [error, onAuthError])

  return (
    <div className="dashboard">
      <header className="topbar">
        <h1>Kaval AI</h1>
        <nav>
          <a href="/project">Project</a>
          <a href={docsUrl} target="_blank" rel="noopener noreferrer">
            API docs (/docs)
          </a>
          <button type="button" className="link-button" onClick={onSignOut}>
            Sign out
          </button>
        </nav>
      </header>

      <StatusBanner error={error} />

      {isLoading && !data ? (
        <p role="status" className="muted">
          Loading…
        </p>
      ) : data ? (
        <>
          <p className="muted small">
            {lastUpdated ? `Updated ${lastUpdated.toLocaleTimeString()} · refreshes every ${intervalMs / 1000}s` : ''}
          </p>
          <MetricCards metrics={data.metrics} />
          <div className="grid-2">
            <CountsPanel title="By language" counts={data.metrics.byLanguage} />
            <CountsPanel title="Masked entities" counts={data.metrics.maskedEntityCounts} />
          </div>
          <AuditTable items={data.items} />
        </>
      ) : null}

      <LlmSettings token={token} onAuthError={onAuthError} client={client} />
    </div>
  )
}
