import { Icon, type IconName } from './Icon'

interface Props {
  title: string
  counts: Partial<Record<string, number>>
  icon: IconName
  /** Icon per row name, when there is one. */
  rowIcons?: Partial<Record<string, IconName>>
  tone?: 'primary' | 'masked'
}

/** Ranked bars. Each bar is relative to the largest row; the number is the real count. */
export function CountsPanel({ title, counts, icon, rowIcons = {}, tone = 'primary' }: Props) {
  const rows = Object.entries(counts)
    .filter((e): e is [string, number] => typeof e[1] === 'number')
    .sort((a, b) => b[1] - a[1])
  const max = Math.max(1, ...rows.map(([, count]) => count))
  return (
    <section className="card" aria-label={title}>
      <h3 className="card-title">
        <Icon name={icon} />
        {title}
      </h3>
      {rows.length === 0 ? (
        <p className="empty">
          <Icon name="empty" size={28} />
          None yet.
        </p>
      ) : (
        <ul className="counts">
          {rows.map(([name, count]) => {
            const rowIcon = rowIcons[name]
            return (
              <li key={name}>
                <div className="counts-row">
                  <span className="counts-name">
                    {rowIcon && <Icon name={rowIcon} size={18} />}
                    {name}
                  </span>
                  <strong>{count}</strong>
                </div>
                <div className="bar" aria-hidden="true">
                  <div className={`bar-fill bar-${tone}`} style={{ width: `${(count / max) * 100}%` }} />
                </div>
              </li>
            )
          })}
        </ul>
      )}
    </section>
  )
}
