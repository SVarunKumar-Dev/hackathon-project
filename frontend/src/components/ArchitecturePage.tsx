/**
 * Architecture overview at /architecture. Unlisted: no screen links here, it is shared by
 * link only. It is still PUBLIC (anyone with the URL can open it), so never put project ids,
 * account names, secret names or tokens on this page. Static: no sign-in, no API calls.
 */

interface BoxProps {
  x: number
  y: number
  w: number
  h: number
  title: string
  lines?: string[]
  accent?: boolean
}

function Box({ x, y, w, h, title, lines = [], accent = false }: BoxProps) {
  const top = y + h / 2 - (lines.length * 18) / 2 + 5
  return (
    <g>
      <rect className={accent ? 'arch-box arch-box-accent' : 'arch-box'} x={x} y={y} width={w} height={h} rx={10} />
      <text className={accent ? 'arch-title arch-on-accent' : 'arch-title'} x={x + w / 2} y={top}>
        {title}
      </text>
      {lines.map((line, i) => (
        <text
          key={line}
          className={accent ? 'arch-line arch-on-accent' : 'arch-line'}
          x={x + w / 2}
          y={top + 18 * (i + 1)}
        >
          {line}
        </text>
      ))}
    </g>
  )
}

function Arrow({ d, label, x, y }: { d: string; label?: string; x?: number; y?: number }) {
  return (
    <g>
      <path className="arch-arrow" d={d} markerEnd="url(#arch-head)" />
      {label && (
        <text className="arch-label" x={x} y={y}>
          {label}
        </text>
      )}
    </g>
  )
}

function SystemDiagram() {
  return (
    <svg
      className="arch-svg"
      viewBox="0 0 1100 450"
      role="img"
      aria-label="System diagram: the mobile app and the admin dashboard call Firebase Hosting, which forwards API calls to the gateway on Cloud Run. The gateway sends only masked text to the AI provider."
    >
      <defs>
        <marker id="arch-head" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto">
          <path className="arch-head" d="M0 0L10 5L0 10z" />
        </marker>
      </defs>

      <Box x={20} y={90} w={200} h={100} title="Mobile app" lines={['Flutter, Android', 'Encrypted chat history']} />
      <Box x={20} y={305} w={200} h={100} title="Admin dashboard" lines={['React, TypeScript', 'Runs in the browser']} />
      <Box x={310} y={90} w={160} h={315} title="Firebase Hosting" lines={['Serves the web pages', 'Forwards API calls']} />

      <rect className="arch-zone" x={560} y={30} width={270} height={400} rx={12} />
      <text className="arch-title" x={695} y={60}>
        Gateway on Cloud Run
      </text>
      <Box x={580} y={85} w={230} h={110} title="Chat pipeline" lines={['Mask, check, answer,', 'check the reply']} accent />
      <Box x={580} y={235} w={108} h={64} title="Bank data" lines={['Synthetic']} />
      <Box x={702} y={235} w={108} h={64} title="Audit log" lines={['In memory']} />
      <Box x={580} y={339} w={230} h={66} title="Admin API" lines={['Audit, metrics, AI switch']} />

      <Box x={940} y={85} w={150} h={110} title="AI provider" lines={['Safety check', 'Reply writing']} />
      <Box x={940} y={322} w={150} h={100} title="Secret Manager" lines={['Tokens, API key']} />

      <Arrow d="M220 140H308" label="message" x={264} y={130} />
      <Arrow d="M220 372H308" label="admin" x={264} y={362} />
      <Arrow d="M470 140H578" label="/v1/chat" x={514} y={130} />
      <Arrow d="M470 372H578" label="admin API" x={514} y={362} />
      <Arrow d="M634 195V233" />
      <Arrow d="M756 195V233" />
      <Arrow d="M756 339V301" />
      <Arrow d="M810 140H938" label="masked text" x={885} y={130} />
      <Arrow d="M940 372H832" label="at startup" x={885} y={362} />
    </svg>
  )
}

const PIPELINE = [
  {
    step: 'Identify',
    what: 'Read the customer from the token. An ID written in the message is never used.',
    stop: '401 or 403',
  },
  {
    step: 'Normalise',
    what: 'Remove hidden characters and turn Hindi, Tamil and other digits into 0–9.',
    stop: '',
  },
  {
    step: 'Mask',
    what: 'Replace Aadhaar, PAN and phone numbers with placeholders. Every later step sees only this text.',
    stop: '',
  },
  { step: 'Attack rules', what: 'Fixed patterns for known attacks. No AI call.', stop: 'Block' },
  { step: 'AI safety check', what: 'First AI call: allow, block or review.', stop: 'Block or review' },
  {
    step: 'Fetch facts',
    what: 'Work out the request (for example balance or loan) and read only this customer’s data.',
    stop: '',
  },
  { step: 'Write reply', what: 'Second AI call: answer from those facts, in the customer’s language.', stop: '' },
  {
    step: 'Output guard',
    what: 'Look for personal numbers, system prompt text or another customer’s data in the reply.',
    stop: 'Block',
  },
  { step: 'Audit', what: 'Save the decision, reason, timing and masked text.', stop: '' },
]

const LAYERS = [
  { name: 'API', what: 'HTTP routes, token checks, request and response formats, error codes.' },
  { name: 'Application', what: 'The chat pipeline, normaliser, attack rules, intent detection and output guard.' },
  { name: 'Domain', what: 'Core types, plus the interfaces the pipeline depends on. Knows nothing about the web or AI vendors.' },
  { name: 'Infrastructure', what: 'The replaceable parts: masker, AI providers, bank data and audit store.' },
]

const DECISIONS = [
  {
    title: 'Mask before anything else',
    why: 'The AI, the audit log and the attack rules all work on masked text, so a later mistake cannot expose a number that was already masked.',
  },
  {
    title: 'Fail closed',
    why: 'If the AI is slow, down or gives an invalid answer, the customer gets a 503 error instead of an unchecked reply.',
  },
  {
    title: 'Rules first, then AI',
    why: 'Known attacks are stopped without an AI call. The AI check handles wording the rules do not cover.',
  },
  {
    title: 'Replaceable AI provider',
    why: 'OpenAI, Anthropic, Groq and Ollama share one interface. An admin can switch at runtime, after a test call to the new provider succeeds.',
  },
  {
    title: 'One web address',
    why: 'Hosting forwards API calls to the gateway, so the dashboard and the API share an origin and the browser policy can stay strict.',
  },
]

const LIMITS = [
  'Bank data is synthetic. There is no connection to a real bank.',
  'The audit log and metrics are in memory: a restart or a new version clears them. The gateway runs as a single instance for this reason.',
  'Sign-in uses fixed demo tokens. A real product needs user accounts and expiring sessions.',
  'Masking is pattern-based. Numbers hidden in unusual ways, such as reversed or encoded, can be missed.',
  'Voice input is built but turned off.',
]

export function ArchitecturePage() {
  return (
    <div className="project">
      <header className="topbar">
        <h1>Kaval AI architecture</h1>
      </header>

      <section className="card" aria-labelledby="arch-system">
        <h2 id="arch-system">System overview</h2>
        <p>
          The gateway sits between the customer and the AI. The AI provider never receives the original message, only
          the masked version.
        </p>
        <div className="table-scroll" role="region" aria-label="System diagram, scrollable" tabIndex={0}>
          <SystemDiagram />
        </div>
      </section>

      <section className="card" aria-labelledby="arch-pipeline">
        <h2 id="arch-pipeline">The chat pipeline</h2>
        <p>Steps run in order. A block or review skips straight to the audit step with a fixed reply.</p>
        <ol className="arch-flow">
          {PIPELINE.map((p) => (
            <li key={p.step}>
              <div>
                <strong>{p.step}</strong>
                {p.stop && <span className="pill pill-review">Can stop: {p.stop}</span>}
              </div>
              <p className="small">{p.what}</p>
            </li>
          ))}
        </ol>
        <p className="small muted">
          If either AI call fails, the request ends with a 503 error. Failed requests are not in the audit log.
        </p>
      </section>

      <section className="card" aria-labelledby="arch-layers">
        <h2 id="arch-layers">Inside the gateway</h2>
        <p>
          Clean architecture: the domain layer depends on nothing else, and one wiring module connects the parts.
        </p>
        <div className="table-scroll">
          <table>
            <tbody>
              {LAYERS.map((l) => (
                <tr key={l.name}>
                  <th scope="row">{l.name}</th>
                  <td>{l.what}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p className="small muted">The mobile app has matching data, domain and presentation layers.</p>
      </section>

      <section className="card" aria-labelledby="arch-decisions">
        <h2 id="arch-decisions">Design decisions</h2>
        <ul>
          {DECISIONS.map((d) => (
            <li key={d.title}>
              <strong>{d.title}.</strong> {d.why}
            </li>
          ))}
        </ul>
      </section>

      <section className="card" aria-labelledby="arch-limits">
        <h2 id="arch-limits">Demo limits</h2>
        <ul>
          {LIMITS.map((l) => (
            <li key={l}>{l}</li>
          ))}
        </ul>
      </section>
    </div>
  )
}
