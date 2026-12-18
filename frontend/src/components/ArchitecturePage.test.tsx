import { render, screen } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import App, { ARCHITECTURE_PATH, TOKEN_STORAGE_KEY } from '../App'
import { metrics } from '../test/fixtures'

function architectureLinks(): Element[] {
  return [...document.querySelectorAll('a')].filter((a) => a.getAttribute('href')?.includes('architecture'))
}

describe('/architecture route (shared by link only)', () => {
  const fetchMock = vi.fn()

  beforeEach(() => {
    fetchMock.mockImplementation(
      async (url: string) =>
        new Response(JSON.stringify(url.includes('/v1/metrics') ? metrics : { items: [] }), {
          status: 200,
          headers: { 'Content-Type': 'application/json' },
        }),
    )
    vi.stubGlobal('fetch', fetchMock)
  })

  afterEach(() => {
    window.history.pushState({}, '', '/')
    vi.unstubAllGlobals()
    fetchMock.mockReset()
  })

  it.each([ARCHITECTURE_PATH, `${ARCHITECTURE_PATH}/`])('opens at %s without sign-in or API calls', (path) => {
    window.history.pushState({}, '', path)
    render(<App />)
    expect(screen.getByRole('heading', { name: 'Kaval AI architecture' })).toBeInTheDocument()
    expect(screen.getByRole('img', { name: /System diagram/ })).toBeInTheDocument()
    expect(screen.queryByLabelText('Admin token')).toBeNull()
    expect(fetchMock).not.toHaveBeenCalled()
  })

  it('is not linked from the sign-in form', () => {
    render(<App />)
    expect(screen.getByLabelText('Admin token')).toBeInTheDocument()
    expect(architectureLinks()).toEqual([])
  })

  it('is not linked from the admin dashboard', async () => {
    localStorage.setItem(TOKEN_STORAGE_KEY, 'saved-admin-token')
    render(<App />)
    expect(await screen.findByTestId('metric-Total')).toBeInTheDocument()
    expect(architectureLinks()).toEqual([])
  })

  it('is not linked from the public project page', () => {
    window.history.pushState({}, '', '/project')
    render(<App />)
    expect(screen.getByRole('heading', { name: /safety gateway/ })).toBeInTheDocument()
    expect(architectureLinks()).toEqual([])
  })
})
