import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it } from 'vitest'
import { item } from '../test/fixtures'
import { AuditTable } from './AuditTable'

const items = [
  item({ requestId: 'a', decision: 'allow', language: 'english', maskedMessage: 'msg-allow' }),
  item({
    requestId: 'b',
    decision: 'block',
    reasonCode: 'PROMPT_INJECTION',
    language: 'tanglish',
    maskedMessage: 'msg-block',
  }),
  item({
    requestId: 'c',
    decision: 'review',
    language: 'tanglish',
    maskedMessage: 'my pan [PAN]',
    maskedEntities: ['PAN'],
  }),
]

describe('AuditTable', () => {
  it('shows empty state', () => {
    render(<AuditTable items={[]} />)
    expect(screen.getByText('No audit items yet.')).toBeInTheDocument()
  })

  it('renders rows with reason and entities', () => {
    render(<AuditTable items={items} />)
    expect(screen.getAllByRole('row')).toHaveLength(4) // header + 3
    expect(screen.getByText('PROMPT_INJECTION')).toBeInTheDocument()
    expect(screen.getByText('my pan [PAN]')).toBeInTheDocument()
  })

  it('filters by decision and language', async () => {
    const user = userEvent.setup()
    render(<AuditTable items={items} />)

    await user.selectOptions(screen.getByLabelText('Decision'), 'block')
    expect(screen.getByText('msg-block')).toBeInTheDocument()
    expect(screen.queryByText('msg-allow')).not.toBeInTheDocument()

    await user.selectOptions(screen.getByLabelText('Decision'), 'all')
    await user.selectOptions(screen.getByLabelText('Language'), 'tanglish')
    const rows = screen.getAllByRole('row').slice(1)
    expect(rows).toHaveLength(2)
    expect(within(rows[0]).getByText('block')).toBeInTheDocument()
  })

  it('shows a no-match state when filters exclude everything', async () => {
    const user = userEvent.setup()
    render(<AuditTable items={items} />)
    await user.selectOptions(screen.getByLabelText('Decision'), 'allow')
    await user.selectOptions(screen.getByLabelText('Language'), 'tanglish')
    expect(screen.getByText('No items match the current filters.')).toBeInTheDocument()
  })

  it('renders message text as plain text, never HTML', () => {
    const evil = '<img src=x onerror="alert(1)"><b>bold</b>'
    const { container } = render(<AuditTable items={[item({ maskedMessage: evil })]} />)
    expect(screen.getByText(evil)).toBeInTheDocument()
    expect(container.querySelector('img')).toBeNull()
    expect(container.querySelector('b')).toBeNull()
  })
})
