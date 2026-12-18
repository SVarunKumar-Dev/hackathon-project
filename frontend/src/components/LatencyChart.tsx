import type { AuditItem } from '../api/types'
import { Icon } from './Icon'

const MAX_BARS = 30

/** Response time of the latest requests, oldest on the left, coloured by decision. */
export function LatencyChart({ items }: { items: AuditItem[] }) {
  const shown = items.slice(0, MAX_BARS).reverse() // the API returns newest first
  const max = Math.max(1, ...shown.map((i) => i.gatewayLatencyMs))
  return (
    <section className="card" aria-label="Recent response times">
      <h3 className="card-title">
        <Icon name="chart" />
        Recent response times
      </h3>
      {shown.length === 0 ? (
        <p className="empty">
          <Icon name="empty" size={28} />
          No requests yet.
        </p>
      ) : (
        <>
          <div
            className="bars"
            role="img"
            aria-label={`Response times of the last ${shown.length} requests. Slowest: ${max} ms.`}
          >
            {shown.map((i) => (
              <div
                key={i.requestId}
                className={`bars-item bars-${i.decision}`}
                style={{ height: `${Math.max(3, (i.gatewayLatencyMs / max) * 100)}%` }}
                title={`${i.gatewayLatencyMs} ms, ${i.decision}`}
              />
            ))}
          </div>
          <p className="bars-foot small muted">
            <span>Last {shown.length} requests, newest on the right</span>
            <span>Slowest {max} ms</span>
          </p>
        </>
      )}
    </section>
  )
}
