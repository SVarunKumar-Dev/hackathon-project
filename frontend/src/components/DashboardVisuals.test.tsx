import { render, screen, within } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import { item, metrics } from '../test/fixtures'
import { CountsPanel } from './CountsPanel'
import { DecisionDonut } from './DecisionDonut'
import { LatencyChart } from './LatencyChart'
import { MetricCards } from './MetricCards'

describe('dashboard visuals', () => {
  it('metric cards show each share of the total', () => {
    render(<MetricCards metrics={metrics} />)
    expect(screen.getByText('57% of messages')).toBeInTheDocument() // 4 of 7
    expect(screen.getByText('29% of messages')).toBeInTheDocument() // 2 of 7
  })

  it('handles zero messages without NaN', () => {
    const empty = { ...metrics, total: 0, byDecision: { allow: 0, block: 0, review: 0 } }
    const { container } = render(
      <>
        <MetricCards metrics={empty} />
        <DecisionDonut counts={empty.byDecision} />
        <LatencyChart items={[]} />
        <CountsPanel title="By language" icon="language" counts={{}} />
      </>,
    )
    expect(container.innerHTML).not.toContain('NaN')
    expect(container.querySelectorAll('.donut-part')).toHaveLength(0)
    expect(screen.getByText('No requests yet.')).toBeInTheDocument()
  })

  it('donut segments match the counts and follow each other', () => {
    const { container } = render(<DecisionDonut counts={{ allow: 3, block: 1, review: 0 }} />)
    const parts = container.querySelectorAll('.donut-part')
    expect(parts).toHaveLength(2)
    expect(parts[0]).toHaveAttribute('stroke-dasharray', '75 100')
    expect(parts[1]).toHaveAttribute('stroke-dasharray', '25 100')
    expect(parts[1]).toHaveAttribute('stroke-dashoffset', '-75')
    expect(screen.getByRole('region', { name: 'Decision split' })).toHaveTextContent('Allowed75%')
  })

  it('latency chart puts the newest request last, scaled to the slowest', () => {
    render(
      <LatencyChart
        items={[
          item({ decision: 'block', gatewayLatencyMs: 50 }), // newest first, as the API returns
          item({ decision: 'allow', gatewayLatencyMs: 200 }),
        ]}
      />,
    )
    const chart = screen.getByRole('img', { name: /last 2 requests. Slowest: 200 ms/ })
    const bars = [...chart.children] as HTMLElement[]
    expect(bars.map((b) => b.style.height)).toEqual(['100%', '25%'])
    expect(bars[1]).toHaveClass('bars-block')
  })

  it('count bars are relative to the largest row', () => {
    render(<CountsPanel title="By language" icon="language" counts={{ english: 2, tanglish: 8 }} />)
    const rows = within(screen.getByRole('region', { name: 'By language' })).getAllByRole('listitem')
    expect(rows[0]).toHaveTextContent('tanglish8')
    expect((rows[1].querySelector('.bar-fill') as HTMLElement).style.width).toBe('25%')
  })
})
