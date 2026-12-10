import { Fragment, useMemo, useState } from 'react'
import { CartesianGrid, Legend, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { useDashboardJson } from '../lib/useDashboardData'
import { formatKickoff, pct } from '../lib/format'
import { MetaDetail, RISK_LEVELS, RiskChip, STATUSES, type MetaAssessment, type MetaRow } from '../lib/meta'
import { PageState } from '../components/PageState'

/* eslint-disable @typescript-eslint/no-explicit-any */
type Eval = any
interface Performance { generated_at: string; note: string; leagues: Record<string, { market?: Eval; model?: Eval; prospective: { n: number; accuracy?: number } }> }

const LEAGUE_NAMES: Record<string, string> = {
  epl: 'Premier League', la_liga: 'La Liga', serie_a: 'Serie A', bundesliga: 'Bundesliga', ligue_1: 'Ligue 1',
  ucl: 'Champions League', uel: 'Europa League', uecl: 'Conference League', nfl: 'NFL', nba: 'NBA', ncaaf: 'NCAA Football', ncaab: 'NCAA Basketball',
}
const REGIME_LABEL = { market: 'With a market price', model: 'Model only (no price yet)' }
const sel = 'border border-[var(--color-border)] bg-[var(--color-panel)] px-2 py-1 text-[12px]'
const th = 'px-2 py-1 text-left font-normal text-[var(--color-text-faint)]'
const td = 'tnum px-2 py-1'

export function ReliabilityPage({ leagueId }: { leagueId: string }) {
  const { data, error, loading } = useDashboardJson<MetaAssessment>(`${leagueId}_meta_assessment.json`)
  const { data: perf } = useDashboardJson<Performance>('meta_performance.json')
  const [days, setDays] = useState(7)
  const [risk, setRisk] = useState('')
  const [status, setStatus] = useState('')
  const [regime, setRegime] = useState('')
  const [minProb, setMinProb] = useState(0)
  const [minSuccess, setMinSuccess] = useState(0)
  const [maxDisagree, setMaxDisagree] = useState('')
  const [sort, setSort] = useState<'kickoff' | 'fail_asc' | 'fail_desc' | 'prob_desc'>('kickoff')
  const [open, setOpen] = useState<string | null>(null)

  const rows = useMemo(() => {
    if (!data) return []
    const horizon = Date.now() + days * 86400000
    const out = data.rows.filter((r) =>
      new Date(r.kickoff_utc).getTime() <= horizon &&
      (!risk || r.risk_level === risk) && (!status || r.filter_status === status) && (!regime || r.regime === regime) &&
      r.base_win_probability >= minProb && r.meta_success_probability >= minSuccess &&
      (!maxDisagree || (r.model_only_probability != null &&
        Math.abs(r.model_only_probability - r.base_win_probability) >= Number(maxDisagree))))
    const key: Record<typeof sort, (r: MetaRow) => number | string> = {
      kickoff: (r) => r.kickoff_utc, fail_asc: (r) => r.meta_failure_probability,
      fail_desc: (r) => -r.meta_failure_probability, prob_desc: (r) => -r.base_win_probability,
    }
    return [...out].sort((a, b) => (key[sort](a) < key[sort](b) ? -1 : key[sort](a) > key[sort](b) ? 1 : 0))
  }, [data, days, risk, status, regime, minProb, minSuccess, maxDisagree, sort])

  if (loading || error || !data) return <PageState loading={loading} error={error} />
  const lp = perf?.leagues?.[leagueId]

  return (
    <div className="mx-auto max-w-6xl space-y-6 px-4 py-6">
      <section className="space-y-2">
        <h2 className="text-[13px] font-medium">Pick reliability — {LEAGUE_NAMES[leagueId] ?? leagueId}</h2>
        <p className="max-w-3xl text-[11px] text-[var(--color-text-dim)]">
          For each upcoming game: the original pick, unchanged, and an estimate of how likely it is to be wrong, learned from
          walk-forward backtests. These are statistical estimates, not guarantees.{' '}
          {(['market', 'model'] as const).some((rg) => data.policies[rg]?.meta_validated)
            ? `A second-stage meta-model passed validation here for ${(['market', 'model'] as const).filter((rg) => data.policies[rg]?.meta_validated).map((rg) => REGIME_LABEL[rg].toLowerCase()).join(' and ')}; elsewhere the estimate is the recalibrated published probability.`
            : 'A second-stage meta-model was tested here and did not beat the published probability, so the estimate is the recalibrated published probability.'}
        </p>
        <div className="flex flex-wrap gap-2 text-[10px]">
          {(['market', 'model'] as const).map((rg) => {
            const p = data.policies[rg]
            return p ? (
              <span key={rg} className="rounded-sm border border-[var(--color-border)] px-1.5 py-0.5 text-[var(--color-text-dim)]">
                {REGIME_LABEL[rg]}: filter {p.filter_validated ? 'validated' : 'NOT validated'} · meta-model{' '}
                {p.meta_validated ? 'validated' : 'not validated'} · trained through {p.trained_through}
              </span>
            ) : null
          })}
          <span className="rounded-sm border border-[var(--color-border)] px-1.5 py-0.5 text-[var(--color-text-dim)]">
            Prospective (logged before kickoff): {data.prospective.n ? `${data.prospective.n} scored, ${pct(data.prospective.accuracy)} correct` : 'none scored yet'}
          </span>
        </div>
      </section>

      <section className="space-y-2">
        <div className="flex flex-wrap items-center gap-2 text-[11px]">
          <select className={sel} value={days} onChange={(e) => setDays(Number(e.target.value))} aria-label="Date range">
            {[1, 2, 3, 7, 14, 30, 365].map((d) => <option key={d} value={d}>next {d === 365 ? 'season' : `${d} day${d > 1 ? 's' : ''}`}</option>)}
          </select>
          <select className={sel} value={risk} onChange={(e) => setRisk(e.target.value)} aria-label="Risk level">
            <option value="">all risk levels</option>
            {RISK_LEVELS.map((r) => <option key={r}>{r}</option>)}
          </select>
          <select className={sel} value={status} onChange={(e) => setStatus(e.target.value)} aria-label="Filter status">
            <option value="">all statuses</option>
            {STATUSES.map((s) => <option key={s}>{s}</option>)}
          </select>
          <select className={sel} value={regime} onChange={(e) => setRegime(e.target.value)} aria-label="Data quality">
            <option value="">market price or model only</option>
            <option value="market">market price</option>
            <option value="model">model only</option>
          </select>
          <select className={sel} value={minProb} onChange={(e) => setMinProb(Number(e.target.value))} aria-label="Minimum original probability">
            {[0, 0.5, 0.6, 0.7, 0.8].map((v) => <option key={v} value={v}>original ≥ {pct(v, 0)}</option>)}
          </select>
          <select className={sel} value={minSuccess} onChange={(e) => setMinSuccess(Number(e.target.value))} aria-label="Minimum estimated success">
            {[0, 0.5, 0.6, 0.7, 0.8].map((v) => <option key={v} value={v}>est. success ≥ {pct(v, 0)}</option>)}
          </select>
          <select className={sel} value={maxDisagree} onChange={(e) => setMaxDisagree(e.target.value)} aria-label="Model vs market disagreement">
            <option value="">any model/market gap</option>
            {['0.05', '0.1', '0.15'].map((v) => <option key={v} value={v}>model vs market ≥ {Number(v) * 100} pts</option>)}
          </select>
          <select className={sel} value={sort} onChange={(e) => setSort(e.target.value as typeof sort)} aria-label="Sort">
            <option value="kickoff">sort: kickoff</option>
            <option value="fail_asc">sort: lowest failure first</option>
            <option value="fail_desc">sort: highest failure first</option>
            <option value="prob_desc">sort: highest original probability</option>
          </select>
          <span className="text-[var(--color-text-faint)]">{rows.length} games</span>
        </div>
        <div className="overflow-x-auto border border-[var(--color-border)]">
          <table className="w-full min-w-[900px] text-[11px]">
            <thead>
              <tr className="border-b border-[var(--color-border)]">
                {['Kickoff', 'Matchup', 'Original pick', 'Orig.', 'Market', 'Est. success', 'Est. failure', 'Adj.', 'Risk / status',
                  'Similar past picks', 'Key factors', 'Data', 'Updated'].map((h) => <th key={h} className={th}>{h}</th>)}
              </tr>
            </thead>
            <tbody>
              {rows.slice(0, 400).map((r) => (
                <Fragment key={r.match_id}>
                  <tr className="cursor-pointer border-b border-[var(--color-border)] hover:bg-[var(--color-panel)]"
                    onClick={() => setOpen(open === r.match_id ? null : r.match_id)}>
                    <td className={`${td} text-[var(--color-text-faint)]`}>{formatKickoff(r.kickoff_utc)}</td>
                    <td className="px-2 py-1">{r.home_team} v {r.away_team}</td>
                    <td className="px-2 py-1 text-[var(--color-accent)]">{r.original_pick}</td>
                    <td className={td}>{pct(r.base_win_probability)}</td>
                    <td className={td}>{pct(r.market_probability)}</td>
                    <td className={td}>{pct(r.meta_success_probability)}</td>
                    <td className={td}>{pct(r.meta_failure_probability)}</td>
                    <td className={td}>{(r.probability_adjustment * 100).toFixed(1)}</td>
                    <td className="px-2 py-1"><RiskChip row={r} /></td>
                    <td className={td}>{r.historical_comparable_accuracy == null ? '—' : `${pct(r.historical_comparable_accuracy, 0)} (n=${r.historical_comparable_n})`}</td>
                    <td className="px-2 py-1 text-[var(--color-text-dim)]">{[...r.risk_factors_increasing, ...r.risk_factors_decreasing][0]?.split(' (')[0] ?? '—'}</td>
                    <td className="px-2 py-1 text-[var(--color-text-dim)]">{r.data_quality}</td>
                    <td className={`${td} text-[var(--color-text-faint)]`}>{r.last_updated ? formatKickoff(r.last_updated) : '—'}</td>
                  </tr>
                  {open === r.match_id && (
                    <tr className="border-b border-[var(--color-border)] bg-[var(--color-panel)]">
                      <td colSpan={13} className="px-3 py-3"><MetaDetail row={r} /></td>
                    </tr>
                  )}
                </Fragment>
              ))}
            </tbody>
          </table>
        </div>
        {rows.length > 400 && <p className="text-[10px] text-[var(--color-text-faint)]">Showing the first 400; narrow the filters to see the rest.</p>}
      </section>

      {lp && (['market', 'model'] as const).map((rg) => lp[rg] && <HistoricalSection key={rg} ev={lp[rg]} title={REGIME_LABEL[rg]} />)}
      {perf && <AllLeagues perf={perf} />}
    </div>
  )
}

function HistoricalSection({ ev, title }: { ev: Eval; title: string }) {
  const d = ev.decision
  if (d?.status !== 'evaluated') return null
  const curve = (ev.selective.policy as any[]).map((s, i) => ({
    coverage: Math.round(s.coverage * 100),
    deployed: +(s.retained_accuracy * 100).toFixed(1),
    raw: +(s.ref_retained_accuracy * 100).toFixed(1),
    meta: +(ev.selective.best_meta[i].retained_accuracy * 100).toFixed(1),
  })).reverse()
  const cands = Object.entries(ev.candidates as Record<string, any>).sort((a, b) => a[1].all_test_periods.log_loss - b[1].all_test_periods.log_loss)
  return (
    <section className="space-y-3 border-t border-[var(--color-border)] pt-4">
      <h3 className="text-[12px] font-medium">Historical evaluation — {title}</h3>
      <p className="text-[11px] text-[var(--color-text-dim)]">
        Walk-forward backtest, {ev.n_rows} games ({ev.seasons[0]}–{ev.seasons[ev.seasons.length - 1]}). Best meta-model ({d.best_meta}) vs best
        baseline ({d.best_baseline}): log-loss gain {d.gain_mean.toFixed(4)} (95% CI {d.gain_ci_low.toFixed(4)} to {d.gain_ci_high.toFixed(4)}),
        {' '}{d.periods_won}/{d.n_periods} periods won, holdout {d.holdout_gain.toFixed(4)} → meta-model {d.meta_validated ? 'validated' : 'not validated'}.
        Deployed: {d.deployed_policy}. These are backtests, not prospective results.
      </p>
      <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
        <div className="h-56">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={curve} margin={{ top: 5, right: 10, bottom: 15, left: 0 }}>
              <CartesianGrid stroke="var(--color-border)" />
              <XAxis dataKey="coverage" tick={{ fontSize: 10, fill: 'var(--color-text-faint)' }} label={{ value: 'coverage %', fontSize: 10, position: 'insideBottom', offset: -8, fill: 'var(--color-text-faint)' }} />
              <YAxis domain={['auto', 'auto']} tick={{ fontSize: 10, fill: 'var(--color-text-faint)' }} unit="%" />
              <Tooltip contentStyle={{ background: 'var(--color-panel)', border: '1px solid var(--color-border)', fontSize: 11 }} />
              <Legend wrapperStyle={{ fontSize: 10 }} />
              <Line dataKey="deployed" name="deployed policy" stroke="var(--color-accent)" dot={false} />
              <Line dataKey="raw" name="raw probability" stroke="var(--color-text-dim)" dot={false} strokeDasharray="4 3" />
              <Line dataKey="meta" name={`best meta (${d.best_meta})`} stroke="var(--color-positive)" dot={false} />
            </LineChart>
          </ResponsiveContainer>
          <p className="text-[10px] text-[var(--color-text-faint)]">Retained accuracy as the riskiest picks are set aside.</p>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-[11px]">
            <thead><tr>{['Risk level', 'n', 'Won', 'Holdout n', 'Holdout won'].map((h) => <th key={h} className={th}>{h}</th>)}</tr></thead>
            <tbody>
              {Object.entries(ev.risk_classes as Record<string, any>).map(([k, v]) => (
                <tr key={k} className="border-t border-[var(--color-border)]">
                  <td className="px-2 py-1">{k}</td><td className={td}>{v.all_test_periods.n}</td>
                  <td className={td}>{pct(v.all_test_periods.success_rate)}</td><td className={td}>{v.holdout.n}</td>
                  <td className={td}>{pct(v.holdout.success_rate)}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <p className="pt-1 text-[10px] text-[var(--color-text-faint)]">
            Filter (pass = very low + low): {pct(ev.filter.pass_coverage, 0)} of picks pass, {pct(ev.filter.pass_accuracy)} won vs {pct(ev.filter.all_accuracy)} overall —{' '}
            {ev.filter.validated ? 'validated' : 'not validated'}.
          </p>
        </div>
      </div>
      <div className="overflow-x-auto">
        <table className="w-full min-w-[640px] text-[11px]">
          <thead><tr>{['Candidate', 'Log loss', 'Brier', 'AUROC', 'AUPRC', 'Calib. error', 'Slope'].map((h) => <th key={h} className={th}>{h}</th>)}</tr></thead>
          <tbody>
            {cands.map(([n, m]) => (
              <tr key={n} className="border-t border-[var(--color-border)]">
                <td className="px-2 py-1">{n}</td>
                <td className={td}>{m.all_test_periods.log_loss.toFixed(4)}</td><td className={td}>{m.all_test_periods.brier.toFixed(4)}</td>
                <td className={td}>{m.all_test_periods.auroc?.toFixed(3) ?? '—'}</td><td className={td}>{m.all_test_periods.auprc?.toFixed(3) ?? '—'}</td>
                <td className={td}>{m.all_test_periods.ece.toFixed(3)}</td><td className={td}>{m.all_test_periods.calibration_slope?.toFixed(2) ?? '—'}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {ev.betting?.available && <BettingTable b={ev.betting} />}
      <div className="overflow-x-auto">
        <table className="w-full min-w-[560px] text-[11px]">
          <thead><tr>{['Picks per group', 'Groups', 'All correct (observed)', 'Predicted', 'Avg. wrong'].map((h) => <th key={h} className={th}>{h}</th>)}</tr></thead>
          <tbody>
            {(ev.groups.all_picks as any[]).filter((g) => [2, 3, 5, 10].includes(g.group_size)).map((g) => (
              <tr key={g.group_size} className="border-t border-[var(--color-border)]">
                <td className={td}>{g.group_size}</td><td className={td}>{g.n_groups}{g.reliable ? '' : ' (few)'}</td>
                <td className={td}>{pct(g.observed_all_correct)}</td><td className={td}>{pct(g.predicted_all_correct)}</td>
                <td className={td}>{g.observed_incorrect.toFixed(2)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  )
}

function BettingTable({ b }: { b: Eval }) {
  const legs = [2, 3, 5]
  return (
    <div className="space-y-1">
      <h4 className="text-[11px] text-[var(--color-text-dim)]">
        Strategies on the same dates at the recorded price ({b.n_priced} priced picks, bookmaker margin included)
      </h4>
      <div className="overflow-x-auto">
        <table className="w-full min-w-[760px] text-[11px]">
          <thead>
            <tr>{['Strategy', 'Picks', 'Won', 'Losers removed', 'Return / unit (95% CI)', ...legs.map((k) => `${k}-leg hit / return`)].map((h) => <th key={h} className={th}>{h}</th>)}</tr>
          </thead>
          <tbody>
            {Object.entries(b.strategies as Record<string, any>).map(([name, st]) => (
              <tr key={name} className="border-t border-[var(--color-border)]">
                <td className="px-2 py-1">{name}</td>
                <td className={td}>{st.n ?? 0}</td>
                <td className={td}>{st.n ? pct(st.win_rate) : '—'}</td>
                <td className={td}>{st.n ? st.losers_rejected : '—'}</td>
                <td className={td}>{st.n ? `${st.single_roi.toFixed(3)} (${st.single_roi_ci_low.toFixed(3)}, ${st.single_roi_ci_high.toFixed(3)})` : '—'}</td>
                {legs.map((k) => {
                  const p = (st.parlays ?? []).find((x: any) => x.legs === k)
                  return <td key={k} className={td}>{p ? `${pct(p.hit_rate, 0)} / ${p.net_return_per_unit.toFixed(2)}${p.reliable ? '' : ' (few)'}` : '—'}</td>
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}

function AllLeagues({ perf }: { perf: Performance }) {
  return (
    <section className="space-y-2 border-t border-[var(--color-border)] pt-4">
      <h3 className="text-[12px] font-medium">All leagues (walk-forward backtests)</h3>
      <div className="overflow-x-auto">
        <table className="w-full min-w-[760px] text-[11px]">
          <thead><tr>{['League', 'Regime', 'Accuracy', 'Filtered', 'Coverage', 'Test games', 'Meta-model', 'Filter', 'Prospective'].map((h) => <th key={h} className={th}>{h}</th>)}</tr></thead>
          <tbody>
            {Object.entries(perf.leagues).flatMap(([lg, v]) => (['market', 'model'] as const).map((rg) => {
              const ev = v[rg]
              if (!ev || ev.decision?.status !== 'evaluated') return null
              return (
                <tr key={lg + rg} className="border-t border-[var(--color-border)]">
                  <td className="px-2 py-1">{LEAGUE_NAMES[lg] ?? lg}</td><td className="px-2 py-1">{rg === 'market' ? 'market price' : 'model only'}</td>
                  <td className={td}>{pct(ev.filter.all_accuracy)}</td><td className={td}>{pct(ev.filter.pass_accuracy)}</td>
                  <td className={td}>{pct(ev.filter.pass_coverage, 0)}</td><td className={td}>{ev.candidates.raw.all_test_periods.n}</td>
                  <td className="px-2 py-1">{ev.decision.meta_validated ? 'validated' : 'not validated'}</td>
                  <td className="px-2 py-1">{ev.filter.validated ? 'validated' : 'not validated'}</td>
                  <td className={td}>{rg === 'market' ? (v.prospective.n ? `${v.prospective.n} scored` : 'none yet') : ''}</td>
                </tr>
              )
            }))}
          </tbody>
        </table>
      </div>
      <p className="text-[10px] text-[var(--color-text-faint)]">{perf.note}</p>
    </section>
  )
}
