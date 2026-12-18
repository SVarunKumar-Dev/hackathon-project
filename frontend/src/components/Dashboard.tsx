import { useEffect } from 'react'
import { ApiError, apiClient, type KavalClient } from '../api/client'
import { usePolling } from '../hooks/usePolling'
import { AuditTable } from './AuditTable'
import { CountsPanel } from './CountsPanel'
import { DecisionDonut } from './DecisionDonut'
import { Icon } from './Icon'
import { LatencyChart } from './LatencyChart'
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
      <aside className="sidebar">
        <div className="brand">
          <span className="brand-mark">
            <Icon name="shield" size={24} />
          </span>
          <div>
            <strong>Kaval AI</strong>
            <span>Safety gateway</span>
          </div>
        </div>
        <nav aria-label="Main">
          <a href="#overview">
            <Icon name="overview" /> Overview
          </a>
          <a href="#activity">
            <Icon name="activity" /> Activity
          </a>
          <a href="#ai-provider">
            <Icon name="ai" /> AI provider
          </a>
          <a href="/project" className="nav-gap">
            <Icon name="info" /> Project
          </a>
          <a href={docsUrl} target="_blank" rel="noopener noreferrer">
            <Icon name="code" /> API docs
          </a>
          <button type="button" onClick={onSignOut}>
            <Icon name="signOut" /> Sign out
          </button>
        </nav>
      </aside>

      <div className="content">
        <header className="page-header" id="overview">
          <div>
            <h1>Gateway overview</h1>
            <p className="muted">Every customer message, checked and masked before it reaches the AI.</p>
          </div>
          {!isLoading && (
            <p className={`live ${error ? 'live-off' : ''}`}>
              <span className="live-dot" />
              {error ? 'Not updating' : 'Live'}
              {lastUpdated && (
                <span className="muted">
                  Updated {lastUpdated.toLocaleTimeString()} · every {intervalMs / 1000}s
                </span>
              )}
            </p>
          )}
        </header>

        <StatusBanner error={error} />

        {isLoading && !data ? (
          <p role="status" className="muted">
            Loading…
          </p>
        ) : data ? (
          <>
            <MetricCards metrics={data.metrics} />
            <div className="panels">
              <DecisionDonut counts={data.metrics.byDecision} />
              <CountsPanel title="By language" icon="language" counts={data.metrics.byLanguage} />
              <CountsPanel
                title="Masked entities"
                icon="masked"
                tone="masked"
                rowIcons={{ AADHAAR: 'AADHAAR', PAN: 'PAN', PHONE: 'PHONE' }}
                counts={data.metrics.maskedEntityCounts}
              />
            </div>
            <div id="activity" className="stack">
              <LatencyChart items={data.items} />
              <AuditTable items={data.items} />
            </div>
          </>
        ) : null}

        <div id="ai-provider">
          <LlmSettings token={token} onAuthError={onAuthError} client={client} />
        </div>
      </div>
    </div>
  )
}
