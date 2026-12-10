import type { ReactNode } from 'react'

export default function MetricCard({
  label,
  value,
  hint,
  icon,
  tone = 'neutral',
}: {
  label: string
  value: string
  hint?: string
  icon: ReactNode
  tone?: 'neutral' | 'positive' | 'negative' | 'violet'
}) {
  return (
    <article className={`metric-card metric-${tone}`}>
      <div className="metric-top">
        <span>{label}</span>
        <span className="metric-icon">{icon}</span>
      </div>
      <strong className="financial-number">{value}</strong>
      {hint && <span className="metric-hint">{hint}</span>}
    </article>
  )
}
