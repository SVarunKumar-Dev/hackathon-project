import { useCallback, useState } from 'react'
import { Dashboard } from './components/Dashboard'
import { TokenForm, type AuthProblem } from './components/TokenForm'

export default function App() {
  // Admin token lives in React state only: never persisted, never in the bundle.
  const [token, setToken] = useState<string | null>(null)
  const [problem, setProblem] = useState<AuthProblem>(null)

  const handleAuthError = useCallback((kind: 'unauthorized' | 'forbidden') => {
    setToken(null)
    setProblem(kind)
  }, [])

  const handleSignOut = useCallback(() => {
    setToken(null)
    setProblem(null)
  }, [])

  return (
    <main>
      {token ? (
        <Dashboard token={token} onAuthError={handleAuthError} onSignOut={handleSignOut} />
      ) : (
        <TokenForm
          problem={problem}
          onSubmit={(t) => {
            setProblem(null)
            setToken(t)
          }}
        />
      )}
    </main>
  )
}
