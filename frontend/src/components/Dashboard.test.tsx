import { render, screen, waitFor } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'
import { ApiError } from '../api/client'
import { fakeClient, item, metrics } from '../test/fixtures'
import { Dashboard } from './Dashboard'

function setup(client = fakeClient()) {
  const onAuthError = vi.fn()
  const onSignOut = vi.fn()
  render(
    <Dashboard
      token="t"
      client={client}
      onAuthError={onAuthError}
      onSignOut={onSignOut}
      intervalMs={60_000}
      docsUrl="/docs"
    />,
  )
  return { onAuthError, onSignOut }
}

describe('Dashboard', () => {
  it('shows loading, then metrics, counts, and docs link', async () => {
    let release!: () => void
    const gate = new Promise<void>((r) => (release = r))
    setup(
      fakeClient({
        getMetrics: async () => {
          await gate
          return metrics
        },
        getAudit: async () => ({ items: [item({ maskedMessage: 'hi there' })] }),
      }),
    )
    expect(screen.getByRole('status')).toHaveTextContent('Loading')
    release()

    expect(await screen.findByTestId('metric-Total')).toHaveTextContent('7')
    expect(screen.getByTestId('metric-Allowed')).toHaveTextContent('4')
    expect(screen.getByTestId('metric-Blocked')).toHaveTextContent('2')
    expect(screen.getByTestId('metric-Review')).toHaveTextContent('1')
    expect(screen.getByTestId('metric-p95 latency')).toHaveTextContent('42 ms')

    const lang = screen.getByRole('region', { name: 'By language' })
    expect(lang).toHaveTextContent('tanglish')
    expect(lang).toHaveTextContent('5')
    expect(screen.getByRole('region', { name: 'Masked entities' })).toHaveTextContent('PAN')
    expect(screen.getByText('hi there')).toBeInTheDocument()
    expect(screen.getByRole('link', { name: /api docs/i })).toHaveAttribute('href', '/docs')
  })

  it('aborts the sibling request when one fails', async () => {
    let auditSignal: AbortSignal | undefined
    setup(
      fakeClient({
        getMetrics: async () => {
          throw new ApiError('unavailable', 'down', 503)
        },
        getAudit: (_token, _limit, opts) => {
          auditSignal = opts?.signal
          return new Promise(() => {}) // never settles on its own
        },
      }),
    )
    await waitFor(() => expect(auditSignal?.aborted).toBe(true))
  })

  it('shows empty state when there are no audit items', async () => {
    setup()
    expect(await screen.findByText('No audit items yet.')).toBeInTheDocument()
  })

  it('reports 401 to the parent', async () => {
    const { onAuthError } = setup(
      fakeClient({
        getMetrics: async () => {
          throw new ApiError('unauthorized', 'bad', 401)
        },
      }),
    )
    await waitFor(() => expect(onAuthError).toHaveBeenCalledWith('unauthorized'))
  })

  it('reports 403 to the parent', async () => {
    const { onAuthError } = setup(
      fakeClient({
        getAudit: async () => {
          throw new ApiError('forbidden', 'nope', 403)
        },
      }),
    )
    await waitFor(() => expect(onAuthError).toHaveBeenCalledWith('forbidden'))
  })

  it('shows a network error banner', async () => {
    const { onAuthError } = setup(
      fakeClient({
        getMetrics: async () => {
          throw new ApiError('network', 'down')
        },
      }),
    )
    expect(await screen.findByRole('alert')).toHaveTextContent(/network error/i)
    expect(onAuthError).not.toHaveBeenCalled()
  })

  it('sends the token to both endpoints', async () => {
    const getMetrics = vi.fn().mockResolvedValue(metrics)
    const getAudit = vi.fn().mockResolvedValue({ items: [] })
    setup(fakeClient({ getMetrics, getAudit }))
    await screen.findByTestId('metric-Total')
    expect(getMetrics.mock.calls[0][0]).toBe('t')
    expect(getAudit.mock.calls[0].slice(0, 2)).toEqual(['t', 50])
  })
})
