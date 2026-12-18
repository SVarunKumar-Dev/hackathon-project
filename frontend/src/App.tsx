import { useCallback, useState } from 'react'
import { ArchitecturePage } from './components/ArchitecturePage'
import { Dashboard } from './components/Dashboard'
import { ProjectPage } from './components/ProjectPage'
import { RoadmapPage } from './components/RoadmapPage'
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

/** Unlisted: shared by link only. Do not link to it from any screen. */
export const ARCHITECTURE_PATH = '/architecture'

/** Public, linked from the project page. */
export const ROADMAP_PATH = '/roadmap'

function currentPath(): string {
  return window.location.pathname.replace(/\/+$/, '')
}

export default function App() {
  // These pages are public: they never read the token or call the API.
  if (currentPath() === ARCHITECTURE_PATH) {
    return (
      <main>
        <ArchitecturePage />
      </main>
    )
  }
  if (currentPath() === ROADMAP_PATH) {
    return (
      <main>
        <RoadmapPage />
      </main>
    )
  }
  if (currentPath() === PROJECT_PATH) {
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
    <main className={token ? 'app-main' : undefined}>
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
