import type { MetricsResponse } from '../api/types'

export function MetricCards({ metrics }: { metrics: MetricsResponse }) {
  const cards: Array<{ label: string; value: string; tone: string }> = [
    { label: 'Total', value: String(metrics.total), tone: 'neutral' },
    { label: 'Allowed', value: String(metrics.byDecision.allow ?? 0), tone: 'allow' },
    { label: 'Blocked', value: String(metrics.byDecision.block ?? 0), tone: 'block' },
    { label: 'Review', value: String(metrics.byDecision.review ?? 0), tone: 'review' },
    { label: 'p95 latency', value: `${metrics.p95LatencyMs} ms`, tone: 'neutral' },
  ]
  return (
    <section aria-label="Key metrics" className="cards">
      {cards.map((c) => (
        <div key={c.label} className={`card metric metric-${c.tone}`}>
          <div className="metric-label">{c.label}</div>
          <div className="metric-value" data-testid={`metric-${c.label}`}>
            {c.value}
          </div>
        </div>
      ))}
    </section>
  )
}
