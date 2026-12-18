import { useState } from 'react'
import { DECISIONS, LANGUAGES, type AuditItem, type Decision, type Language } from '../api/types'
import { Icon } from './Icon'

type DecisionFilter = Decision | 'all'
type LanguageFilter = Language | 'all'

export function AuditTable({ items }: { items: AuditItem[] }) {
  const [decision, setDecision] = useState<DecisionFilter>('all')
  const [language, setLanguage] = useState<LanguageFilter>('all')

  const visible = items.filter(
    (i) =>
      (decision === 'all' || i.decision === decision) &&
      (language === 'all' || i.language === language),
  )

  return (
    <section className="card" aria-label="Recent audit items">
      <div className="table-header">
        <h3 className="card-title">
          <Icon name="activity" />
          Recent audit items
        </h3>
        <div className="filters">
          <label>
            Decision
            <select
              value={decision}
              onChange={(e) => setDecision(e.target.value as DecisionFilter)}
            >
              <option value="all">All</option>
              {DECISIONS.map((d) => (
                <option key={d} value={d}>
                  {d}
                </option>
              ))}
            </select>
          </label>
          <label>
            Language
            <select
              value={language}
              onChange={(e) => setLanguage(e.target.value as LanguageFilter)}
            >
              <option value="all">All</option>
              {LANGUAGES.map((l) => (
                <option key={l} value={l}>
                  {l}
                </option>
              ))}
            </select>
          </label>
        </div>
      </div>

      {items.length === 0 ? (
        <p className="empty">
          <Icon name="empty" size={28} />
          No audit items yet.
        </p>
      ) : visible.length === 0 ? (
        <p className="empty">
          <Icon name="empty" size={28} />
          No items match the current filters.
        </p>
      ) : (
        <div className="table-scroll">
          <table>
            <thead>
              <tr>
                <th>Time (UTC)</th>
                <th>Decision</th>
                <th>Reason</th>
                <th>Language</th>
                <th>Mode</th>
                <th>Masked message</th>
                <th>Entities</th>
                <th className="num">Latency</th>
              </tr>
            </thead>
            <tbody>
              {visible.map((i) => (
                <tr key={i.requestId}>
                  <td>{formatTime(i.timestamp)}</td>
                  <td>
                    <span className={`pill pill-${i.decision}`}>
                      <Icon name={i.decision} size={14} />
                      {i.decision}
                    </span>
                  </td>
                  <td>{i.reasonCode ? <code className="reason">{i.reasonCode}</code> : '—'}</td>
                  <td>{i.language}</td>
                  <td>
                    <span className="with-icon">
                      <Icon name={i.inputMode} size={16} />
                      {i.inputMode}
                    </span>
                  </td>
                  {/* Plain text node: React escapes it; never inject as HTML. */}
                  <td className="message">{i.maskedMessage}</td>
                  <td>
                    {i.maskedEntities.length ? (
                      <span className="chips">
                        {i.maskedEntities.map((e) => (
                          <span key={e} className="pill pill-masked">
                            <Icon name={e} size={14} />
                            {e}
                          </span>
                        ))}
                      </span>
                    ) : (
                      '—'
                    )}
                  </td>
                  <td className="num">{i.gatewayLatencyMs} ms</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  )
}

function formatTime(iso: string): string {
  const d = new Date(iso)
  return Number.isNaN(d.getTime()) ? iso : d.toISOString().replace('T', ' ').slice(0, 19)
}
