import { render, screen, within } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import App, { TOKEN_STORAGE_KEY } from '../App'
import { ANDROID_INVITE_URL, ANDROID_QR_SRC, ProjectPage } from './ProjectPage'

describe('ProjectPage', () => {
  it('shows the Android QR code and the invite link', () => {
    render(<ProjectPage />)
    const android = screen.getByRole('article', { name: 'Android' })
    const qr = within(android).getByRole('img', { name: /QR code/ })
    expect(qr).toHaveAttribute('src', ANDROID_QR_SRC)
    const link = within(android).getByRole('link', { name: 'Open the Android invite link' })
    expect(link).toHaveAttribute('href', 'https://appdistribution.firebase.dev/i/8981ba04d15d98cf')
    expect(link).toHaveAttribute('href', ANDROID_INVITE_URL)
    expect(link).toHaveAttribute('rel', expect.stringContaining('noopener'))
  })

  it('marks iPhone as coming soon, with no QR code', () => {
    render(<ProjectPage />)
    const ios = screen.getByRole('article', { name: /iPhone/ })
    expect(within(ios).getByText('Coming soon')).toBeInTheDocument()
    expect(within(ios).queryByRole('link')).toBeNull()
    expect(ios.querySelector('img')).toBeNull()
  })

  it('explains the project and links back to the dashboard', () => {
    render(<ProjectPage />)
    expect(screen.getByRole('heading', { name: 'What Kaval AI does' })).toBeInTheDocument()
    expect(screen.getByRole('heading', { name: 'How a message is handled' })).toBeInTheDocument()
    expect(screen.getByRole('heading', { name: 'What gets masked' })).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Admin dashboard' })).toHaveAttribute('href', '/')
    expect(screen.getByText(/Voice input is coming soon/)).toBeInTheDocument()
  })
})

describe('/project route', () => {
  const fetchMock = vi.fn()

  beforeEach(() => {
    vi.stubGlobal('fetch', fetchMock)
    window.history.pushState({}, '', '/project')
  })

  afterEach(() => {
    window.history.pushState({}, '', '/')
    vi.unstubAllGlobals()
    fetchMock.mockReset()
  })

  it('is open without signing in and makes no API calls', () => {
    render(<App />)
    expect(screen.getByRole('heading', { name: /safety gateway/ })).toBeInTheDocument()
    expect(screen.queryByLabelText('Admin token')).toBeNull()
    expect(fetchMock).not.toHaveBeenCalled()
  })

  it('stays public when an admin token is saved: no dashboard, token untouched', () => {
    localStorage.setItem(TOKEN_STORAGE_KEY, 'saved-admin-token')
    window.history.pushState({}, '', '/project/')
    render(<App />)
    expect(screen.getByRole('heading', { name: /safety gateway/ })).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Sign out' })).toBeNull()
    expect(fetchMock).not.toHaveBeenCalled()
    expect(document.body.textContent).not.toContain('saved-admin-token')
    expect(localStorage.getItem(TOKEN_STORAGE_KEY)).toBe('saved-admin-token')
  })

  it('the sign-in form links to the project page', () => {
    window.history.pushState({}, '', '/')
    render(<App />)
    expect(screen.getByRole('link', { name: /Read about the project/ })).toHaveAttribute('href', '/project')
  })
})
