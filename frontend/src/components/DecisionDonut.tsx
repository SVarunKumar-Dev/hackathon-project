import { DECISIONS, type Decision } from '../api/types'
import { Icon } from './Icon'

const LABEL: Record<Decision, string> = { allow: 'Allowed', block: 'Blocked', review: 'Review' }

export function DecisionDonut({ counts }: { counts: Partial<Record<Decision, number>> }) {
  const parts = DECISIONS.map((d) => ({ decision: d, count: counts[d] ?? 0 }))
  const total = parts.reduce((sum, p) => sum + p.count, 0)
  return (
    <section className="card" aria-label="Decision split">
      <h3 className="card-title">
        <Icon name="shield" />
        Decision split
      </h3>
      <div className="donut-wrap">
        <svg className="donut" viewBox="0 0 120 120" aria-hidden="true">
          <circle className="donut-track" cx="60" cy="60" r="46" />
          {total > 0 &&
            parts.map((p, i) => {
              // pathLength=100, so every length is a percentage of the ring.
              const before = parts.slice(0, i).reduce((sum, q) => sum + q.count, 0)
              return p.count > 0 ? (
                <circle
                  key={p.decision}
                  className={`donut-part donut-${p.decision}`}
                  cx="60"
                  cy="60"
                  r="46"
                  pathLength={100}
                  strokeDasharray={`${(p.count / total) * 100} 100`}
                  strokeDashoffset={-(before / total) * 100}
                />
              ) : null
            })}
          <text className="donut-value" x="60" y="61">
            {total}
          </text>
          <text className="donut-caption" x="60" y="77">
            messages
          </text>
        </svg>
        <ul className="legend">
          {parts.map((p) => (
            <li key={p.decision}>
              <span className={`dot dot-${p.decision}`} />
              {LABEL[p.decision]}
              <strong>{total > 0 ? `${Math.round((p.count / total) * 100)}%` : '–'}</strong>
            </li>
          ))}
        </ul>
      </div>
    </section>
  )
}
