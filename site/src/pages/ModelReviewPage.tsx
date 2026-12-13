import { useDashboardJson } from '../lib/useDashboardData'
import { pct } from '../lib/format'
import { PageState } from '../components/PageState'

/* eslint-disable @typescript-eslint/no-explicit-any */
interface Review {
  league: string
  generated_at: string
  champion: string
  event: { action: string; from: string; to: string; at: string; evidence: any } | null
  diagnostics: any
  candidates: { spec: string; n: number; log_loss: number; live_log_loss: number | null }[]
  tests: { challenger: string; mean_gain: number; ci95: [number, number]; p_one_sided: number; alpha_needed: number; blocks_won: string; live_gain: number | null; passes: boolean }[]
  this_week: any[]
}
interface ReviewFile { generated_at: string; leagues: Review[] }

const SPEC_LABEL: Record<string, string> = {
  identity: 'No correction', temperature: 'Confidence scaling', bias: 'Home/draw/away bias',
  temperature_bias: 'Confidence + bias', team: 'Per-team misjudgment', full: 'All three',
}
const ATTR_LABEL: Record<string, string> = {
  correct: 'Correct pick', upset: 'Upset (market missed too)', model_error: 'Model error (market was right)',
  model_beat_market: 'Right where the market was wrong', missed_no_market: 'Missed (no market price)',
}
const th = 'px-2 py-1 text-left font-normal text-[var(--color-text-faint)]'
const td = 'tnum px-2 py-1'
const card = 'border border-[var(--color-border)] bg-[var(--color-panel)] p-3'

export function ModelReviewPage({ leagueId }: { leagueId: string }) {
  const { data, error, loading } = useDashboardJson<ReviewFile>('model_review.json')
  if (loading || error || !data) return <PageState loading={loading} error={error} />
  const r = data.leagues.find((l) => l.league === leagueId)
  if (!r) return <PageState loading={false} error="No review for this league yet" />
  const d = r.diagnostics
  const sc = d.scorecard ?? {}
  const be = d.betting_edge

  return (
    <div className="mx-auto max-w-6xl space-y-6 px-4 py-6 text-[12px]">
      <section className="space-y-2">
        <h2 className="text-[13px] font-medium">Weekly model review</h2>
        <p className="max-w-3xl text-[11px] text-[var(--color-text-dim)]">
          Every week each finished match is checked against what we published before kickoff, what the market said and the
          match's own stats. Candidate corrections are tested only on matches they never saw, and one replaces the active
          correction only if it is significantly better. Accuracy has a real ceiling: the market's own top pick is shown for
          comparison. Not betting advice.
        </p>
        <div className="flex flex-wrap gap-3">
          <div className={card}>Active correction<div className="text-[14px]">{SPEC_LABEL[r.champion] ?? r.champion}</div></div>
          {r.event && (
            <div className={card}>This week<div className="text-[14px]">{r.event.action}: {SPEC_LABEL[r.event.to] ?? r.event.to}</div></div>
          )}
          <div className={card}>Matches reviewed<div className="tnum text-[14px]">{d.n_matches}</div></div>
          {sc.published_accuracy != null && (
            <div className={card}>Our top pick right<div className="tnum text-[14px]">{pct(sc.published_accuracy)}</div></div>
          )}
          {sc.market_accuracy != null && (
            <div className={card}>Market's top pick right<div className="tnum text-[14px]">{pct(sc.market_accuracy)}</div></div>
          )}
          {sc.same_matches_market_log_loss != null && (
            <div className={card}>
              Log loss, same matches (lower is better)
              <div className="tnum text-[14px]">ours {sc.same_matches_published_log_loss.toFixed(3)} · market {sc.same_matches_market_log_loss.toFixed(3)}</div>
            </div>
          )}
        </div>
      </section>

      {d.attribution && (
        <section className="grid gap-6 md:grid-cols-2">
          <div>
            <h3 className="mb-1 text-[12px] font-medium">Where predictions went wrong</h3>
            <table className="w-full">
              <tbody>
                {Object.entries(d.attribution as Record<string, number>).sort((a, b) => b[1] - a[1]).map(([k, v]) => (
                  <tr key={k} className="border-t border-[var(--color-border)]"><td className="px-2 py-1">{ATTR_LABEL[k] ?? k}</td><td className={td}>{v}</td></tr>
                ))}
              </tbody>
            </table>
            {d.misses_against_run_of_play != null && (
              <p className="mt-1 text-[11px] text-[var(--color-text-dim)]">
                {d.misses_against_run_of_play} misses went against the run of play (the winner had at least 0.5 less xG) — variance rather than model error.
              </p>
            )}
          </div>
          <div>
            <h3 className="mb-1 text-[12px] font-medium">Bias and calibration</h3>
            <table className="w-full">
              <thead><tr><th className={th}>Outcome</th><th className={th}>Predicted</th><th className={th}>Observed</th></tr></thead>
              <tbody>
                {Object.entries(d.outcome_bias as Record<string, { predicted: number; observed: number }>).map(([k, v]) => (
                  <tr key={k} className="border-t border-[var(--color-border)]"><td className="px-2 py-1">{k.replace('_', ' ')}</td><td className={td}>{pct(v.predicted)}</td><td className={td}>{pct(v.observed)}</td></tr>
                ))}
              </tbody>
            </table>
            <p className="mt-1 text-[11px] text-[var(--color-text-dim)]">Expected calibration error {d.expected_calibration_error?.toFixed(3)}.</p>
            <p className="mt-1 text-[11px] text-[var(--color-text-dim)]">
              Over-rated: {d.most_overrated_teams.map((t: any) => t.team).join(', ') || '—'}. Under-rated: {d.most_underrated_teams.map((t: any) => t.team).join(', ') || '—'}.
            </p>
          </div>
        </section>
      )}

      {be && (
        <section className={card}>
          <h3 className="mb-1 text-[12px] font-medium">Betting edge vs the market</h3>
          <p className="text-[11px] text-[var(--color-text-dim)]">
            {be.rule} ({be.prices} prices): {be.n_bets} bets, ROI {be.roi == null ? '—' : pct(be.roi)}
            {be.roi_ci95 && `, 95% CI ${pct(be.roi_ci95[0])} to ${pct(be.roi_ci95[1])}`}.{' '}
            <strong>{be.proven_edge ? 'A proven edge.' : 'No proven edge — disagreeing with the market has not made money.'}</strong>
          </p>
        </section>
      )}

      <section>
        <h3 className="mb-1 text-[12px] font-medium">Candidate corrections (tested out of sample)</h3>
        <table className="w-full">
          <thead><tr><th className={th}>Candidate</th><th className={th}>Matches</th><th className={th}>Log loss</th><th className={th}>This season</th><th className={th}>Gain vs active</th><th className={th}>95% CI</th><th className={th}>Promoted?</th></tr></thead>
          <tbody>
            {r.candidates.map((c) => {
              const t = r.tests.find((x) => x.challenger === c.spec)
              return (
                <tr key={c.spec} className="border-t border-[var(--color-border)]">
                  <td className="px-2 py-1">{SPEC_LABEL[c.spec] ?? c.spec}{c.spec === r.champion ? ' (active)' : ''}</td>
                  <td className={td}>{c.n}</td>
                  <td className={td}>{c.log_loss.toFixed(4)}</td>
                  <td className={td}>{c.live_log_loss == null ? '—' : c.live_log_loss.toFixed(4)}</td>
                  <td className={td}>{t ? (t.mean_gain >= 0 ? '+' : '') + t.mean_gain.toFixed(4) : '—'}</td>
                  <td className={td}>{t ? `${t.ci95[0].toFixed(4)} to ${t.ci95[1].toFixed(4)}` : '—'}</td>
                  <td className={td}>{t ? (t.passes ? 'yes' : 'no') : '—'}</td>
                </tr>
              )
            })}
          </tbody>
        </table>
      </section>

      {r.this_week.length > 0 && (
        <section>
          <h3 className="mb-1 text-[12px] font-medium">Last 7 days, biggest misses first</h3>
          <table className="w-full">
            <thead><tr><th className={th}>Date</th><th className={th}>Match</th><th className={th}>Score</th><th className={th}>Result</th><th className={th}>Our pick</th><th className={th}>Our p(result)</th><th className={th}>Market p(result)</th><th className={th}>Why</th></tr></thead>
            <tbody>
              {r.this_week.slice(0, 25).map((m, i) => (
                <tr key={i} className="border-t border-[var(--color-border)]">
                  <td className={td}>{m.date}</td>
                  <td className="px-2 py-1">{m.home_team} v {m.away_team}</td>
                  <td className={td}>{m.home_score == null ? '' : `${m.home_score}-${m.away_score}`}</td>
                  <td className="px-2 py-1">{String(m.result).replace('_', ' ')}</td>
                  <td className="px-2 py-1">{String(m.pick).replace('_', ' ')}</td>
                  <td className={td}>{pct(m.pub_prob_of_result)}</td>
                  <td className={td}>{m.market_prob_of_result == null ? '—' : pct(m.market_prob_of_result)}</td>
                  <td className="px-2 py-1">{ATTR_LABEL[m.attribution] ?? m.attribution}{m.against_run_of_play ? ' · against the run of play' : ''}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>
      )}
      <p className="text-[10px] text-[var(--color-text-faint)]">Review generated {r.generated_at}.</p>
    </div>
  )
}
