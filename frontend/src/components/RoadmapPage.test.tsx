import { render, screen, within } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import App, { ROADMAP_PATH } from '../App'

describe('/roadmap route (public)', () => {
  const fetchMock = vi.fn()

  beforeEach(() => vi.stubGlobal('fetch', fetchMock))

  afterEach(() => {
    window.history.pushState({}, '', '/')
    vi.unstubAllGlobals()
    fetchMock.mockReset()
  })

  it.each([ROADMAP_PATH, `${ROADMAP_PATH}/`])('opens at %s without sign-in or API calls', (path) => {
    window.history.pushState({}, '', path)
    render(<App />)
    expect(screen.getByRole('heading', { name: 'Kaval AI roadmap' })).toBeInTheDocument()
    expect(screen.queryByLabelText('Admin token')).toBeNull()
    expect(fetchMock).not.toHaveBeenCalled()
  })

  it('shows done, now and next, and marks plans as changeable', () => {
    window.history.pushState({}, '', ROADMAP_PATH)
    render(<App />)
    const section = (name: string) => within(screen.getByRole('region', { name }))
    expect(section('From idea to working product').getByText('Done')).toBeInTheDocument()
    expect(section('Latest work').getByText('Now')).toBeInTheDocument()
    expect(section('What we want to build').getByText('Next')).toBeInTheDocument()
    expect(section('What we want to build').getByText('Planned, and may change.')).toBeInTheDocument()
  })

  it('is linked from the project page and links back', () => {
    window.history.pushState({}, '', '/project')
    const { unmount } = render(<App />)
    expect(screen.getByRole('link', { name: 'Roadmap' })).toHaveAttribute('href', ROADMAP_PATH)
    unmount()
    window.history.pushState({}, '', ROADMAP_PATH)
    render(<App />)
    expect(screen.getByRole('link', { name: 'About the project' })).toHaveAttribute('href', '/project')
  })

  it('does not reveal the link-only architecture page', () => {
    window.history.pushState({}, '', ROADMAP_PATH)
    render(<App />)
    expect(document.querySelector('a[href*="architecture"]')).toBeNull()
  })
})
