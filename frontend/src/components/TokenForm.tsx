import { useState, type FormEvent } from 'react'

export type AuthProblem = 'unauthorized' | 'forbidden' | null

interface Props {
  onSubmit: (token: string) => void
  problem?: AuthProblem
}

const PROBLEM_TEXT: Record<Exclude<AuthProblem, null>, string> = {
  unauthorized: '401 – The token was rejected. Check it and try again.',
  forbidden: '403 – This token is not an admin token. Use the admin token.',
}

export function TokenForm({ onSubmit, problem = null }: Props) {
  const [value, setValue] = useState('')

  function handleSubmit(e: FormEvent) {
    e.preventDefault()
    const token = value.trim()
    if (!token) return
    setValue('')
    onSubmit(token)
  }

  return (
    <form className="card token-form" onSubmit={handleSubmit}>
      <h2>Admin sign-in</h2>
      <p className="muted">
        Enter the admin token. It is kept in memory only and is lost when you reload the page.
      </p>
      {problem && (
        <p role="alert" className="banner banner-error">
          {PROBLEM_TEXT[problem]}
        </p>
      )}
      <label htmlFor="admin-token">Admin token</label>
      <input
        id="admin-token"
        type="password"
        autoComplete="off"
        spellCheck={false}
        value={value}
        onChange={(e) => setValue(e.target.value)}
      />
      <button type="submit" disabled={!value.trim()}>
        Connect
      </button>
    </form>
  )
}
