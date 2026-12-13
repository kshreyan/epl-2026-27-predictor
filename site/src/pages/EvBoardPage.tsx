import { useDashboardJson } from '../lib/useDashboardData'
import { formatKickoff, pct } from '../lib/format'
import { PageState } from '../components/PageState'

/* eslint-disable @typescript-eslint/no-explicit-any */
interface Board {
  generated_at: string
  rule: string
  validated_pairs: string[]
  backtest: { reference: string; bets: number; hit_rate: number; claimed_ev: number; roi: number; roi_lo: number; roi_hi: number; n_clv: number; avg_clv: number | null }[]
  validated_legs: any[]
  unvalidated_leg_count: number
  parlays: { n_legs: number; odds: number; p_hit: number; ev: number; kelly_quarter: number; legs: any[] }[]
}

const REF_LABEL: Record<string, string> = {
  model: 'Our model', pinnacle: "Pinnacle's fair price", consensus: 'Other bookmakers (consensus)',
}
const th = 'px-2 py-1 text-left font-normal text-[var(--color-text-faint)]'
const td = 'tnum px-2 py-1'

export function EvBoardPage() {
  const { data, error, loading } = useDashboardJson<Board>('ev_board.json')
  if (loading || error || !data) return <PageState loading={loading} error={error} />

  return (
    <div className="mx-auto max-w-6xl space-y-6 px-4 py-6 text-[12px]">
      <section className="space-y-2">
        <h2 className="text-[13px] font-medium">+EV legs and parlays</h2>
        <p className="max-w-3xl text-[11px] text-[var(--color-text-dim)]">
          A leg is "+EV" when its probability times the best sportsbook price is above 1. That is only as good as the probability
          behind it, so legs are published only for sources that have actually made money on this season's real odds (backtest
          below, re-run weekly). {data.rule} Not betting advice; parlays multiply both edge and losses.
        </p>
      </section>

      <section>
        <h3 className="mb-1 text-[12px] font-medium">Backtest: did +EV legs make money this season?</h3>
        <table className="w-full">
          <thead><tr><th className={th}>Probability source</th><th className={th}>Bets</th><th className={th}>Won</th><th className={th}>Claimed edge</th><th className={th}>Actual return</th><th className={th}>95% range</th><th className={th}>Closing line value</th></tr></thead>
          <tbody>
            {data.backtest.map((b) => (
              <tr key={b.reference} className="border-t border-[var(--color-border)]">
                <td className="px-2 py-1">{REF_LABEL[b.reference] ?? b.reference}</td>
                <td className={td}>{b.bets}</td>
                <td className={td}>{pct(b.hit_rate, 0)}</td>
                <td className={td}>{pct(b.claimed_ev)}</td>
                <td className={td}>{pct(b.roi)}</td>
                <td className={td}>{b.roi_lo == null ? '—' : `${pct(b.roi_lo)} to ${pct(b.roi_hi)}`}</td>
                <td className={td}>{b.avg_clv == null ? '—' : `${pct(b.avg_clv)} (${b.n_clv})`}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>

      <section className="border border-[var(--color-border)] bg-[var(--color-panel)] p-3">
        {data.validated_pairs.length === 0 ? (
          <p>
            <strong>No source has a proven edge yet, so there are no picks or parlays today.</strong> {data.unvalidated_leg_count} legs
            look +EV on paper but come from sources that lost money in the backtest. A league unlocks here automatically if its
            weekly backtest turns significantly positive.
          </p>
        ) : (
          <p>Validated: {data.validated_pairs.join(', ')}.</p>
        )}
      </section>

      {data.validated_legs.length > 0 && (
        <section>
          <h3 className="mb-1 text-[12px] font-medium">Validated legs</h3>
          <table className="w-full">
            <thead><tr><th className={th}>Kickoff</th><th className={th}>Match</th><th className={th}>Pick</th><th className={th}>Price</th><th className={th}>Bookmaker</th><th className={th}>Probability</th><th className={th}>EV</th><th className={th}>¼ Kelly</th></tr></thead>
            <tbody>
              {data.validated_legs.map((l, i) => (
                <tr key={i} className="border-t border-[var(--color-border)]">
                  <td className={td}>{formatKickoff(l.kickoff_utc)}</td>
                  <td className="px-2 py-1">{l.home_team} v {l.away_team}</td>
                  <td className="px-2 py-1">{l.pick}</td>
                  <td className={td}>{l.odds.toFixed(2)}</td>
                  <td className="px-2 py-1">{l.bookmaker}</td>
                  <td className={td}>{pct(l.p_true)}</td>
                  <td className={td}>{pct(l.ev)}</td>
                  <td className={td}>{pct(l.kelly_quarter)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>
      )}

      {data.parlays.length > 0 && (
        <section>
          <h3 className="mb-1 text-[12px] font-medium">Parlays (round-robin of validated legs)</h3>
          <table className="w-full">
            <thead><tr><th className={th}>Legs</th><th className={th}>Odds</th><th className={th}>Hit chance</th><th className={th}>EV</th><th className={th}>¼ Kelly</th></tr></thead>
            <tbody>
              {data.parlays.map((p, i) => (
                <tr key={i} className="border-t border-[var(--color-border)]">
                  <td className="px-2 py-1">{p.legs.map((l) => `${l.pick} (${l.odds.toFixed(2)})`).join(' + ')}</td>
                  <td className={td}>{p.odds.toFixed(2)}</td>
                  <td className={td}>{pct(p.p_hit)}</td>
                  <td className={td}>{pct(p.ev)}</td>
                  <td className={td}>{pct(p.kelly_quarter)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>
      )}
      <p className="text-[10px] text-[var(--color-text-faint)]">Updated {data.generated_at}.</p>
    </div>
  )
}
