import type { MetricsResponse } from '../api/types'
import { Icon, type IconName } from './Icon'

function share(count: number, total: number): string {
  return total > 0 ? `${Math.round((count / total) * 100)}% of messages` : 'No messages yet'
}

export function MetricCards({ metrics }: { metrics: MetricsResponse }) {
  const { total, byDecision } = metrics
  const allow = byDecision.allow ?? 0
  const block = byDecision.block ?? 0
  const review = byDecision.review ?? 0
  const cards: Array<{ label: string; value: string; tone: string; icon: IconName; hint: string }> = [
    { label: 'Total', value: String(total), tone: 'neutral', icon: 'messages', hint: 'Messages checked' },
    { label: 'Allowed', value: String(allow), tone: 'allow', icon: 'allow', hint: share(allow, total) },
    { label: 'Blocked', value: String(block), tone: 'block', icon: 'block', hint: share(block, total) },
    { label: 'Review', value: String(review), tone: 'review', icon: 'review', hint: share(review, total) },
    {
      label: 'p95 latency',
      value: `${metrics.p95LatencyMs} ms`,
      tone: 'neutral',
      icon: 'speed',
      hint: '95% are this fast or faster',
    },
  ]
  return (
    <section aria-label="Key metrics" className="cards">
      {cards.map((c) => (
        <div key={c.label} className={`card metric metric-${c.tone}`}>
          <div className="metric-top">
            <span className="metric-label">{c.label}</span>
            <span className="icon-badge">
              <Icon name={c.icon} />
            </span>
          </div>
          <div className="metric-value" data-testid={`metric-${c.label}`}>
            {c.value}
          </div>
          <div className="metric-hint">{c.hint}</div>
        </div>
      ))}
    </section>
  )
}
