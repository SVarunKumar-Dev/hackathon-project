import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, describe, expect, it, vi } from 'vitest'
import App from './App'
import { metrics } from './test/fixtures'

function jsonResponse(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json' },
  })
}

afterEach(() => {
  vi.unstubAllGlobals()
})

async function signIn(token: string) {
  const user = userEvent.setup()
  await user.type(screen.getByLabelText('Admin token'), token)
  await user.click(screen.getByRole('button', { name: 'Connect' }))
}

describe('App', () => {
  it('starts on the token form with a masked input', () => {
    render(<App />)
    expect(screen.getByLabelText('Admin token')).toHaveAttribute('type', 'password')
    expect(screen.getByRole('button', { name: 'Connect' })).toBeDisabled()
  })

  it('loads the dashboard and never stores the token in browser storage', async () => {
    const fetchMock = vi.fn(async (url: string) =>
      url.includes('/v1/metrics') ? jsonResponse(metrics) : jsonResponse({ items: [] }),
    )
    vi.stubGlobal('fetch', fetchMock)
    const setItem = vi.spyOn(Storage.prototype, 'setItem')

    render(<App />)
    await signIn('super-secret')

    expect(await screen.findByTestId('metric-Total')).toBeInTheDocument()
    const init = fetchMock.mock.calls[0] as unknown as [string, RequestInit]
    expect((init[1].headers as Record<string, string>).Authorization).toBe('Bearer super-secret')
    expect(setItem).not.toHaveBeenCalled()
    expect(JSON.stringify({ ...localStorage })).not.toContain('super-secret')
    expect(JSON.stringify({ ...sessionStorage })).not.toContain('super-secret')
    expect(document.cookie).not.toContain('super-secret')
  })

  it('returns to the form with a 401 message', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(async () => jsonResponse({ error: { code: 'UNAUTHORIZED', message: 'x' } }, 401)),
    )
    render(<App />)
    await signIn('wrong')
    expect(await screen.findByRole('alert')).toHaveTextContent('401')
    expect(screen.getByLabelText('Admin token')).toHaveValue('')
  })

  it('returns to the form with a 403 message', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(async () => jsonResponse({ error: { code: 'FORBIDDEN', message: 'x' } }, 403)),
    )
    render(<App />)
    await signIn('customer-token')
    expect(await screen.findByRole('alert')).toHaveTextContent('403')
  })

  it('signs out back to the form', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(async (url: string) =>
        url.includes('/v1/metrics') ? jsonResponse(metrics) : jsonResponse({ items: [] }),
      ),
    )
    render(<App />)
    await signIn('tok')
    await screen.findByTestId('metric-Total')
    await userEvent.setup().click(screen.getByRole('button', { name: 'Sign out' }))
    expect(screen.getByLabelText('Admin token')).toBeInTheDocument()
  })
})
