interface Props {
  title: string
  counts: Partial<Record<string, number>>
}

export function CountsPanel({ title, counts }: Props) {
  const rows = Object.entries(counts)
    .filter((e): e is [string, number] => typeof e[1] === 'number')
    .sort((a, b) => b[1] - a[1])
  return (
    <section className="card" aria-label={title}>
      <h3>{title}</h3>
      {rows.length === 0 ? (
        <p className="muted">None yet.</p>
      ) : (
        <ul className="counts">
          {rows.map(([name, count]) => (
            <li key={name}>
              <span>{name}</span>
              <strong>{count}</strong>
            </li>
          ))}
        </ul>
      )}
    </section>
  )
}
