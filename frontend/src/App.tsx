import { useCallback, useState } from 'react'
import { Dashboard } from './components/Dashboard'
import { ProjectPage } from './components/ProjectPage'
import { TokenForm, type AuthProblem } from './components/TokenForm'

/** localStorage key for the admin token. Kept until Sign out or a 401/403. */
export const TOKEN_STORAGE_KEY = 'kaval.adminToken'

// Storage can be unavailable (private mode, blocked by policy): fall back to memory only.
function loadToken(): string | null {
  try {
    return localStorage.getItem(TOKEN_STORAGE_KEY) || null
  } catch {
    return null
  }
}

function saveToken(token: string): void {
  try {
    localStorage.setItem(TOKEN_STORAGE_KEY, token)
  } catch {
    // memory only
  }
}

function clearToken(): void {
  try {
    localStorage.removeItem(TOKEN_STORAGE_KEY)
  } catch {
    // nothing stored
  }
}

/** Public, sign-in-free project overview. */
export const PROJECT_PATH = '/project'

function isProjectPath(): boolean {
  return window.location.pathname.replace(/\/+$/, '') === PROJECT_PATH
}

export default function App() {
  // The project page is public: it never reads the token or calls the API.
  if (isProjectPath()) {
    return (
      <main>
        <ProjectPage />
      </main>
    )
  }
  return <AdminApp />
}

function AdminApp() {
  // Admin token: in React state and in this browser's localStorage until Sign out.
  // Never in the URL, a cookie or the bundle.
  const [token, setToken] = useState<string | null>(loadToken)
  const [problem, setProblem] = useState<AuthProblem>(null)

  const handleAuthError = useCallback((kind: 'unauthorized' | 'forbidden') => {
    clearToken()
    setToken(null)
    setProblem(kind)
  }, [])

  const handleSignOut = useCallback(() => {
    clearToken()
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
            saveToken(t)
            setProblem(null)
            setToken(t)
          }}
        />
      )}
    </main>
  )
}
