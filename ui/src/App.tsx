import { useState, type FormEvent, type ReactNode } from 'react'
import { Link, Navigate, Route, Routes, useLocation, useParams, useSearchParams } from 'react-router-dom'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { api, ApiError, isAnalysisPending, mutate, type Accepted, type Alert, type Assessment, type Case, type Evaluation,
  type EvaluationListing, type EventEntry, type Explanation, type Identity, type Importance, type Job,
  type Listing, type ModelListing, type Replay, type Report, type Review, type Run, type Submission,
  type Summary, type Transaction } from './api'
import { Chart, Trend, Waterfall } from './charts'
import { amount, Badge, failure, Heading, label, Notice, Panel, pct } from './components'
import { FraudPrediction } from './FraudPrediction'
import { AppHeader, BrandIdentity } from './AppHeader'
import { sampleTransactionId } from './predictionSample'
import { DecisionExplanation } from './DecisionExplanation'

const num=new Intl.NumberFormat()
const moment=(date:string)=>new Date(date).toLocaleString()
const jobDone=(status:string|undefined)=>status && !['QUEUED','RUNNING'].includes(status)

function Login() {
  const query=useQueryClient()
  const [username,setUsername]=useState('user'),[password,setPassword]=useState('')
  const auth=useMutation({mutationFn:()=>api<Identity>('/api/v1/auth/session',{method:'POST',body:{username,password}}),
    onSuccess:value=>query.setQueryData(['identity'],value)})
  return <main className="login">
    <div className="login-copy"><div className="brand"><BrandIdentity/></div>
      <div><p className="eyebrow">IEEE-CIS RESEARCH PROTOTYPE</p><h1>Investigate payment alerts with traceable evidence.</h1>
        <p>Review fraud scores, simulated policy findings, and the decision trail for each transaction.</p></div>
    </div>
    <form className="login-form" onSubmit={event=>{event.preventDefault();auth.mutate()}}>
      <h2>Sign in</h2><p>Use an account created during local setup.</p>
      <label>Username<input value={username} onChange={event=>setUsername(event.target.value)} autoComplete="username" required/></label>
      <label>Password<input value={password} onChange={event=>setPassword(event.target.value)} type="password" autoComplete="current-password" required/></label>
      {auth.error&&<Notice tone="error">{failure(auth.error)}</Notice>}
      <button className="primary" disabled={auth.isPending}>{auth.isPending?'Signing in…':'Sign in'}</button>
    </form>
  </main>
}

export function App() {
  const query=useQueryClient()
  const location=useLocation()
  const auth=useQuery({queryKey:['identity'],queryFn:()=>api<Identity>('/api/v1/auth/me')})
  const logout=useMutation({mutationFn:()=>api<void>('/api/v1/auth/session',{method:'DELETE',csrf:auth.data?.csrf}),
    onSuccess:()=>{query.clear();query.setQueryData(['identity'],null);query.invalidateQueries({queryKey:['identity']})}})
  if(auth.isPending) return <main className="loading">Loading workspace…</main>
  if(auth.error && !(auth.error instanceof ApiError && auth.error.status===401))
    return <main className="loading"><Notice tone="error">{failure(auth.error)}</Notice><button onClick={()=>auth.refetch()}>Retry connection</button></main>
  const user=auth.data
  if(!user) return <Login/>
  return <div className="app-shell">
    <AppHeader user={user} signOut={()=>logout.mutate()} signingOut={logout.isPending}/>
    <div className="workspace">
      <main className="content" id="main-content">
        {logout.error&&<Notice tone="error">{failure(logout.error)}</Notice>}
        <Routes>
          <Route path="/" element={<Navigate to={location.search ? '/monitoring'+location.search : '/fraud-prediction'} replace/>}/>
          <Route path="/monitoring" element={<Monitoring user={user}/>}/>
          <Route path="/fraud-prediction" element={<FraudPrediction user={user}/>}/>
          <Route path="/transactions" element={<Transactions/>}/>
          <Route path="/alerts" element={<Alerts/>}/>
          <Route path="/replay" element={<ReplayView user={user}/>}/>
          <Route path="/cases/:caseId" element={<CaseView user={user}/>}/>
          <Route path="/models" element={<Models/>}/>
          <Route path="*" element={<Navigate to="/" replace/>}/>
        </Routes>
      </main>
    </div>
  </div>
}

function useFilters() {
  const [params,setParams]=useSearchParams()
  const query=new URLSearchParams(params)
  function change(name:string,value:string) {
    setParams(current=>{
      const next=new URLSearchParams(current)
      if(name!=='cursor') next.delete('cursor')
      if(value) next.set(name,value)
      else next.delete(name)
      return next
    })
  }
  return {query,change}
}

function Filters({query,change,replays=[]}:{query:URLSearchParams;change:(key:string,value:string)=>void;replays:Summary['replays']}) {
  return <div className="filters">
    <label>Source<select value={query.get('source')??''} onChange={e=>change('source',e.target.value)}>
      <option value="">All sources</option><option value="test">Competition test</option><option value="train">Labelled archive</option><option value="simulated">Simulated entry</option></select></label>
    <label>Workflow<select value={query.get('mode')??''} onChange={e=>change('mode',e.target.value)}>
      <option value="">All workflows</option><option value="adaptive">Adaptive</option><option value="always-run">Always run</option></select></label>
    <label>Risk band<select value={query.get('risk_band')??''} onChange={e=>change('risk_band',e.target.value)}>
      <option value="">All risk bands</option>{['low','medium','high','incomplete'].map(v=><option key={v}>{v}</option>)}</select></label>
    {replays.length>0&&<label>Replay<select value={query.get('job_id')??''} onChange={e=>change('job_id',e.target.value)}>
      <option value="">All replays</option>{replays.map(r=><option value={r.id} key={r.id}>{r.body.split} · {r.id.slice(0,8)}</option>)}</select></label>}
    <label>From (seconds)<input type="number" min="0" value={query.get('time_from')??''} placeholder="Any" onChange={e=>change('time_from',e.target.value)}/></label>
    <label>To (seconds)<input type="number" min="0" value={query.get('time_to')??''} placeholder="Any" onChange={e=>change('time_to',e.target.value)}/></label>
  </div>
}

function TransactionTable({items}:{items:Transaction[]}) {
  if(!items.length) return <div className="empty">No transactions match this view.</div>
  return <div className="scroll"><table>
    <thead><tr><th>Transaction</th><th>Relative time</th><th>Amount</th><th>Fraud probability</th><th>Risk</th><th>Policy finding</th><th>Case status</th></tr></thead>
    <tbody>{items.map(t=><tr key={t.run_id}><td><Link className="mono" to={'/cases/'+t.case_id+'?run='+t.run_id}>{sampleTransactionId(t.source_id)??t.source_id}</Link>
      <small>{label(t.source)} · {label(t.mode)}</small></td>
      <td>{num.format(t.source_time)} s</td><td>{amount.format(t.amount)}</td><td>{pct(t.fraud_probability)}{t.fraud_flag&&<small>Flagged</small>}</td>
      <td><Badge value={t.risk_band}/></td><td>{t.policy_finding?label(t.policy_finding):'—'}</td><td><Badge value={t.case_status}/></td></tr>)}</tbody>
  </table></div>
}

function Monitoring({user}:{user:Identity}) {
  const {query,change}=useFilters()
  const summary=useQuery({queryKey:['summary',query.toString()],queryFn:()=>api<Summary>('/api/v1/dashboard/summary',{query}),refetchInterval:10000})
  const sampleQuery=new URLSearchParams(query); sampleQuery.set('page_size','6')
  const sample=useQuery({queryKey:['sample',sampleQuery.toString()],queryFn:()=>api<Listing>('/api/v1/transactions',{query:sampleQuery}),refetchInterval:10000})
  const data=summary.data
  const link=(key?:string,value?:string)=>{const copy=new URLSearchParams(query);if(key&&value)copy.set(key,value);return '/transactions?'+copy}
  const alertLink='/alerts?'+new URLSearchParams(query.has('job_id')?{job_id:query.get('job_id')!}:{})
  const cards=[['Evaluated',data?.evaluated,'of '+num.format(data?.total??0)+' recorded runs',link()],
    ['Fraud flags',data?.fraud_flags,'Predictions above threshold',link('fraud_flag','true')],
    ['High-risk runs',data?.high_risk,'Based on the business-risk score',link('risk_band','high')],
    ['Open alerts',data?.open_alerts,'In the investigation queue',alertLink],['Incomplete',data?.incomplete,'Scoring or evidence unavailable',link('risk_band','incomplete')]] as const
  return <>
    <Heading title="Monitoring overview" description="Track scored transactions, investigate alerts, and inspect the evidence behind each decision."
      action={user.permissions.includes('replay')&&<Link className="button primary" to="/replay">Start replay</Link>}/>
    <Filters query={query} change={change} replays={data?.replays??[]}/>
    {summary.error&&<Notice tone="error">{failure(summary.error)}</Notice>}
    <div className="metric-grid">{cards.map(([title,count,detail,to])=><Link className="metric" to={to} key={title}>
      <span>{title}</span><strong>{count==null?'—':num.format(count)}</strong><small>{detail}</small></Link>)}</div>
    <div className="monitor-grid">
      <Panel title="Transaction activity" description="Counts by relative dataset day">
        {data?.series.length?<Trend rows={data.series}/>:<div className="empty visual-empty">{summary.isPending?'Loading activity…':'Replay transactions to see activity here.'}</div>}
      </Panel>
      <Panel title="Recent replays" description={data?'Updated '+moment(data.as_of):'Replay progress and dataset scope'}>
        {data?.replays.length?<ul className="replay-list">{data.replays.slice(0,5).map(job=><li key={job.id}>
          <Link to={'/replay?job='+job.id}><strong>{job.body.split==='test'?'Competition test':'Labelled archive'}</strong>
            <small>{label(job.body.mode)} · {num.format(job.completed)} scored</small></Link><Badge value={job.status}/></li>)}</ul>
          :<div className="empty">No replay jobs yet.</div>}
      </Panel>
    </div>
    <Panel title="Latest transactions" action={<Link to={link()}>View transactions</Link>}>
      {sample.error?<Notice tone="error">{failure(sample.error)}</Notice>:sample.isPending?<div className="empty">Loading transactions…</div>:<TransactionTable items={sample.data?.items??[]}/>}
    </Panel>
  </>
}

function Transactions() {
  const {query,change}=useFilters()
  const rows=useQuery({queryKey:['transactions',query.toString()],queryFn:()=>api<Listing>('/api/v1/transactions',{query})})
  const replay=useQuery({queryKey:['summary-all'],queryFn:()=>api<Summary>('/api/v1/dashboard/summary')})
  return <><Heading title="Transactions" description="Browse the recorded analysis runs and open the exact case evidence."/>
    <Filters query={query} change={change} replays={replay.data?.replays??[]}/>
    <div className="filters compact"><label>Fraud flag<select value={query.get('fraud_flag')??''} onChange={e=>change('fraud_flag',e.target.value)}>
      <option value="">All predictions</option><option value="true">Flagged</option><option value="false">Unflagged</option></select></label>
      <label>Case status<select value={query.get('case_status')??''} onChange={e=>change('case_status',e.target.value)}>
        <option value="">All statuses</option>{['NEW','MONITORED','OPEN','CLAIMED','ESCALATED','RESOLVED'].map(v=><option key={v} value={v}>{label(v)}</option>)}</select></label>
      {query.has('cursor')&&<button onClick={()=>change('cursor','')}>Return to first page</button>}
    </div>
    <Panel title="Analysis runs">
      {rows.error?<Notice tone="error">{failure(rows.error)}</Notice>:rows.isPending?<div className="empty">Loading transactions…</div>:<TransactionTable items={rows.data?.items??[]}/>}
      {rows.data?.next_cursor&&<div className="panel-footer"><button onClick={()=>change('cursor',rows.data!.next_cursor!)}>Next page</button></div>}
    </Panel></>
}

function Alerts() {
  const {query,change}=useFilters()
  const alerts=useQuery({queryKey:['alerts',query.toString()],queryFn:()=>api<{items:Alert[]}>('/api/v1/alerts',{query})})
  return <><Heading title="Alerts" description="Prioritise simulated policy and fraud findings that require investigation."/>
    <div className="filters compact"><label>Severity<select value={query.get('severity')??''} onChange={e=>change('severity',e.target.value)}>
      <option value="">All severities</option>{['critical','high','medium'].map(v=><option key={v}>{v}</option>)}</select></label>
      <label>Case status<select value={query.get('status')??''} onChange={e=>change('status',e.target.value)}>
        <option value="">All statuses</option>{['OPEN','CLAIMED','ESCALATED','RESOLVED'].map(v=><option key={v} value={v}>{label(v)}</option>)}</select></label>
      <label>Rule ID<input value={query.get('rule')??''} onChange={e=>change('rule',e.target.value)} placeholder="Any rule"/></label>
      {query.get('job_id')&&<button onClick={()=>change('job_id','')}>Clear replay filter</button>}</div>
    <Panel title="Alert queue">{alerts.error?<Notice tone="error">{failure(alerts.error)}</Notice>:alerts.isPending?<div className="empty">Loading alerts…</div>:
      alerts.data?.items.length?<div className="scroll"><table><thead><tr><th>Transaction</th><th>Severity</th><th>Reasons</th><th>Case status</th><th>Recorded</th></tr></thead>
        <tbody>{alerts.data.items.map(item=><tr key={item.id}><td><Link to={'/cases/'+item.case_id+'?run='+item.run_id}>{sampleTransactionId(item.source_id)??item.source_id}</Link></td>
          <td><Badge value={item.severity}/></td><td>{item.findings.reasons.map(label).join(', ')}</td>
          <td><Badge value={item.case_status}/></td><td>{moment(item.created_at)}</td></tr>)}</tbody></table></div>:<div className="empty">No alerts match these filters.</div>}</Panel>
  </>
}

function ReplayView({user}:{user:Identity}) {
  const [params,setParams]=useSearchParams()
  const cache=useQueryClient()
  const jobId=params.get('job')??''
  const [split,setSplit]=useState<'train'|'test'>('test'),[mode,setMode]=useState<'adaptive'|'always-run'>('always-run')
  const [limit,setLimit]=useState('50'),[from,setFrom]=useState(''),[to,setTo]=useState('')
  const [source,setSource]=useState(''),[time,setTime]=useState('0'),[value,setValue]=useState('25')
  const [product,setProduct]=useState<NonNullable<Submission['ProductCD']>>('W'),[syntheticMatch,setMatch]=useState(false)
  const readiness=useQuery({queryKey:['ready'],queryFn:()=>api<{model_bundle:string}>('/api/v1/health/ready'),refetchInterval:5000})
  const job=useQuery({queryKey:['job',jobId],queryFn:()=>api<Job>('/api/v1/jobs/{job_id}',{params:{job_id:jobId}}),
    enabled:!!jobId,refetchInterval:query=>jobDone(query.state.data?.status)?false:1200})
  const submit=useMutation({mutationFn:(body:Replay)=>mutate<Accepted>('/api/v1/replays',user,body),
    onSuccess:result=>{setParams({job:result.job_id});cache.invalidateQueries({queryKey:['summary']})}})
  const record=useMutation({mutationFn:(body:Submission)=>mutate<Accepted>('/api/v1/transactions',user,body),
    onSuccess:result=>setParams({job:result.job_id,case:result.case_id??'',run:result.run_id??''})})
  function send(event:FormEvent) {
    event.preventDefault()
    submit.mutate({dataset:'ieee-cis',split,mode,limit:Number(limit),time_from:from===''?null:Number(from),time_to:to===''?null:Number(to)})
  }
  return <>
    <Heading title="Transaction replay" description="Submit a bounded workload from the IEEE-CIS data or score one simulated transaction."/>
    {readiness.error&&<Notice tone="error">{failure(readiness.error)}</Notice>}
    {readiness.data&&<Notice>Worker ready · Model bundle {readiness.data.model_bundle}</Notice>}
    {!user.permissions.includes('replay')?<Notice>Sign in as the operator to submit a replay or simulated transaction.</Notice>:<div className="two-col">
      <Panel title="Historical replay" description="Competition test records can be scored and reviewed without ground-truth labels.">
        <form className="form-stack" onSubmit={send}>
          <label>Dataset split<select value={split} onChange={e=>setSplit(e.target.value as typeof split)}><option value="test">Competition test</option><option value="train">Labelled archive</option></select></label>
          <label>Workflow<select value={mode} onChange={e=>setMode(e.target.value as typeof mode)}><option value="adaptive">Adaptive</option><option value="always-run">Always run</option></select></label>
          <label>Maximum records<input required type="number" min="1" max="5000" value={limit} onChange={e=>setLimit(e.target.value)}/></label>
          <div className="field-row"><label>From (seconds)<input type="number" min="0" value={from} onChange={e=>setFrom(e.target.value)}/></label>
            <label>To (seconds)<input type="number" min="0" value={to} onChange={e=>setTo(e.target.value)}/></label></div>
          {submit.error&&<Notice tone="error">{failure(submit.error)}</Notice>}
          <button className="primary" disabled={submit.isPending}>Queue replay</button>
        </form>
      </Panel>
      <Panel title="Simulate a transaction" description="Use a synthetic record to exercise scoring and policy checks.">
        <form className="form-stack" onSubmit={event=>{event.preventDefault();record.mutate({source_id:source,
          TransactionDT:Number(time),TransactionAmt:Number(value),ProductCD:product,feature_schema:'ieee-cis-v1',
          mode,synthetic:true,synthetic_watchlist_match:syntheticMatch})}}>
          <label>Source identifier<input pattern="[A-Za-z0-9._\-]+" maxLength={100} required value={source} onChange={e=>setSource(e.target.value)} placeholder="demo-payment-01"/></label>
          <div className="field-row"><label>Relative time (seconds)<input required type="number" min="0" value={time} onChange={e=>setTime(e.target.value)}/></label>
            <label>Amount (dataset units)<input required type="number" step="any" min="0.001" value={value} onChange={e=>setValue(e.target.value)}/></label></div>
          <label>Product code<select value={product} onChange={e=>setProduct(e.target.value as typeof product)}>
            {['C','H','R','S','W'].map(v=><option key={v}>{v}</option>)}</select></label>
          <label className="check"><input type="checkbox" checked={syntheticMatch} onChange={e=>setMatch(e.target.checked)}/> Include synthetic match</label>
          {record.error&&<Notice tone="error">{failure(record.error)}</Notice>}
          <button className="primary" disabled={record.isPending}>Queue transaction</button>
        </form>
      </Panel>
    </div>}
    {jobId&&<Panel title="Job status" action={job.data&&<Badge value={job.data.status}/>}>
      {job.error?<Notice tone="error">{failure(job.error)}</Notice>:job.isPending?<div className="empty">Loading job…</div>:job.data&&
      <div className="job-details"><p className="mono">{jobId}</p><p>{job.data.completed} completed · {job.data.quarantined} quarantined · {job.data.failed} failed</p>
        <p>Bundle {job.data.bundle} · Attempt {job.data.attempt} · Worker {label(job.data.worker_status)}</p>
        {job.data.error&&<Notice tone="error">{label(job.data.error)}</Notice>}
        <Link className="button" to={params.get('case')?'/cases/'+params.get('case')+'?run='+params.get('run'):'/transactions?job_id='+jobId}>View job results</Link></div>}
    </Panel>}
  </>
}

function CaseView({user}:{user:Identity}) {
  const params=useParams()
  const caseId=params.caseId??''
  const [query,setQuery]=useSearchParams()
  const cache=useQueryClient()
  const info=useQuery({queryKey:['case',caseId],queryFn:()=>api<Case>('/api/v1/cases/{case_id}',{params:{case_id:caseId}})})
  const current=info.data?.runs.find(r=>r.id===query.get('run'))??info.data?.runs[0]
  const runId=current?.id??''
  const keys={case_id:caseId,run_id:runId}
  const run=useQuery({queryKey:['run',runId],queryFn:()=>api<Run>('/api/v1/cases/{case_id}/runs/{run_id}',{params:keys}),
    enabled:!!runId,refetchInterval:q=>isAnalysisPending(q.state.data)?1100:false})
  const evidence=useQuery({queryKey:['events',runId,run.data?.status,run.data?.assessment?.short_explanation?.status],
    queryFn:()=>api<{items:EventEntry[]}>('/api/v1/cases/{case_id}/runs/{run_id}/events',{params:keys}),enabled:!!runId})
  const explanation=useQuery({queryKey:['explanation',runId],queryFn:()=>api<Explanation>('/api/v1/cases/{case_id}/runs/{run_id}/explanations',{params:keys}),
    enabled:!!runId,refetchInterval:q=>q.state.data?.status==='PENDING'?1800:false})
  const requestExplain=useMutation({mutationFn:()=>mutate<Accepted>('/api/v1/cases/{case_id}/runs/{run_id}/explanations',user,{},keys),
    onSuccess:()=>cache.invalidateQueries({queryKey:['explanation',runId]})})
  const currentCase=info.data
  const score=run.data?.assessment
  if(info.error) return <Notice tone="error">{failure(info.error)}</Notice>
  if(!currentCase) return <div className="loading">Loading case…</div>
  const transactionId=sampleTransactionId(currentCase.source_id)??currentCase.source_id
  return <>
    <div className="breadcrumbs"><Link to="/transactions">Transactions</Link><span aria-hidden="true">/</span><span>{transactionId}</span></div>
    <Heading title={'Transaction '+transactionId} description={amount.format(currentCase.transaction.amount)+' dataset units · '+label(currentCase.source)+' · '+num.format(currentCase.source_time)+' relative seconds'}
      action={<Badge value={currentCase.status}/>}/>
    <div className="filters compact"><label>Analysis run<select value={runId} onChange={e=>setQuery({run:e.target.value})}>
      {currentCase.runs.map(item=><option key={item.id} value={item.id}>{item.id.slice(0,8)} · {item.bundle} · {label(item.mode)}</option>)}</select></label>
      <span className="small">Case version {currentCase.version} · {currentCase.transaction.identity_present?'Identity row present':'Identity row absent'}
        {currentCase.transaction.device_info && ' · Device ' + currentCase.transaction.device_info}</span></div>
    {run.error&&<Notice tone="error">{failure(run.error)}</Notice>}
    {!score?<Panel title="Decision evidence"><div className="empty">{run.data?.status==='FAILED'?'Scoring failed. Review the job and decision timeline.':'Analysis is pending.'}</div></Panel>:
      <><div className="decision-banner"><div><span className="eyebrow">AUTOMATED RECOMMENDATION</span><h2>{label(score.recommendation)}</h2>
        <p>{score.reasons.map(label).join(', ')}</p></div><div><span className="eyebrow">REVIEWER DISPOSITION</span><h3>{label(currentCase.disposition)}</h3>
        <p>{score.review_required?'Human review required':'No review required by this run'}</p></div></div>
      <DecisionExplanation explanation={score.short_explanation}/>
      <div className="metric-grid three">{[['Fraud probability',pct(score.fraud?.probability),'Ensemble · threshold '+pct(score.fraud?.threshold)],
        ['Anomaly percentile',pct(score.anomaly?.percentile),'Relative to the calibration cohort'],
        ['Business risk',score.risk.score==null?'—':score.risk.score.toFixed(1)+'/100',label(score.risk.band)+' risk · '+label(score.routing)+' routing']]
        .map(([title,reading,detail])=><div className="metric" key={title}><span>{title}</span><strong>{reading}</strong><small>{detail}</small></div>)}</div>
      <div className="two-col"><ModelEvidence score={score}/><RiskEvidence score={score}/></div>
      <Panel title="Experimental policy findings" description={'Policy '+score.policy_version+' · '+label(score.decision_rule)}>
        <div className="scroll"><table><thead><tr><th>Rule</th><th>Observed</th><th>Threshold</th><th>Finding</th><th>Reason</th></tr></thead><tbody>
          {score.rules.map(rule=><tr key={rule.id}><td><strong>{label(rule.id)}</strong><small>{rule.description}</small></td>
            <td>{rule.value==null?'Unavailable':String(rule.value)}</td><td>{rule.comparator} {String(rule.threshold)}<small>{rule.unit}</small></td>
            <td><Badge value={rule.status}/></td><td>{label(rule.reason)}</td></tr>)}</tbody></table></div>
      </Panel>
      <LocalExplanation data={explanation.data} error={explanation.error??requestExplain.error}
        action={user.permissions.includes('explain')&&explanation.data?.status!=='READY'&&explanation.data?.status!=='PENDING'?
          <button onClick={()=>requestExplain.mutate()} disabled={requestExplain.isPending||!score.fraud}>Compute SHAP</button>:undefined}/>
      </>
    }
    <Panel title="Decision timeline" action={runId&&<button onClick={()=>evidence.refetch()}>Refresh evidence</button>}>
      {evidence.error?<Notice tone="error">{failure(evidence.error)}</Notice>:evidence.data?.items.length?<ol className="timeline">
        {evidence.data.items.filter(item=>item.stage!=='DISPATCHED').map(item=><li key={item.event_id} id={'evidence-'+item.event_id}>
          <div><strong>{label(item.agent)}</strong><Badge value={item.stage}/></div>
          <p>{label(item.reason_code)}{item.elapsed_ms>0&&' · '+item.elapsed_ms.toFixed(1)+' ms'}</p>
          <small>{moment(item.occurred_at)} · {item.event_id}</small>
          {item.output!=null&&<details><summary>Recorded evidence</summary><pre>{JSON.stringify(item.output,null,2)}</pre></details>}</li>)}
      </ol>:<div className="empty">No decision events yet.</div>}
    </Panel>
    {score&&<><ReviewPanel user={user} data={currentCase} runId={runId} evidence={evidence.data?.items??[]}/>
      <ReportPanel user={user} caseId={caseId} caseVersion={currentCase.version} runId={runId} selectRun={id=>setQuery({run:id})}/></>}
  </>
}

function ModelEvidence({score}:{score:Assessment}) {
  return <Panel title="Model scores" description={'Bundle '+score.bundle+' · Calibrated classifier outputs'}>
    {score.fraud?<div className="scroll"><table><thead><tr><th>Model</th><th>Probability</th><th>Weight</th><th>Contribution</th></tr></thead>
    <tbody>{Object.entries(score.fraud.components).map(([name,v])=><tr key={name}><td>{label(name)}</td><td>{pct(v.probability)}</td><td>{pct(v.weight)}</td>
      <td>{pct(v.weighted_probability)}</td></tr>)}</tbody></table></div>:<Notice>{label(score.scoring_error)}</Notice>}
    {score.anomaly&&<div className="panel-footer">Isolation Forest raw score {score.anomaly.raw.toFixed(4)} · Flag threshold {pct(score.anomaly.threshold)}</div>}
  </Panel>
}

function RiskEvidence({score}:{score:Assessment}) {
  return <Panel title="Risk calculation" description={'Medium at '+score.risk.bands.medium+' · High at '+score.risk.bands.high+' points'}>
    <div className="scroll"><table><thead><tr><th>Factor</th><th>Value</th><th>Weight</th><th>Points</th></tr></thead><tbody>
      {Object.entries(score.risk.factors).map(([name,row])=><tr key={name}><td>{label(name)}</td><td>{row.value?.toFixed(4)??'Unavailable'}</td>
      <td>{pct(row.weight)}</td><td>{row.points?.toFixed(2)??'—'}</td></tr>)}</tbody></table></div>
    <div className="panel-footer">{score.monitoring.history} · Proxy velocity {score.monitoring.velocity??'unavailable'}</div>
  </Panel>
}

function LocalExplanation({data,error,action}:{data?:Explanation;error?:unknown;action?:ReactNode}) {
  const [model,setModel]=useState('xgboost')
  const chart=data?.local?.models[model]
  return <Panel title="Transaction-level SHAP" description="Feature contributions in the selected model’s native output units." action={action}>
    {error!=null&&<Notice tone="error">{failure(error)}</Notice>}
    {chart?<div className="panel-body"><label className="inline-label">Model<select value={model} onChange={e=>setModel(e.target.value)}>
      {Object.keys(data!.local!.models).map(name=><option key={name} value={name}>{label(name)}</option>)}</select></label>
      <p className="small">{chart.method} · {label(chart.units)} · Base {chart.base_value.toFixed(4)} · Output {chart.explained_output.toFixed(4)}
        {' · Additivity error '+chart.additivity_error.toExponential(2)}</p>
      <Waterfall items={chart.features} base={chart.base_value} remainder={chart.remaining_contribution}/></div>
      :<div className="empty">Attribution status: {label(data?.status)}.</div>}
  </Panel>
}

function ReviewPanel({user,data,runId,evidence}:{user:Identity;data:Case;runId:string;evidence:EventEntry[]}) {
  const [reason,setReason]=useState(''),[action,setAction]=useState<Review['action']>('note')
  const [outcome,setOutcome]=useState<NonNullable<Review['disposition']>>('REVIEW')
  const [reference,setReference]=useState('')
  const cache=useQueryClient()
  const update=useMutation({mutationFn:(body:Review)=>mutate('/api/v1/cases/{case_id}/reviews',user,body,{case_id:data.id}),
    onSuccess:()=>{setReason('');cache.invalidateQueries({queryKey:['case',data.id]});cache.invalidateQueries({queryKey:['events',runId]})},
    onError:()=>cache.invalidateQueries({queryKey:['case',data.id]})})
  return <Panel title="Human review" description={data.assignee?'Assigned to '+data.assignee:'Unassigned'}>
    {user.permissions.includes('review')&&<form className="form-stack" onSubmit={event=>{
      event.preventDefault()
      if(action==='disposition'&&!window.confirm('Record this simulated disposition for the selected run?'))return
      update.mutate({action,reason,case_version:data.version,run_id:runId,evidence_ids:reference?[reference]:[],
                     disposition:action==='disposition'?outcome:null})
    }}>
      <div className="field-row"><label>Action<select value={action} onChange={e=>setAction(e.target.value as Review['action'])}>
        <option value="note">Add note</option><option value="claim">Claim</option><option value="escalate">Escalate</option>
        {user.permissions.includes('disposition')&&<option value="disposition">Record disposition</option>}</select></label>
        {action==='disposition'&&<label>Disposition<select value={outcome} onChange={e=>setOutcome(e.target.value as typeof outcome)}>
          {(['REVIEW','APPROVE_SIMULATED','RECOMMEND_BLOCK'] as const).map(option=><option value={option} key={option}>{label(option)}</option>)}</select></label>}
        <label>Evidence reference<select value={reference} onChange={e=>setReference(e.target.value)}><option value="">Select evidence</option>
          {evidence.filter(item=>item.stage!=='DISPATCHED').map(item=><option key={item.event_id} value={item.event_id}>{label(item.agent)} · {label(item.reason_code)}</option>)}</select></label></div>
      <label>Reason<textarea value={reason} onChange={e=>setReason(e.target.value)} required maxLength={1200} rows={3}/></label>
      {update.error&&<Notice tone="error">{failure(update.error)}</Notice>}
      <button className="primary" disabled={update.isPending}>Record review</button>
    </form>}
    {data.reviews.length?<ul className="review-list">{data.reviews.map(line=><li key={line.id}><strong>{line.actor} · {label(line.action)}</strong>
      {line.disposition&&<Badge value={line.disposition}/>}<p>{line.reason}</p><small>{moment(line.created_at)}</small></li>)}</ul>:<div className="empty">No review actions recorded.</div>}
  </Panel>
}

function ReportPanel({user,caseId,caseVersion,runId,selectRun}:{user:Identity;caseId:string;caseVersion:number;runId:string;selectRun:(id:string)=>void}) {
  const [selected,setSelected]=useState('')
  const cache=useQueryClient()
  const reports=useQuery({queryKey:['reports',caseId],queryFn:()=>api<{items:Report[]}>('/api/v1/cases/{case_id}/reports',{params:{case_id:caseId}}),
    refetchInterval:q=>q.state.data?.items.some(item=>item.status==='PENDING')?1500:false})
  const detail=useQuery({queryKey:['report',selected],queryFn:()=>api<Report>('/api/v1/reports/{report_id}',{params:{report_id:selected}}),
    enabled:!!selected,refetchInterval:q=>q.state.data?.status==='PENDING'?1500:false})
  const create=useMutation({mutationFn:(kind:'template'|'generative')=>mutate<Accepted>('/api/v1/cases/{case_id}/reports',user,{run_id:runId,kind},{case_id:caseId}),
    onSuccess:result=>{setSelected(result.report_id??'');cache.invalidateQueries({queryKey:['reports',caseId]})}})
  const approve=useMutation({mutationFn:(report:Report)=>mutate('/api/v1/reports/{report_id}/approvals',user,{version:report.version},{report_id:report.id}),
    onSuccess:()=>{cache.invalidateQueries({queryKey:['reports',caseId]});cache.invalidateQueries({queryKey:['report',selected]});cache.invalidateQueries({queryKey:['events',runId]})}})
  const active=detail.data
  const packet=active?.packet
  let approvalNotice=''
  if (packet && packet.case_version!==caseVersion) {
    approvalNotice='The case changed after this draft was created. Generate a new report version.'
  } else if (packet?.review_required && !packet.human_reviews.some(review=>review.action==='disposition')) {
    approvalNotice='Record a disposition for this run and generate a new report version before approving.'
  }
  return <Panel title="Investigation reports" description="Approval locks a report version and makes its exports available." action={
    user.permissions.includes('report')&&<div className="actions"><button onClick={()=>create.mutate('template')} disabled={create.isPending}>Generate report</button>
      <button onClick={()=>create.mutate('generative')} disabled={create.isPending}>Generate evidence draft</button></div>}>
    {(reports.error||detail.error||create.error||approve.error)&&<Notice tone="error">{failure(reports.error||detail.error||create.error||approve.error)}</Notice>}
    {reports.data?.items.length?<ul className="replay-list">{reports.data.items.map(item=><li key={item.id}>
      <button className="link-button" onClick={()=>{setSelected(item.id);selectRun(item.run_id)}}>Report v{item.version} · {item.kind} · {item.run_id.slice(0,8)}</button>
      <Badge value={item.status}/></li>)}</ul>:<div className="empty">No report versions for this investigation.</div>}
    {active&&<div className="panel-body">
      <div className="section-title"><h3>Report v{active.version}</h3><Badge value={active.status}/></div>
      <p className="small">Case snapshot {active.packet?.case_version} · Bundle {active.packet?.bundle} · {moment(active.created_at)}
        {active.validation?' · '+label(active.validation.status)+' '+label(active.validation.reason??'') : ''}</p>
      {active.content?.sections.map(section=><section className="report-section" key={section.title}>
        <h4>{section.title}</h4><p>{section.text}</p><div className="evidence-links">{section.evidence_ids.map((id,index)=><a key={id} href={'#evidence-'+id}>Evidence {index+1}</a>)}</div></section>)}
      {active.status==='READY'&&user.permissions.includes('approve')&&approvalNotice&&<Notice>{approvalNotice}</Notice>}
      <div className="actions">{active.status==='READY'&&user.permissions.includes('approve')&&!approvalNotice&&
        <button className="primary" onClick={()=>{if(window.confirm('Approve and lock this report version?'))approve.mutate(active)}} disabled={approve.isPending}>Approve version</button>}
        {active.status==='APPROVED'&&user.permissions.includes('export')&&(['pdf','json'] as const).map(format=>
          <a className="button" key={format} href={'/api/v1/reports/'+active.id+'/export?format='+format}>Export {format.toUpperCase()}</a>)}</div>
    </div>}
  </Panel>
}

function Models() {
  const [params,setParams]=useSearchParams()
  const listing=useQuery({queryKey:['models'],queryFn:()=>api<ModelListing>('/api/v1/models')})
  const available=useQuery({queryKey:['evaluations'],queryFn:()=>api<EvaluationListing>('/api/v1/evaluations')})
  const model=params.get('version')??available.data?.items.find(x=>x.bundle===listing.data?.active)?.bundle??available.data?.items.at(-1)?.bundle??''
  const [cohort,setCohort]=useState('all')
  const [selectedModel,setSelectedModel]=useState('xgboost')
  const evaluation=useQuery({queryKey:['evaluation',model],queryFn:()=>api<Evaluation>('/api/v1/evaluations/{evaluation_id}',{params:{evaluation_id:model}}),enabled:!!model})
  const insight=useQuery({queryKey:['importance',model],queryFn:()=>api<Importance>('/api/v1/models/{model_version}/interpretability',{params:{model_version:model}}),enabled:!!model})
  const data=evaluation.data
  const importance=insight.data?.cohorts[cohort]?.models[selectedModel]
  const metrics=data?.models[selectedModel]
  const curve=(name:'precision_recall'|'roc',title:string,xTitle:string,yTitle:string)=> <Panel title={title}>
    {metrics?.[name]?<><Chart label={title+' for '+label(selectedModel)} option={{tooltip:{trigger:'axis'},grid:{left:56,right:24,bottom:50,top:22},
      xAxis:{type:'value',min:0,max:1,name:xTitle,nameLocation:'middle',nameGap:27},yAxis:{type:'value',min:0,max:1,name:yTitle},
      series:[{type:'line',showSymbol:false,data:metrics[name]}]}}/>
      <details className="alt"><summary>View sampled curve data</summary><div className="scroll"><table><thead><tr><th>{xTitle}</th><th>{yTitle}</th></tr></thead>
        <tbody>{metrics[name]!.map(([x,y],index)=><tr key={index}><td>{x.toFixed(5)}</td><td>{y.toFixed(5)}</td></tr>)}</tbody></table></div></details></>:<div className="empty">Curve unavailable.</div>}
  </Panel>
  return <>
    <Heading title="Models and evaluation" description="Inspect frozen benchmark metrics, feature attribution, and the orchestration trade-off."/>
    {listing.error&&<Notice tone="error">{failure(listing.error)}</Notice>}
    <Panel title="Model bundles"><div className="scroll"><table><thead><tr><th>Version</th><th>Profile</th><th>Fit</th><th>Calibration</th><th>Selection</th><th>Serving</th></tr></thead>
      <tbody>{listing.data?.items.map(item=><tr key={item.version}><td className="mono">{item.version}</td><td>{item.profile}</td>
        {item.training.counts.map((count,i)=><td key={i}>{num.format(count)}</td>)}<td>{item.version===listing.data?.active?'Active':'Stored'}</td></tr>)}</tbody></table></div></Panel>
    {!!available.data?.research?.length && <Panel title="Model tuning benchmarks"
      description="Historical benchmark using expanded transaction fields and prior fraud labels. Thresholds were selected before holdout scoring.">
      <div className="scroll"><table><thead><tr><th>Research model</th><th>Fit rows</th><th>Holdout rows</th><th>Average precision</th>
        <th>Accuracy</th><th>Precision</th><th>Recall</th><th>Threshold</th><th>Target for both</th></tr></thead>
        <tbody>{available.data.research.map(row=><tr key={row.name}><th scope="row">{row.name}</th>
          <td>{num.format(row.fit)}</td><td>{num.format(row.holdout)}</td><td>{pct(row.average_precision)}</td><td>{pct(row.accuracy)}</td>
          <td>{pct(row.precision)}</td><td>{pct(row.recall)}</td><td>{row.threshold.toFixed(5)}</td>
          <td>{row.meets_both ? 'Met' : 'Unmet'} · above {Math.round(row.target * 100)}%</td></tr>)}</tbody>
      </table></div>
    </Panel>}
    <div className="filters compact"><label>Evaluation<select value={model} onChange={e=>setParams({version:e.target.value})}>
      <option value="">Select evaluation</option>{available.data?.items.map(item=><option key={item.bundle} value={item.bundle}>{item.bundle} · {item.profile} · {num.format(item.rows)} rows</option>)}</select></label>
      <label>Model for charts<select value={selectedModel} onChange={e=>setSelectedModel(e.target.value)}>
        {['xgboost','random_forest','logistic_regression','ensemble','isolation_forest'].map(name=><option key={name} value={name}>{label(name)}</option>)}</select></label></div>
    {(available.error||evaluation.error)&&<Notice tone="error">{failure(available.error||evaluation.error)}</Notice>}
    {data?<><Panel title="Predictive performance" description={num.format(data.rows)+' records · '+num.format(data.fraud)+' labelled fraud · '+pct(data.prevalence)+' prevalence · '+(data.protocol?.split?.method==='stratified_80_20'?'stratified 80/20 holdout':data.profile+' chronological evaluation')}>
      <div className="scroll"><table><thead><tr><th>Model</th><th>Average precision</th><th>ROC-AUC</th>
        <th>Accuracy</th>
        <th>Precision</th><th>Recall</th><th>F1</th><th>Threshold</th><th>TP / FP / TN / FN</th></tr></thead><tbody>
        {Object.entries(data.models).map(([name,row])=><tr key={name}><td>{label(name)}</td><td>{pct(row.average_precision)}</td><td>{pct(row.roc_auc)}</td>
          <td>{pct(row.accuracy)}</td><td>{pct(row.precision)}</td><td>{pct(row.recall)}</td><td>{pct(row.f1)}</td><td>{row.threshold.toFixed(5)}</td>
          <td>{[row.tp,row.fp,row.tn,row.fn].map(x=>num.format(x)).join(' / ')}</td></tr>)}</tbody></table></div></Panel>
      <div className="two-col">{curve('precision_recall','Precision–recall','Recall','Precision')}{curve('roc','Receiver operating characteristic','False-positive rate','True-positive rate')}</div>
      <Panel title="Probability calibration" description={'Reliability bins · '+label(selectedModel)+' · Brier score '+(metrics?.brier?.toFixed(5)??'unavailable')}>
        {metrics?.calibration?<div className="scroll"><table><thead><tr><th>Mean predicted</th><th>Observed fraud</th><th>Records</th></tr></thead>
          <tbody>{metrics.calibration.map((row,i)=><tr key={i}><td>{pct(row.predicted)}</td><td>{pct(row.observed)}</td><td>{row.rows}</td></tr>)}</tbody></table></div>:<div className="empty">Probability calibration is unavailable for this score.</div>}
      </Panel>
      <Panel title="Workflow comparison" description="Paired cases and frozen rules · core latency excludes queued enrichments">
        <div className="scroll"><table><thead><tr><th>Workflow</th><th>Rule checks</th><th>Fraud escalation recall</th><th>Warning recall</th><th>Missed warnings</th><th>p95 latency</th></tr></thead><tbody>
          {(['adaptive','always-run'] as const).map(mode=><tr key={mode}><td>{label(mode)}</td><td>{num.format(data.workflow[mode].rule_checks)}</td>
            <td>{pct(data.workflow[mode].escalation_recall)}</td><td>{pct(data.workflow[mode].warning_recall)}</td><td>{data.workflow[mode].missed_warnings??0}</td>
            <td>{data.workflow.performance[mode].latency_p95_ms.toFixed(2)} ms</td></tr>)}</tbody></table></div>
      </Panel>
      <Panel title="Global feature attribution" description="Mean absolute SHAP and signed median in the model’s output units." action={
        insight.data&&<label className="inline-label">Cohort<select value={cohort} onChange={e=>setCohort(e.target.value)}>
          {Object.keys(insight.data.cohorts).map(name=><option value={name} key={name}>{label(name)}</option>)}</select></label>}>
        {insight.error?<Notice>{failure(insight.error)}</Notice>:importance?<div className="scroll"><table><thead><tr><th>Feature</th><th>Mean absolute SHAP</th><th>Signed median</th></tr></thead>
          <tbody>{importance.features.slice(0,15).map(item=><tr key={item.feature}><td>{item.feature}</td><td>{item.mean_absolute.toFixed(5)}</td><td>{item.signed_quantiles[2].toFixed(5)}</td></tr>)}</tbody></table></div>
          :<div className="empty">Feature attribution is unavailable for this model and cohort.</div>}
      </Panel>
      <Panel title="Permutation importance" description="Average-precision drop from reordering groups of related features on a held-out sample.">
        {insight.data?<div className="scroll"><table><thead><tr><th>Feature group</th><th>Mean AP drop</th><th>Standard deviation</th></tr></thead>
          <tbody>{insight.data.permutation.groups.slice(0,12).map(item=><tr key={item.features.join(',')}><td>{item.features.join(', ')}</td><td>{item.mean_ap_drop.toFixed(5)}</td><td>{item.std.toFixed(5)}</td></tr>)}</tbody>
          </table></div>:<div className="empty">Permutation analysis unavailable.</div>}
      </Panel></>:<Notice>No frozen evaluation has been loaded yet.</Notice>}
  </>
}
