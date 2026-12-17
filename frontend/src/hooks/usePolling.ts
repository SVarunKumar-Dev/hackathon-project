import { useEffect, useRef, useState } from 'react'

export interface PollingState<T> {
  data: T | null
  error: unknown
  /** True until the first request settles. */
  isLoading: boolean
  lastUpdated: Date | null
}

/**
 * Calls `fetcher` repeatedly. The next call is scheduled only after the previous
 * one settles (no overlap), nothing is scheduled while the tab is hidden, and a
 * fetch happens immediately when the tab becomes visible again.
 * Unmounting aborts the in-flight request.
 */
export function usePolling<T>(
  fetcher: (signal: AbortSignal) => Promise<T>,
  intervalMs = 5000,
): PollingState<T> {
  const [state, setState] = useState<PollingState<T>>({
    data: null,
    error: null,
    isLoading: true,
    lastUpdated: null,
  })
  const fetcherRef = useRef(fetcher)

  useEffect(() => {
    fetcherRef.current = fetcher
  })

  useEffect(() => {
    let cancelled = false
    let inFlight = false
    let timer: ReturnType<typeof setTimeout> | undefined
    let controller: AbortController | undefined

    const schedule = () => {
      clearTimeout(timer)
      if (!cancelled && !document.hidden) timer = setTimeout(tick, intervalMs)
    }

    async function tick() {
      if (cancelled || inFlight || document.hidden) return
      inFlight = true
      controller = new AbortController()
      try {
        const data = await fetcherRef.current(controller.signal)
        if (cancelled) return
        setState({ data, error: null, isLoading: false, lastUpdated: new Date() })
      } catch (error) {
        if (cancelled) return
        setState((prev) => ({ ...prev, error, isLoading: false }))
      } finally {
        inFlight = false
        schedule()
      }
    }

    const onVisibility = () => {
      clearTimeout(timer)
      if (!document.hidden) void tick()
    }

    document.addEventListener('visibilitychange', onVisibility)
    void tick()

    return () => {
      cancelled = true
      clearTimeout(timer)
      controller?.abort()
      document.removeEventListener('visibilitychange', onVisibility)
    }
  }, [intervalMs])

  return state
}
