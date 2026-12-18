import { useEffect, useState, type FormEvent } from 'react'
import { ApiError, apiClient, type KavalClient } from '../api/client'
import { LLM_PROVIDERS, type LlmConfig, type LlmProvider } from '../api/types'
import { Icon } from './Icon'

const PROVIDER_LABEL: Record<LlmProvider, string> = {
  openai: 'OpenAI',
  anthropic: 'Anthropic',
  groq: 'Groq',
  ollama: 'Local (Ollama)',
}

interface Props {
  token: string
  onAuthError: (kind: 'unauthorized' | 'forbidden') => void
  client?: KavalClient
}

type Notice = { kind: 'ok' | 'error'; text: string } | null

/**
 * Switch the gateway's LLM provider. The pasted key lives only in this input until Save,
 * is cleared right after, and is never displayed, logged or stored in the browser.
 */
export function LlmSettings({ token, onAuthError, client = apiClient }: Props) {
  const [active, setActive] = useState<LlmConfig | null>(null)
  const [provider, setProvider] = useState<LlmProvider>('openai')
  const [apiKey, setApiKey] = useState('')
  const [saving, setSaving] = useState(false)
  const [notice, setNotice] = useState<Notice>(null)

  useEffect(() => {
    const controller = new AbortController()
    client
      .getLlmConfig(token, { signal: controller.signal })
      .then((cfg) => {
        setActive(cfg)
        setProvider(cfg.provider)
      })
      .catch((err: unknown) => {
        if (controller.signal.aborted) return
        if (err instanceof ApiError && (err.kind === 'unauthorized' || err.kind === 'forbidden')) {
          onAuthError(err.kind)
          return
        }
        setNotice({ kind: 'error', text: 'Could not load the current LLM setup.' })
      })
    return () => controller.abort()
  }, [client, token, onAuthError])

  const needsKey = provider !== 'ollama'

  async function handleSubmit(e: FormEvent) {
    e.preventDefault()
    const key = needsKey ? apiKey.trim() : ''
    setApiKey('') // never keep the key around, whatever the outcome
    setSaving(true)
    setNotice(null)
    try {
      const cfg = await client.setLlmConfig(token, key ? { provider, apiKey: key } : { provider })
      setActive(cfg)
      setNotice({ kind: 'ok', text: `Switched to ${PROVIDER_LABEL[cfg.provider]}.` })
    } catch (err) {
      if (err instanceof ApiError && (err.kind === 'unauthorized' || err.kind === 'forbidden')) {
        onAuthError(err.kind)
        return
      }
      const text =
        err instanceof ApiError && err.status === 400
          ? `${err.message}`
          : 'Could not switch the LLM. The previous setup is still active.'
      setNotice({ kind: 'error', text })
    } finally {
      setSaving(false)
    }
  }

  return (
    <section className="card llm-settings" aria-label="LLM provider">
      <h3 className="card-title">
        <Icon name="ai" />
        LLM provider
      </h3>
      <p className="llm-active" data-testid="llm-active">
        {active ? (
          <>
            Active: <strong>{PROVIDER_LABEL[active.provider]}</strong> · classifier{' '}
            {active.classifierModel} · chat {active.chatModel} ·{' '}
            {active.provider === 'ollama'
              ? 'no key needed'
              : active.source === 'dashboard'
                ? 'key set from dashboard'
                : 'key from server .env'}
          </>
        ) : (
          'Loading current setup…'
        )}
      </p>

      <form className="llm-form" onSubmit={handleSubmit}>
        <label>
          Provider
          <select
            value={provider}
            onChange={(e) => setProvider(e.target.value as LlmProvider)}
            disabled={saving}
          >
            {LLM_PROVIDERS.map((p) => (
              <option key={p} value={p}>
                {PROVIDER_LABEL[p]}
              </option>
            ))}
          </select>
        </label>
        {needsKey && (
          <label>
            API key
            <input
              type="password"
              autoComplete="off"
              spellCheck={false}
              placeholder="Paste key, or leave empty to use the server .env key"
              value={apiKey}
              onChange={(e) => setApiKey(e.target.value)}
              disabled={saving}
            />
          </label>
        )}
        <button type="submit" disabled={saving}>
          {saving ? 'Checking…' : 'Save'}
        </button>
      </form>
      <p className="small muted with-icon">
        <Icon name="key" size={18} />
        The key is sent to the gateway once, checked with a small test call, and kept in server
        memory only. Use over localhost or HTTPS.
      </p>
      {notice && (
        <p
          role={notice.kind === 'error' ? 'alert' : 'status'}
          className={`banner ${notice.kind === 'error' ? 'banner-error' : 'banner-ok'}`}
        >
          {notice.text}
        </p>
      )}
    </section>
  )
}
