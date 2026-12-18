import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, describe, expect, it, vi } from 'vitest'
import App, { TOKEN_STORAGE_KEY } from './App'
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

  it('loads the dashboard and keeps the token in localStorage only', async () => {
    const fetchMock = vi.fn(async (url: string) =>
      url.includes('/v1/metrics') ? jsonResponse(metrics) : jsonResponse({ items: [] }),
    )
    vi.stubGlobal('fetch', fetchMock)

    render(<App />)
    await signIn('super-secret')

    expect(await screen.findByTestId('metric-Total')).toBeInTheDocument()
    const init = fetchMock.mock.calls[0] as unknown as [string, RequestInit]
    expect((init[1].headers as Record<string, string>).Authorization).toBe('Bearer super-secret')
    expect(localStorage.getItem(TOKEN_STORAGE_KEY)).toBe('super-secret')
    // Nowhere else: not session storage, a cookie, the URL or the page text.
    expect(JSON.stringify({ ...sessionStorage })).not.toContain('super-secret')
    expect(document.cookie).not.toContain('super-secret')
    expect(window.location.href).not.toContain('super-secret')
    expect(document.body.textContent).not.toContain('super-secret')
  })

  it('a fresh page load with a stored token goes straight to the dashboard', async () => {
    localStorage.setItem(TOKEN_STORAGE_KEY, 'stored-token')
    const fetchMock = vi.fn(async (url: string) =>
      url.includes('/v1/metrics') ? jsonResponse(metrics) : jsonResponse({ items: [] }),
    )
    vi.stubGlobal('fetch', fetchMock)

    render(<App />)

    expect(await screen.findByTestId('metric-Total')).toBeInTheDocument()
    expect(screen.queryByLabelText('Admin token')).not.toBeInTheDocument()
    const init = fetchMock.mock.calls[0] as unknown as [string, RequestInit]
    expect((init[1].headers as Record<string, string>).Authorization).toBe('Bearer stored-token')
  })

  it.each([
    [401, 'UNAUTHORIZED'],
    [403, 'FORBIDDEN'],
  ])('a %i removes the stored token', async (status, code) => {
    localStorage.setItem(TOKEN_STORAGE_KEY, 'revoked-token')
    vi.stubGlobal(
      'fetch',
      vi.fn(async () => jsonResponse({ error: { code, message: 'x' } }, status)),
    )
    render(<App />)
    expect(await screen.findByRole('alert')).toHaveTextContent(String(status))
    expect(localStorage.getItem(TOKEN_STORAGE_KEY)).toBeNull()
  })

  it('still works when browser storage is blocked (memory only)', async () => {
    vi.spyOn(Storage.prototype, 'getItem').mockImplementation(() => {
      throw new DOMException('blocked', 'SecurityError')
    })
    vi.spyOn(Storage.prototype, 'setItem').mockImplementation(() => {
      throw new DOMException('blocked', 'SecurityError')
    })
    vi.stubGlobal(
      'fetch',
      vi.fn(async (url: string) =>
        url.includes('/v1/metrics') ? jsonResponse(metrics) : jsonResponse({ items: [] }),
      ),
    )
    render(<App />)
    await signIn('tok')
    expect(await screen.findByTestId('metric-Total')).toBeInTheDocument()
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

  it('sign out removes the stored token, so a reload shows the login form', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(async (url: string) =>
        url.includes('/v1/metrics') ? jsonResponse(metrics) : jsonResponse({ items: [] }),
      ),
    )
    const { unmount } = render(<App />)
    await signIn('tok')
    await screen.findByTestId('metric-Total')
    expect(localStorage.getItem(TOKEN_STORAGE_KEY)).toBe('tok')

    await userEvent.setup().click(screen.getByRole('button', { name: 'Sign out' }))
    expect(localStorage.getItem(TOKEN_STORAGE_KEY)).toBeNull()

    unmount()
    render(<App />) // simulated reload
    expect(screen.getByLabelText('Admin token')).toBeInTheDocument()
  })
})
