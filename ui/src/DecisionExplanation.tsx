import type { ShortExplanation } from './api'

export function DecisionExplanation({ explanation }: { explanation?: ShortExplanation }) {
  if (!explanation) return null
  return <section className="decision-explanation" aria-live="polite">
    <div className="decision-explanation-header">
      <h3>Why this decision</h3>
      <span className="badge neutral">{explanation.source === 'foundry' ? 'Microsoft Foundry' : 'Decision evidence'}</span>
    </div>
    <p>{explanation.text}</p>
    {explanation.status === 'PENDING' && <small>Preparing the Foundry explanation…</small>}
    {explanation.status === 'FALLBACK' && <small>The Foundry request was unavailable. The summary uses recorded assessment evidence.</small>}
  </section>
}
