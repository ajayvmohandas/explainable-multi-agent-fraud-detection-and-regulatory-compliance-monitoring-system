import { useEffect, useRef, useState, type ChangeEvent, type CSSProperties, type FormEvent } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Link, useSearchParams } from 'react-router-dom'
import { api, ApiError, isAnalysisPending, mutate, type Accepted, type Assessment, type Case, type Identity, type Listing, type Run, type Submission } from './api'
import { amount, failure, label, Notice, Panel, pct } from './components'
import { DecisionExplanation } from './DecisionExplanation'
import { predictionSamples, sampleSourceId, sampleTransactionId } from './predictionSample'

const advancedNumeric = [
  'C1', 'C2', 'C3', 'C5', 'C6', 'C7', 'C9', 'C11', 'C13', 'C14', 'D1', 'D2', 'D4', 'D10', 'D15',
  'V12', 'V56', 'V70', 'V83', 'V91', 'V94', 'V187', 'V201', 'V258', 'V283', 'V307', 'V317',
  'id_01', 'id_02', 'id_05', 'id_06', 'id_13', 'id_19', 'id_20',
] as const
const advancedCategory = ['M4', 'M6', 'id_12', 'id_15', 'id_16', 'id_28', 'id_29'] as const
const numericFields = ['card1', 'addr1', ...advancedNumeric] as const
const categoryFields = ['card4', 'card6', 'P_emaildomain', 'R_emaildomain', 'DeviceType', 'DeviceInfo', ...advancedCategory] as const
const products = ['C', 'H', 'R', 'S', 'W']
const networks = ['visa', 'mastercard', 'american express', 'discover']
const cardCategories = ['debit', 'credit', 'debit or credit', 'charge card']
const devices = ['desktop', 'mobile']
const deviceInfoOptions = ['Windows', 'macOS', 'Linux', 'Android', 'iOS', 'Other']
const recentFilters = { source: 'simulated', order: 'recent' }
const recentQuery = new URLSearchParams({ ...recentFilters, page_size: '2' })
type DraftField = 'source_id' | 'TransactionDT' | 'TransactionAmt' | 'ProductCD'
  | typeof numericFields[number] | typeof categoryFields[number]
type Draft = Partial<Record<DraftField, string>>
const exampleDraft: Draft = {
  source_id: '2987000', TransactionAmt: '150.00', TransactionDT: '86400', ProductCD: 'W',
  card4: 'visa', card6: 'debit', card1: '13926', addr1: '315', P_emaildomain: 'gmail.com',
  DeviceType: 'desktop', DeviceInfo: 'Windows',
}

function submission(draft: Draft, sample: boolean): Submission {
  const transactionId = draft.source_id ?? ''
  const body: Submission = {
    source_id: sample ? sampleSourceId(transactionId) : transactionId,
    TransactionDT: Number(draft.TransactionDT),
    TransactionAmt: Number(draft.TransactionAmt),
    ProductCD: draft.ProductCD as Submission['ProductCD'],
    feature_schema: 'ieee-cis-v1',
    synthetic: !sample,
    mode: 'always-run',
  }
  for (const key of numericFields) {
    const value = draft[key]
    if (value) body[key] = Number(value)
  }
  for (const key of categoryFields) {
    const value = draft[key]?.trim()
    if (value) body[key] = value
  }
  return body
}

const recommendations: Record<string, string> = {
  APPROVE_SIMULATED: 'Continue monitoring this simulated transaction.',
  REVIEW: 'Request verification or send to manual review.',
  RECOMMEND_BLOCK: 'Recommend blocking this simulated transaction and send the case for manual review.',
}

function RiskMeter({ score = null, band = '' }: { score?: number | null; band?: string }) {
  const style = {
    '--meter-progress': `${(score ?? 0) / 2}%`,
    '--meter-angle': `${180 + (score ?? 0) * 1.8}deg`,
  } as CSSProperties
  return <div className={`prediction-meter ${band}`}>
    <div className="prediction-dial" style={style}>
      <div className="prediction-arc" aria-hidden="true" />
      <span className="prediction-cap track-start" aria-hidden="true" />
      <span className="prediction-cap" aria-hidden="true" />
      {score != null && score > 0 && <>
        <span className="prediction-cap fill-start" aria-hidden="true" />
        <span className="prediction-cap fill-end" aria-hidden="true" />
      </>}
      <div className="prediction-reading" role={score == null ? undefined : 'meter'}
        aria-label={score == null ? undefined : 'Fraud risk score'} aria-valuemin={score == null ? undefined : 0}
        aria-valuemax={score == null ? undefined : 100} aria-valuenow={score ?? undefined}
        aria-valuetext={score == null ? undefined : score.toFixed(1) + ' out of 100'}>
        <strong>{score == null ? '—' : score.toFixed(1) + '%'}</strong>
        <span>Fraud risk score</span>
      </div>
    </div>
    {band && <span className="prediction-band">{label(band)}{band !== 'incomplete' && ' risk'}</span>}
  </div>
}

function AssessmentResult({ assessment, transaction, caseLink }: {
  assessment?: Assessment; transaction?: Case; caseLink?: string
}) {
  const fraud = assessment?.fraud
  const modelDecision = assessment && !fraud ? 'Unavailable' : fraud?.flag === false ? 'Below fraud threshold' : 'Flagged for review'
  const datasetId = sampleTransactionId(transaction?.source_id)
  const inputSource = datasetId ? 'IEEE-CIS sample record' : 'Simulated entry'
  const recommendation = assessment?.recommendation ?? 'REVIEW'
  return <>
    <RiskMeter score={assessment ? assessment.risk.score : 78.6} band={assessment?.risk.band ?? 'high'} />
    <dl className="prediction-facts">
      <div><dt>Transaction ID</dt><dd><strong>{datasetId ?? transaction?.source_id ?? exampleDraft.source_id}</strong></dd></div>
      <div><dt>Model decision</dt><dd>{modelDecision}</dd></div>
      <div><dt>Review threshold</dt><dd>{assessment ? pct(fraud?.threshold) : '70% (demo)'}</dd></div>
      {assessment && <div><dt>Fraud probability</dt><dd>{pct(fraud?.probability)}</dd></div>}
    </dl>
    <div className={`prediction-action ${assessment?.review_required === false ? 'monitor' : 'review'}`}>
      <span className="prediction-action-icon" aria-hidden="true">{assessment?.review_required === false ? '✓' : '!'}</span>
      <div><strong>Recommended action</strong>
        <p>{recommendations[recommendation] ?? label(recommendation)}</p></div>
    </div>
    <DecisionExplanation explanation={assessment?.short_explanation} />
    <p className="prediction-tip"><span className="prediction-info" aria-hidden="true">i</span> Use this score to prioritize case review.</p>
    {assessment?.scoring_error && <Notice tone="error">{label(assessment.scoring_error)}</Notice>}
    <section className="prediction-context">
      <h3>Prediction context</h3>
      <dl className="prediction-facts">
        <div><dt>Input source</dt><dd>{assessment ? inputSource : 'Sample record'}</dd></div>
        <div><dt>Identity information</dt><dd>{assessment?.monitoring.identity_present === false ? 'Unavailable' : 'Available'}</dd></div>
        <div><dt>Explanation</dt><dd>{caseLink ? <Link to={caseLink}>View case evidence</Link> : 'Run model to view feature contributions'}</dd></div>
      </dl>
    </section>
  </>
}

function RecentAssessments() {
  const recent = useQuery({
    queryKey: ['transactions', recentQuery.toString()],
    queryFn: () => api<Listing>('/api/v1/transactions', { query: recentQuery }),
  })
  return <Panel title="Recent assessments" className="prediction-card prediction-history"
    action={<Link to={'/transactions?' + new URLSearchParams(recentFilters)}>View all <span aria-hidden="true">→</span></Link>}>
    {recent.error && <Notice tone="error">{failure(recent.error)}</Notice>}
    {recent.isPending && <div className="empty">Loading recent assessments…</div>}
    {recent.data && (recent.data.items.length === 0 ? <div className="empty">No individual assessments yet.</div> :
      <div className="scroll"><table>
        <thead><tr><th>Transaction ID</th><th>Amount</th><th>Risk score</th><th>Status</th><th>Action</th></tr></thead>
        <tbody>{recent.data.items.map(row => {
          const transactionId = sampleTransactionId(row.source_id) ?? row.source_id
          return <tr key={row.run_id}>
            <td>{transactionId}</td><td>{amount.format(row.amount)}</td>
            <td>{row.risk_score == null ? '—' : row.risk_score.toFixed(1) + '%'}</td>
            <td><span className={`history-status ${row.risk_band ?? ''}`}>
              <span>{label(row.risk_band ?? row.status)}{row.risk_band && row.risk_band !== 'incomplete' ? ' risk' : ''}</span>
            </span></td>
            <td><Link className="button outline-button history-link" to={'?' + new URLSearchParams({ case: row.case_id, run: row.run_id })}
              aria-label={'View assessment for ' + transactionId}>{row.recommendation === 'REVIEW' || row.recommendation === 'RECOMMEND_BLOCK' ? 'Review' : 'View'}</Link></td>
          </tr>
        })}</tbody>
      </table></div>)}
    <div className="panel-footer">Research data · Decision thresholds require validation before production use.</div>
  </Panel>
}

export function FraudPrediction({ user }: { user: Identity }) {
  const cache = useQueryClient()
  const [params, setParams] = useSearchParams()
  const [draft, setDraft] = useState<Draft>(() => params.has('run') ? {} : { ...exampleDraft })
  const [sampleId, setSampleId] = useState('')
  const [illustrative, setIllustrative] = useState(true)
  const resultPanel = useRef<HTMLDivElement>(null)
  const caseId = params.get('case') ?? ''
  const runId = params.get('run') ?? ''
  const viewingResult = Boolean(caseId && runId)
  const canScore = user.permissions.includes('score')
  const transaction = useQuery({
    queryKey: ['case', caseId],
    queryFn: () => api<Case>('/api/v1/cases/{case_id}', { params: { case_id: caseId } }),
    enabled: viewingResult,
  })
  const run = useQuery({
    queryKey: ['run', runId, caseId],
    queryFn: () => api<Run>('/api/v1/cases/{case_id}/runs/{run_id}', { params: { case_id: caseId, run_id: runId } }),
    enabled: viewingResult,
    refetchInterval: query => isAnalysisPending(query.state.data) ? 1000 : false,
  })
  const record = useMutation({
    mutationFn: (body: Submission) => mutate<Accepted>('/api/v1/transactions', user, body),
    onSuccess: result => {
      if (result.case_id && result.run_id) setParams({ case: result.case_id, run: result.run_id })
      void cache.invalidateQueries({ queryKey: ['transactions'] })
    },
  })
  const runStatus = run.data?.status
  useEffect(() => {
    if (runStatus && runStatus !== 'PENDING') void cache.invalidateQueries({ queryKey: ['transactions'] })
  }, [cache, runId, runStatus])
  useEffect(() => {
    if (viewingResult) resultPanel.current?.scrollIntoView({ block: 'nearest' })
  }, [caseId, runId, viewingResult])

  const analyzing = record.isPending || (viewingResult && (run.isPending || runStatus === 'PENDING'))
  const showIllustration = illustrative && !viewingResult && !analyzing
  const caseLink = '/cases/' + caseId + '?run=' + runId
  const resultError = transaction.error ?? run.error

  function change(field: DraftField, value: string) {
    const editedSampleId = sampleId && field !== 'source_id' && sampleSourceId(sampleId) + '-' + crypto.randomUUID().slice(0, 8)
    setDraft(current => ({ ...current, [field]: value, ...(editedSampleId && { source_id: editedSampleId }) }))
    setSampleId('')
    setIllustrative(false)
    record.reset()
  }

  function loadSample(transactionId: string) {
    const sample = predictionSamples.find(record => record.source_id === transactionId)
    if (!sample) return
    setDraft(Object.fromEntries(Object.entries(sample).map(([key, value]) => [key, String(value)])))
    setSampleId(transactionId)
    setIllustrative(false)
    setParams({}, { replace: true })
    record.reset()
  }

  function reset() {
    setDraft({})
    setSampleId('')
    setIllustrative(false)
    record.reset()
    setParams({}, { replace: true })
  }

  function analyze(event: FormEvent) {
    event.preventDefault()
    if (canScore && !analyzing) {
      setIllustrative(false)
      record.mutate(submission(draft, Boolean(sampleId)))
    }
  }

  const field = (name: DraftField) => ({
    value: draft[name] ?? '',
    onChange: (event: ChangeEvent<HTMLInputElement | HTMLSelectElement>) => change(name, event.target.value),
  })
  const selectField = (name: DraftField, title: string, values: string[], required = false) => {
    const labelId = 'prediction-label-' + name
    const current = draft[name]
    const choices = current && !values.includes(current) ? [...values, current] : values
    return <label><span id={labelId}>{title}</span>
      <select {...field(name)} aria-labelledby={labelId} required={required}>
        <option value="">{required ? 'Choose a code' : 'Not available'}</option>
        {choices.map(value => <option key={value}>{value}</option>)}
      </select></label>
  }
  const scoringError = record.error instanceof ApiError && record.error.status === 409
    ? 'Use a different transaction ID to assess revised details for an existing transaction.'
    : failure(record.error)
  return <div className="prediction-page">
    <h1 className="sr-only">Fraud Prediction</h1>
    <div className="prediction-grid">
      <Panel title="Transaction details" description="Load a dataset record or enter supported features." className="prediction-card"
        action={<div className="sample-picker">
          <span className="document-icon" aria-hidden="true" />
          <select className="outline-button" aria-label="Load Sample Record" value={sampleId} disabled={!canScore || analyzing}
            onChange={event => loadSample(event.target.value)}>
            <option value="" disabled>Load Sample Record</option>
            {predictionSamples.map(sample => <option key={sample.source_id} value={sample.source_id}>
              {sample.source_id} · Product {sample.ProductCD}
            </option>)}
          </select>
        </div>}>
        <form className="prediction-form" onSubmit={analyze}>
          {!canScore && <Notice>Sign in as an operator to analyze a transaction.</Notice>}
          <fieldset disabled={!canScore || analyzing}>
            <legend className="sr-only">Transaction features</legend>
            <div className="prediction-fields">
              <label>Transaction ID<input {...field('source_id')} required maxLength={100} pattern="[A-Za-z0-9._\-]+"
                title="Use letters, numbers, periods, underscores or hyphens." placeholder="payment-001" /></label>
              <label>Transaction amount<input {...field('TransactionAmt')} required type="number" step="any" min={Number.MIN_VALUE} max="1000000000" placeholder="150.00" /></label>
              <label>Time offset (TransactionDT)<input {...field('TransactionDT')} required type="number" min="0" max="2000000000" placeholder="86400" /></label>
              {selectField('ProductCD', 'Product code', products, true)}
              {selectField('card4', 'Card network (card4)', networks)}
              {selectField('card6', 'Card category (card6)', cardCategories)}
              <label>Card code (card1)<input {...field('card1')} type="number" step="any" placeholder="Optional" /></label>
              <label>Address code (addr1)<input {...field('addr1')} type="number" step="any" placeholder="Optional" /></label>
              <label>Purchaser email domain<input {...field('P_emaildomain')} maxLength={120} placeholder="Optional" /></label>
              <label>Recipient email domain<input {...field('R_emaildomain')} className="optional-domain" maxLength={120} placeholder="Not available" /></label>
              {selectField('DeviceType', 'Device type', devices)}
              {selectField('DeviceInfo', 'Device information', deviceInfoOptions)}
            </div>
            <details className="prediction-advanced">
              <summary>Advanced features <span>C / D / M / V / identity</span></summary>
              <div className="prediction-fields">
                {advancedNumeric.map(name => <label key={name}>{name}<input {...field(name)} type="number" step="any" /></label>)}
                {advancedCategory.map(name => <label key={name}>{name}<input {...field(name)} maxLength={120} /></label>)}
              </div>
            </details>
            <p className="prediction-tip"><span className="prediction-info" aria-hidden="true">i</span>
              {sampleId ? 'IEEE-CIS sample loaded. Editing its features creates a simulated entry.'
                : 'Full-feature models use a complete record and the trained preprocessing pipeline.'}</p>
            <div className="prediction-controls">
              <button className="primary" type="submit"><span className="shield-icon" aria-hidden="true">✦</span>
                {analyzing ? 'Analyzing transaction…' : 'Analyze transaction'}</button>
              <button className="outline-button" type="button" onClick={reset}><span className="reset-icon" aria-hidden="true">↻</span>Reset</button>
            </div>
          </fieldset>
          {record.error && <Notice tone="error">{scoringError}</Notice>}
        </form>
      </Panel>
      <Panel title="Risk assessment" className="prediction-card"
        action={showIllustration ? <span className="result-badge">Illustrative result</span> :
          run.data?.assessment && <span className="result-badge">Model result</span>}>
        <div className="prediction-result" ref={resultPanel}>
          {resultError ? <Notice tone="error">{failure(resultError)}</Notice> :
            analyzing ? <div className="prediction-waiting" role="status"><RiskMeter /><p>Analyzing transaction…</p></div> :
            run.data?.assessment && transaction.data ?
              <AssessmentResult assessment={run.data.assessment} transaction={transaction.data} caseLink={caseLink} /> :
            runStatus === 'FAILED' ? <Notice tone="error">Analysis failed. <Link to={caseLink}>View case evidence</Link></Notice> :
            showIllustration ? <AssessmentResult /> :
            <div className="prediction-waiting"><RiskMeter /><p>Analyze a transaction to see its score here.</p></div>}
        </div>
      </Panel>
    </div>
    <RecentAssessments />
  </div>
}
