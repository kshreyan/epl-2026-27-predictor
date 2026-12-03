// Pick-reliability (meta-prediction) data and shared UI. Data comes from
// src/meta/live.py -> data/outputs/dashboard/<league>_meta_assessment.json.
// These are statistical assessments from historical backtests, never
// guarantees; the original pick is always shown unchanged.
import { pct } from './format'

export interface MetaRow {
  match_id: string
  kickoff_utc: string
  league: string
  home_team: string
  away_team: string
  regime: 'market' | 'model'
  original_pick: string
  original_outcome: string
  original_probabilities: { home_win: number; draw: number; away_win: number }
  base_win_probability: number
  market_probability: number | null
  model_only_probability: number | null
  meta_failure_probability: number
  meta_success_probability: number
  probability_adjustment: number
  uncertainty_low: number
  uncertainty_high: number
  risk_level: string
  filter_status: string
  average_price?: number | null
  expected_value_at_average_price?: number | null
  line_movement?: number | null
  historical_comparable_accuracy: number | null
  historical_comparable_n: number
  risk_factors_increasing: string[]
  risk_factors_decreasing: string[]
  missing_information: string[]
  data_quality: string
  policy: string
  meta_model_validated: boolean
  artifact_version: string
  last_updated: string | null
}

export interface MetaPolicy {
  policy: string
  meta_validated: boolean
  filter_validated: boolean
  version: string
  trained_through: string
  thresholds: number[]
}

export interface MetaAssessment {
  league: string
  generated_at: string
  policies: Record<'market' | 'model', MetaPolicy | null>
  rows: MetaRow[]
  prospective: { n: number; accuracy?: number; brier?: number }
}

export const RISK_LEVELS = ['Very Low Risk', 'Low Risk', 'Moderate Risk', 'High Risk', 'Very High Risk']
export const STATUSES = ['PASSES VALIDATED FILTER', 'REQUIRES REVIEW', 'FAILS VALIDATED FILTER', 'INSUFFICIENT DATA', 'MODEL NOT VALIDATED']

const RISK_COLOR: Record<string, string> = {
  'Very Low Risk': 'var(--color-positive)',
  'Low Risk': '#a3d977',
  'Moderate Risk': 'var(--color-accent)',
  'High Risk': '#f59e6b',
  'Very High Risk': 'var(--color-negative)',
}

const STATUS_SHORT: Record<string, string> = {
  'PASSES VALIDATED FILTER': 'pass',
  'REQUIRES REVIEW': 'review',
  'FAILS VALIDATED FILTER': 'fail',
  'INSUFFICIENT DATA': 'insufficient data',
  'MODEL NOT VALIDATED': 'not validated',
}

export function RiskChip({ row }: { row: MetaRow }) {
  const unvalidated = row.filter_status === 'MODEL NOT VALIDATED' || row.filter_status === 'INSUFFICIENT DATA'
  const color = unvalidated ? 'var(--color-text-faint)' : RISK_COLOR[row.risk_level]
  return (
    <span
      className="rounded-sm border px-1.5 py-0.5 text-[10px]"
      style={{ borderColor: color, color }}
      title={`${row.risk_level} -- ${row.filter_status}. Estimated chance the pick fails: ${pct(row.meta_failure_probability)}. A historical estimate, not a guarantee.`}
    >
      {unvalidated ? STATUS_SHORT[row.filter_status] : `${row.risk_level.replace(' Risk', '')} risk · ${STATUS_SHORT[row.filter_status]}`}
    </span>
  )
}

export function MetaDetail({ row }: { row: MetaRow }) {
  const p = row.original_probabilities
  return (
    <div className="space-y-2 text-[11px] md:col-span-2">
      <h3 className="text-[10px] uppercase tracking-wide text-[var(--color-text-faint)]">Pick reliability</h3>
      <div className="tnum grid grid-cols-2 gap-2 sm:grid-cols-4">
        <Stat label="Original pick" value={`${row.original_pick} (${pct(row.base_win_probability)})`} />
        <Stat label="Est. success" value={`${pct(row.meta_success_probability)} (${pct(row.uncertainty_low, 0)}–${pct(row.uncertainty_high, 0)})`} />
        <Stat label="Est. failure" value={pct(row.meta_failure_probability)} />
        <Stat label="Adjustment" value={`${row.probability_adjustment >= 0 ? '+' : ''}${(row.probability_adjustment * 100).toFixed(1)} pts`} />
        <Stat label="Risk level" value={row.risk_level} />
        <Stat label="Filter status" value={row.filter_status} />
        <Stat
          label="Similar past picks"
          value={row.historical_comparable_accuracy == null ? '—' : `${pct(row.historical_comparable_accuracy)} won (n=${row.historical_comparable_n})`}
        />
        <Stat label="Data" value={row.data_quality} />
        {row.average_price != null && <Stat label="Average price" value={row.average_price.toFixed(2)} />}
        {row.expected_value_at_average_price != null && (
          <Stat label="Exp. value per unit" value={`${row.expected_value_at_average_price >= 0 ? '+' : ''}${row.expected_value_at_average_price.toFixed(3)}`} />
        )}
        {row.line_movement != null && (
          <Stat label="Price move since first seen" value={`${row.line_movement >= 0 ? '+' : ''}${(row.line_movement * 100).toFixed(1)} pts`} />
        )}
      </div>
      <div className="tnum text-[var(--color-text-dim)]">
        Published probabilities: home {pct(p.home_win)}
        {p.draw > 0 ? ` · draw ${pct(p.draw)}` : ''} · away {pct(p.away_win)}
        {row.market_probability != null && ` · market (no-vig) for the pick ${pct(row.market_probability)}`}
        {row.model_only_probability != null && ` · model only ${pct(row.model_only_probability)}`}
      </div>
      {row.risk_factors_increasing.length > 0 && <List label="Raises risk" items={row.risk_factors_increasing} />}
      {row.risk_factors_decreasing.length > 0 && <List label="Lowers risk" items={row.risk_factors_decreasing} />}
      <List label="Missing information" items={row.missing_information} />
      <p className="text-[var(--color-text-faint)]">
        Policy: {row.policy === 'platt' || row.policy === 'bucket' ? 'recalibrated published probability' : row.policy}
        {row.meta_model_validated ? '' : ' (no second-stage meta-model passed validation for this league)'} · version {row.artifact_version}.
        The range is the 10th–90th percentile across bootstrap refits: uncertainty in the estimate, not a guaranteed range for this game.
        Expected value uses the estimated success chance and the average bookmaker price; historically no strategy here earned a
        reliably positive return after the bookmaker margin.
      </p>
    </div>
  )
}

function Stat({ label, value }: { label: string; value: string }) {
  return (
    <div>
      <div className="text-[var(--color-text-faint)]">{label}</div>
      <div>{value}</div>
    </div>
  )
}

function List({ label, items }: { label: string; items: string[] }) {
  return (
    <div>
      <span className="text-[var(--color-text-faint)]">{label}: </span>
      {items.join('; ')}
    </div>
  )
}
