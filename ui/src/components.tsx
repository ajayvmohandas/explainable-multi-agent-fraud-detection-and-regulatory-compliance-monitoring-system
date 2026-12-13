import type { ReactNode } from 'react'

export const amount = new Intl.NumberFormat(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 3 })
export const pct = (value: number | null | undefined) => value == null ? '—' : (value * 100).toFixed(2) + '%'
export const label = (value: string | null | undefined) => value?.replaceAll('_', ' ').replaceAll('-', ' ') || 'Unavailable'
export const failure = (error: unknown) => error instanceof Error ? error.message : 'Request failed.'

export function Badge({ value }: { value: string | null | undefined }) {
  const shade = ['critical', 'high', 'FAIL', 'RECOMMEND_BLOCK', 'FAILED'].includes(value ?? '') ? 'critical' :
    ['medium', 'WARN', 'REVIEW', 'OPEN', 'ESCALATED', 'UNKNOWN', 'PARTIAL', 'incomplete'].includes(value ?? '') ? 'warning' :
    ['low', 'PASS', 'APPROVE_SIMULATED', 'READY', 'RESOLVED', 'COMPLETED', 'APPROVED'].includes(value ?? '') ? 'good' : 'neutral'
  return <span className={'badge ' + shade}>{label(value)}</span>
}

export function Notice({ children, tone = 'neutral' }: { children: ReactNode; tone?: string }) {
  return <div className={'notice ' + tone} role={tone === 'error' ? 'alert' : 'status'}>{children}</div>
}

export function Panel({ title, description, children, action, className }: {
  title: string; description?: string; children: ReactNode; action?: ReactNode; className?: string
}) {
  return <section className={className ? 'panel ' + className : 'panel'}><header className="panel-header">
    <div><h2>{title}</h2>{description && <p>{description}</p>}</div>{action}</header>{children}</section>
}

export function Heading({ title, description, action }: { title: string; description: string; action?: ReactNode }) {
  return <header className="page-heading"><div><h1>{title}</h1><p>{description}</p></div>{action}</header>
}
