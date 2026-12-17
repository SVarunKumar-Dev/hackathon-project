import { act, renderHook } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { usePolling } from './usePolling'

function setHidden(hidden: boolean) {
  Object.defineProperty(document, 'hidden', { configurable: true, get: () => hidden })
  document.dispatchEvent(new Event('visibilitychange'))
}

beforeEach(() => {
  vi.useFakeTimers()
  setHidden(false)
})

afterEach(() => {
  vi.useRealTimers()
})

describe('usePolling', () => {
  it('fetches immediately, then every interval', async () => {
    const fetcher = vi.fn().mockResolvedValue('v')
    const { result } = renderHook(() => usePolling(fetcher, 5000))

    expect(result.current.isLoading).toBe(true)
    await act(async () => {})
    expect(fetcher).toHaveBeenCalledTimes(1)
    expect(result.current).toMatchObject({ data: 'v', isLoading: false, error: null })

    await act(async () => {
      await vi.advanceTimersByTimeAsync(5000)
    })
    expect(fetcher).toHaveBeenCalledTimes(2)
  })

  it('never overlaps requests', async () => {
    let resolve!: (v: string) => void
    const fetcher = vi.fn().mockImplementation(
      () => new Promise<string>((r) => (resolve = r)),
    )
    renderHook(() => usePolling(fetcher, 5000))
    await act(async () => {})

    await act(async () => {
      await vi.advanceTimersByTimeAsync(20000)
    })
    expect(fetcher).toHaveBeenCalledTimes(1) // still pending, nothing scheduled

    await act(async () => {
      resolve('done')
    })
    await act(async () => {
      await vi.advanceTimersByTimeAsync(5000)
    })
    expect(fetcher).toHaveBeenCalledTimes(2)
  })

  it('stops while hidden and refreshes when visible again', async () => {
    const fetcher = vi.fn().mockResolvedValue('v')
    renderHook(() => usePolling(fetcher, 5000))
    await act(async () => {})
    expect(fetcher).toHaveBeenCalledTimes(1)

    act(() => setHidden(true))
    await act(async () => {
      await vi.advanceTimersByTimeAsync(30000)
    })
    expect(fetcher).toHaveBeenCalledTimes(1)

    await act(async () => {
      setHidden(false)
    })
    expect(fetcher).toHaveBeenCalledTimes(2)
  })

  it('does not schedule after a request that finishes while hidden', async () => {
    let resolve!: (v: string) => void
    const fetcher = vi.fn().mockImplementation(
      () => new Promise<string>((r) => (resolve = r)),
    )
    renderHook(() => usePolling(fetcher, 5000))
    await act(async () => {})

    act(() => setHidden(true))
    await act(async () => {
      resolve('late')
    })
    await act(async () => {
      await vi.advanceTimersByTimeAsync(30000)
    })
    expect(fetcher).toHaveBeenCalledTimes(1)
  })

  it('keeps last data on error and keeps polling', async () => {
    const fetcher = vi
      .fn()
      .mockResolvedValueOnce('ok')
      .mockRejectedValueOnce(new Error('down'))
      .mockResolvedValueOnce('back')
    const { result } = renderHook(() => usePolling(fetcher, 5000))
    await act(async () => {})
    await act(async () => {
      await vi.advanceTimersByTimeAsync(5000)
    })
    expect(result.current.data).toBe('ok')
    expect(result.current.error).toBeInstanceOf(Error)

    await act(async () => {
      await vi.advanceTimersByTimeAsync(5000)
    })
    expect(result.current).toMatchObject({ data: 'back', error: null })
  })

  it('aborts in-flight request and stops on unmount', async () => {
    let signal!: AbortSignal
    const fetcher = vi.fn().mockImplementation((s: AbortSignal) => {
      signal = s
      return new Promise(() => {})
    })
    const { unmount } = renderHook(() => usePolling(fetcher, 5000))
    await act(async () => {})
    unmount()
    expect(signal.aborted).toBe(true)
    await vi.advanceTimersByTimeAsync(30000)
    expect(fetcher).toHaveBeenCalledTimes(1)
  })
})
