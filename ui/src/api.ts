import type { components, paths } from './openapi'

export type Identity = components['schemas']['Identity']
export type Job = components['schemas']['JobView']
export type Accepted = components['schemas']['JobAccepted']
export type Replay = components['schemas']['Replay']
export type Review = components['schemas']['Review']
export type Submission = components['schemas']['Submission']
export type Route = keyof paths

export type Rule = {
  id: string; version: string; status: string; reason: string; field: string; category: string
  description: string; value: string | number | boolean | null; threshold: number | boolean
  comparator: string; unit: string; severity: string; applicable: boolean; reference: string
}
export type Component = { probability: number; weight: number; weighted_probability: number; threshold: number }
export type ShortExplanation = {
  status: 'PENDING' | 'READY' | 'LOCAL' | 'FALLBACK'
  source: 'foundry' | 'evidence'
  text: string
}
export type Assessment = {
  fraud: { probability: number; flag: boolean; threshold: number; disagreement: number; components: Record<string, Component> } | null
  anomaly: { percentile: number; raw: number; threshold: number; flag: boolean } | null
  risk: { score: number | null; band: string; bands: {medium: number; high: number};
    factors: Record<string, { value: number | null; weight: number; points: number | null }> }
  monitoring: { identity_present: boolean; identity_completeness: number; history: string; velocity: number | null }
  rules: Rule[]; recommendation: string; decision_rule: string; routing: string; reasons: string[]
  review_required: boolean; scoring_error: string | null; bundle: string; policy_version: string
  short_explanation?: ShortExplanation
}
export type Run = { id: string; case_id: string; job_id: string; bundle: string; mode: string; status: string;
  explanation_status: string; assessment?: Assessment; created_at: string }
export function isAnalysisPending(run?: Run) {
  return run?.status === 'PENDING' || run?.assessment?.short_explanation?.status === 'PENDING'
}
export type Transaction = components['schemas']['TransactionView']
export type Listing = components['schemas']['TransactionPage']
export type Summary = { total: number; evaluated: number; fraud_flags: number; high_risk: number; incomplete: number; open_alerts: number
  as_of: string; series: {start: number; transactions: number; alerts: number}[]
  replays: {id: string; status: string; completed: number; body: Replay; created_at: string}[] }
export type ReviewLine = { id: string; actor: string; action: string; disposition: string | null; reason: string; created_at: string }
export type Case = { id: string; source: string; source_id: string; source_time: number; status: string; version: number;
  disposition: string | null; assignee: string | null; runs: Run[]; reviews: ReviewLine[];
  transaction: {amount: number; product: string; identity_present: boolean; synthetic: boolean; device_info?: string | null} }
export type EventEntry = components['schemas']['EventView']
export type Contribution = {feature: string; contribution: number}
export type Attribution = { units: string; method: string; base_value: number; explained_output: number; additivity_error: number;
  remaining_contribution: number; features: Contribution[] }
export type Explanation = { status: string; bundle: string; local: {models: Record<string, Attribution>} | null }
export type Alert = {id: string; case_id: string; run_id: string; severity: string; case_status: string; source_id: string;
  findings: {reasons: string[]; rules: string[]}; created_at: string}
export type Report = {id: string; run_id: string; version: number; status: string; kind: string;
  validation: {status: string; reason?: string; provider?: string} | null; approved_by?: string; approved_at?: string; created_at: string
  content?: {mode: string; sections: {title: string; text: string; evidence_ids: string[]}[]}
  packet?: {case_version: number; bundle: string; policy_version: string; review_required: boolean;
    human_reviews: ReviewLine[]}}
export type Model = {version: string; profile: string; feature_version: string; training: {counts: number[]; seed: number; threads: number}}
export type ModelListing = { active: string; items: Model[] }
export type EvaluationListing = {
  items: {bundle: string; profile: string; rows: number; evaluated_at: string}[]
  research?: {name: string; fit: number; holdout: number; target: number; average_precision: number;
    precision: number; recall: number; accuracy: number | null; threshold: number; meets_both: boolean}[]
}
export type ModelMetrics = {average_precision?: number; roc_auc?: number; accuracy: number; precision: number; recall: number; f1: number;
  threshold: number; tp: number; fp: number; tn: number; fn: number; brier?: number; alerts: number;
  precision_recall?: number[][]; roc?: number[][]; calibration?: {predicted: number; observed: number; rows: number}[] }
export type Evaluation = {bundle: string; profile: string; rows: number; fraud: number; prevalence: number;
  models: Record<string,ModelMetrics>;
  protocol?: {split?: {method: string; seed: number}};
  workflow: Record<'adaptive'|'always-run',{rule_checks: number; escalation_recall: number; warning_recall: number; missed_warnings?: number; reduced: number}>
    & {performance:Record<string,{latency_p50_ms: number;latency_p95_ms: number;throughput_per_second: number}>} }
export type Importance = {bundle: string; cohorts: Record<string,{rows:number;sample_size:number;
  models:Record<string,{units:string;features:{feature:string;mean_absolute:number;signed_quantiles:number[]}[]}>}>;
  permutation:{sample_size:number;groups:{features:string[];mean_ap_drop:number;std:number}[]} }

export class ApiError extends Error {
  status: number
  constructor(status: number, message: string) {super(message); this.status=status}
}

export async function api<T>(route: Route, options: {
  params?: Record<string,string>; query?: URLSearchParams; method?: string; body?: unknown; csrf?: string; key?: string
} = {}): Promise<T> {
  const path = route.replace(/\{([^}]+)\}/g, (_, name: string) => encodeURIComponent(options.params?.[name] ?? ''))
  const headers = new Headers()
  if (options.body !== undefined) headers.set('Content-Type','application/json')
  if (options.csrf) headers.set('X-CSRF-Token',options.csrf)
  if (options.key) headers.set('Idempotency-Key',options.key)
  const response = await fetch(path + (options.query?.size ? '?' + options.query.toString() : ''), {
    method:options.method ?? 'GET', headers, credentials:'same-origin',
    body:options.body===undefined ? undefined : JSON.stringify(options.body),
  })
  if (!response.ok) {
    const error = await response.json().catch(()=>null)
    throw new ApiError(response.status,error?.message ?? 'The application could not complete this request.')
  }
  if (response.status===204) return undefined as T
  return response.json() as Promise<T>
}

export function mutate<T>(route:Route, identity:Identity, body:unknown, params?:Record<string,string>) {
  return api<T>(route,{method:'POST',body,params,csrf:identity.csrf,key:crypto.randomUUID()})
}
