import { useEffect, useMemo, useRef, useState } from 'react'
import { useDashboardJson } from '../lib/useDashboardData'
import type { Envelope, MarginSurvivalPayload, MarginSurvivalRow, MatchPredictionRow } from '../lib/types'
import { formatKickoff, pct } from '../lib/format'
import { DataQualityBadge } from '../components/DataQualityBadge'
import { ScorelineDistribution } from '../components/ScorelineDistribution'
import { FinalScore } from '../components/FinalScore'
import { Plus2Section } from '../components/Plus2Panel'
import { PageState } from '../components/PageState'
import { PickMoneylineBadge } from '../components/MarginBar'
import { MetaDetail, RiskChip, type MetaAssessment, type MetaRow } from '../lib/meta'

function ProbBar({ home, draw, away }: { home: number; draw: number; away: number }) {
  return (
    <div className="flex h-3 w-full overflow-hidden rounded-sm">
      <div style={{ width: `${home * 100}%` }} className="bg-[var(--color-accent)]" title={`Home ${pct(home)}`} />
      <div style={{ width: `${draw * 100}%` }} className="bg-[var(--color-text-faint)]" title={`Draw ${pct(draw)}`} />
      <div style={{ width: `${away * 100}%` }} className="bg-[var(--color-positive)]" title={`Away ${pct(away)}`} />
    </div>
  )
}

function PickChip({ label, value }: { label: string; value: string }) {
  // A real market with no real concept for this league (e.g. BTTS for
  // NFL/NBA -- dropped, not faked, see predict_team_sport_matches.py)
  // arrives as an empty string -- skip the chip entirely rather than
  // show a label with nothing next to it.
  if (!value) return null
  return (
    <span className="rounded-sm border border-[var(--color-border)] px-1.5 py-0.5 text-[10px]">
      <span className="text-[var(--color-text-faint)]">{label}: </span>
      <span className="tnum font-medium text-[var(--color-accent)]">{value}</span>
    </span>
  )
}

// A row computed after kickoff has no pre-game prediction on record and
// may reflect the result, so it is labeled rather than passed off as a
// real forecast (see src/models/prediction_freeze.py).
function PredictionSourceNote({ source }: { source?: string }) {
  if (source === 'after_kickoff') {
    return (
      <span
        className="rounded-sm border border-[var(--color-border)] px-1.5 py-0.5 text-[10px] text-[var(--color-text-faint)]"
        title="No prediction was recorded before this game started, so these numbers were computed afterwards and may reflect the result. Not a real pre-game forecast; excluded from accuracy checks."
      >
        computed after kickoff
      </span>
    )
  }
  if (source === 'ledger_pre_kickoff') {
    return (
      <span
        className="rounded-sm border border-[var(--color-border)] px-1.5 py-0.5 text-[10px] text-[var(--color-text-faint)]"
        title="Win probabilities are the last ones recorded before kickoff. The predicted score, spread and total were recomputed after kickoff."
      >
        pre-game win %
      </span>
    )
  }
  return null
}

function MatchRow({
  match, margin, highlighted, meta,
}: { match: MatchPredictionRow; margin?: { home?: MarginSurvivalRow; away?: MarginSurvivalRow }; highlighted?: boolean; meta?: MetaRow }) {
  const [open, setOpen] = useState(false)
  const rowRef = useRef<HTMLDivElement>(null)

  // Team search (see FixturesPage's TeamSearch) lands here: a fresh
  // MatchRow mount with highlighted=true (every matchweek switch
  // remounts every row, keyed by match_id, so this always fires on
  // the very first render of the target row, not a delayed catch-up).
  useEffect(() => {
    if (highlighted) {
      setOpen(true)
      rowRef.current?.scrollIntoView({ behavior: 'smooth', block: 'center' })
    }
  }, [highlighted])

  return (
    <div
      ref={rowRef}
      className={`border-b border-[var(--color-border)] last:border-0 ${highlighted ? 'ring-1 ring-inset ring-[var(--color-accent)]' : ''}`}
    >
      <button
        onClick={() => setOpen((o) => !o)}
        className="grid w-full grid-cols-[100px_1fr_80px_140px_auto] items-center gap-3 px-2 pt-2 text-left hover:bg-[var(--color-panel)]"
      >
        <span className="tnum text-[11px] text-[var(--color-text-faint)]">{formatKickoff(match.kickoff_utc)}</span>
        <span className="flex flex-wrap items-center gap-x-1.5 gap-y-0.5 text-[12px]">
          <span>{match.home_team}</span>
          {margin?.home?.pick_moneyline && <PickMoneylineBadge />}
          <span className="text-[var(--color-text-faint)]">v</span>
          <span>{match.away_team}</span>
          {margin?.away?.pick_moneyline && <PickMoneylineBadge />}
        </span>
        <span className="text-center">
          <span className="tnum block text-[13px] font-medium text-[var(--color-accent)]">
            {match.predicted_score_model_only}
          </span>
          <FinalScore
            status={match.status}
            actualHomeGoals={match.actual_home_goals}
            actualAwayGoals={match.actual_away_goals}
          />
        </span>
        <ProbBar home={match.home_win_prob_model_only} draw={match.draw_prob_model_only} away={match.away_win_prob_model_only} />
        <DataQualityBadge marketAvailable={match.market_available} dataQualityScore={match.data_quality_score} />
      </button>
      <button onClick={() => setOpen((o) => !o)} className="flex w-full flex-wrap gap-1.5 px-2 pb-2 pt-1.5 text-left hover:bg-[var(--color-panel)]">
        <PickChip label="ML" value={match.moneyline_pick} />
        <PickChip label="BTTS" value={match.btts_pick} />
        <PickChip label="Spread" value={match.spread_pick} />
        <PickChip label="Total" value={match.totals_pick} />
        <PredictionSourceNote source={match.prediction_source} />
        {meta && <RiskChip row={meta} />}
      </button>
      {open && (
        <div className="grid grid-cols-1 gap-4 border-t border-[var(--color-border)] bg-[var(--color-panel)] px-3 py-3 md:grid-cols-2">
          <div>
            <h3 className="mb-1 text-[10px] uppercase tracking-wide text-[var(--color-text-faint)]">Top-10 scorelines (model-only)</h3>
            <ScorelineDistribution scorelines={match.top_10_scorelines_model_only_json} />
          </div>
          <div className="space-y-2 text-[11px]">
            <h3 className="text-[10px] uppercase tracking-wide text-[var(--color-text-faint)]">Model vs. market</h3>
            <div className="tnum grid grid-cols-3 gap-2">
              <div>
                <div className="text-[var(--color-text-faint)]">Home</div>
                <div>{pct(match.home_win_prob_model_only)}</div>
              </div>
              <div>
                <div className="text-[var(--color-text-faint)]">Draw</div>
                <div>{pct(match.draw_prob_model_only)}</div>
              </div>
              <div>
                <div className="text-[var(--color-text-faint)]">Away</div>
                <div>{pct(match.away_win_prob_model_only)}</div>
              </div>
            </div>
            <p className="text-[var(--color-text-faint)]">
              {match.market_blend_applied
                ? 'Real market odds blended in (validated model+market blend).'
                : match.market_available
                  ? 'Market-integrated probabilities available.'
                  : 'No market data available -- no live odds feed is configured (model-only prediction).'}
            </p>
            <div className="flex flex-wrap gap-1.5 pt-1">
              <span className="rounded-sm border border-[var(--color-border)] px-1.5 py-0.5 text-[10px] text-[var(--color-text-faint)]">
                injury data: {match.injury_data_available ? 'available' : 'unavailable'}
              </span>
              <span className="rounded-sm border border-[var(--color-border)] px-1.5 py-0.5 text-[10px] text-[var(--color-text-faint)]">
                lineup data: {match.lineup_data_available ? 'available' : 'unavailable'}
              </span>
              <span className="rounded-sm border border-[var(--color-border)] px-1.5 py-0.5 text-[10px] text-[var(--color-text-faint)]">
                confidence: {pct(match.confidence)}
              </span>
              <span className="rounded-sm border border-[var(--color-border)] px-1.5 py-0.5 text-[10px] text-[var(--color-text-faint)]">
                upset risk: {pct(match.upset_risk)}
              </span>
            </div>
          </div>
          <div className="space-y-2 text-[11px] md:col-span-2">
            <h3 className="text-[10px] uppercase tracking-wide text-[var(--color-text-faint)]">Other markets</h3>
            <div className="tnum grid grid-cols-1 gap-3 sm:grid-cols-3">
              {/* No real "both teams to score" concept for NFL/NBA
                  (dropped, not faked -- see predict_team_sport_matches.py);
                  btts_pick arrives empty for those leagues, so the whole
                  card is skipped rather than showing 0.0%/0.0% as if it
                  were real data. */}
              {match.btts_pick && (
                <div className="border border-[var(--color-border)] p-2">
                  <div className="mb-1 flex items-center justify-between text-[10px] uppercase tracking-wide text-[var(--color-text-faint)]">
                    <span>Both teams to score</span>
                    <span title="No real market source exists for BTTS on this sport (checked directly) -- always model-only.">model-only</span>
                  </div>
                  <div className="flex justify-between"><span>Yes</span><span>{pct(match.btts_yes_prob_model_only)}</span></div>
                  <div className="flex justify-between"><span>No</span><span>{pct(match.btts_no_prob_model_only)}</span></div>
                </div>
              )}
              <div className="border border-[var(--color-border)] p-2">
                <div className="mb-1 flex items-center justify-between text-[10px] uppercase tracking-wide text-[var(--color-text-faint)]">
                  <span>Spread (line {match.handicap_line_model_only > 0 ? '+' : ''}{match.handicap_line_model_only})</span>
                  <span>{match.handicap_blend_applied ? 'market-blended' : 'model-only'}</span>
                </div>
                <div className="flex justify-between"><span>Home covers</span><span>{pct(match.home_cover_prob_model_only)}</span></div>
                <div className="flex justify-between"><span>Away covers</span><span>{pct(match.away_cover_prob_model_only)}</span></div>
              </div>
              <div className="border border-[var(--color-border)] p-2">
                <div className="mb-1 flex items-center justify-between text-[10px] uppercase tracking-wide text-[var(--color-text-faint)]">
                  <span>Totals (line {match.total_goals_line_model_only})</span>
                  <span>{match.totals_blend_applied ? 'market-blended' : 'model-only'}</span>
                </div>
                <div className="flex justify-between"><span>Over</span><span>{pct(match.over_prob_model_only)}</span></div>
                <div className="flex justify-between"><span>Under</span><span>{pct(match.under_prob_model_only)}</span></div>
              </div>
            </div>
          </div>
          {meta && <MetaDetail row={meta} />}
          <Plus2Section home={margin?.home} away={margin?.away} />
        </div>
      )}
    </div>
  )
}

export function FixturesPage({ leagueId }: { leagueId: string }) {
  const { data, error, loading } = useDashboardJson<Envelope<MatchPredictionRow>>(`${leagueId}_match_predictions.json`)
  // The +2 Margin Survival Engine (Phase 1) only covers the 5 domestic
  // leagues with a real, backtested Dixon-Coles fit -- see
  // compute_margin_survival.py's module docstring for why MLS has no
  // file here (Elo-only there; DC badly overfits its smaller real
  // backtest sample). A 404 for MLS is expected and handled gracefully
  // below (marginByMatch just stays empty).
  const { data: marginData } = useDashboardJson<MarginSurvivalPayload>(`${leagueId}_margin_survival.json`)
  // Optional: a missing file (pipeline not yet run) just leaves no chips.
  const { data: metaData } = useDashboardJson<MetaAssessment>(`${leagueId}_meta_assessment.json`)
  const metaByMatch = useMemo(() => new Map((metaData?.rows ?? []).map((r) => [r.match_id, r])), [metaData])
  const [pickedMatchweek, setPickedMatchweek] = useState<number | null>(null)
  const [searchText, setSearchText] = useState('')
  const [searchError, setSearchError] = useState<string | null>(null)
  const [highlightMatchId, setHighlightMatchId] = useState<string | null>(null)

  // FixturesPage isn't remounted on a league switch (same route shape,
  // `/:leagueId/*`, just a different param) -- confirmed directly this
  // session: without this, a search/matchweek selection made in one
  // league was silently carried over into whichever league the user
  // switched to next, both via the LeagueSwitcher dropdown and direct
  // URL navigation.
  useEffect(() => {
    setPickedMatchweek(null)
    setSearchText('')
    setSearchError(null)
    setHighlightMatchId(null)
  }, [leagueId])

  const marginByMatch = useMemo(() => {
    const map = new Map<string, { home?: MarginSurvivalRow; away?: MarginSurvivalRow }>()
    for (const row of marginData?.data ?? []) {
      const entry = map.get(row.match_id) ?? {}
      if (row.is_home) entry.home = row
      else entry.away = row
      map.set(row.match_id, entry)
    }
    return map
  }, [marginData])

  const matchweeks = useMemo(
    () => (data ? [...new Set(data.data.map((m) => m.matchweek))].sort((a, b) => a - b) : []),
    [data],
  )

  // Default to the first matchweek that isn't fully completed (rather
  // than always matchweek 1), so the page shows upcoming fixtures --
  // with real, current model+market predictions -- once the season is
  // underway, instead of an already-played week whose rows are frozen
  // at their original pre-kickoff values.
  // "scheduled" only: a postponed or cancelled game is not upcoming,
  // and must not pin the default to the week it was originally in.
  const defaultMatchweek = useMemo(() => {
    if (!data) return 1
    return matchweeks.find((mw) => data.data.some((m) => m.matchweek === mw && m.status === 'scheduled')) ?? matchweeks[0] ?? 1
  }, [data, matchweeks])
  const matchweek = pickedMatchweek ?? defaultMatchweek

  const matches = useMemo(
    () => (data ? data.data.filter((m) => m.matchweek === matchweek).sort((a, b) => a.kickoff_utc.localeCompare(b.kickoff_utc)) : []),
    [data, matchweek],
  )

  // Every real team name this league has, across every real matchweek
  // of the season (not just the one currently shown) -- feeds the
  // search box's native <datalist> autocomplete.
  const teamNames = useMemo(() => {
    if (!data) return []
    const names = new Set<string>()
    for (const m of data.data) {
      names.add(m.home_team)
      names.add(m.away_team)
    }
    return [...names].sort()
  }, [data])

  // Searches every real matchweek this league has, not just the one
  // currently shown -- if the team has more than one real match this
  // season (every soccer team plays dozens), prefers the nearest real
  // UPCOMING one (status != "completed"), same "show what's live and
  // ahead, not already-played" preference defaultMatchweek above
  // already uses; falls back to the most recent real completed match
  // if the team has no upcoming fixture left.
  function runSearch() {
    const q = searchText.trim().toLowerCase()
    setSearchError(null)
    if (!data || !q) return
    const found = data.data.filter(
      (m) => m.home_team.toLowerCase().includes(q) || m.away_team.toLowerCase().includes(q),
    )
    if (found.length === 0) {
      setSearchError(`No team matching "${searchText.trim()}" found in ${leagueId.toUpperCase()}.`)
      setHighlightMatchId(null)
      return
    }
    const upcoming = found.filter((m) => m.status === 'scheduled').sort((a, b) => a.kickoff_utc.localeCompare(b.kickoff_utc))
    const target = upcoming[0] ?? [...found].sort((a, b) => b.kickoff_utc.localeCompare(a.kickoff_utc))[0]
    setPickedMatchweek(target.matchweek)
    setHighlightMatchId(target.match_id)
    // The ring/auto-scroll is a one-shot "you asked, here it is" cue,
    // not a permanent marker -- fades after the row has had time to
    // scroll into view and the user has seen it.
    window.setTimeout(() => setHighlightMatchId(null), 4000)
  }

  if (loading || error || !data) return <PageState loading={loading} error={error} />

  return (
    <div className="mx-auto max-w-6xl space-y-4 px-4 py-6">
      <div className="flex flex-wrap items-center gap-3">
        <div className="flex items-center gap-2">
          <label htmlFor="mw" className="text-[11px] uppercase tracking-wider text-[var(--color-text-faint)]">
            Matchweek
          </label>
          <select
            id="mw"
            value={matchweek}
            onChange={(e) => {
              setPickedMatchweek(Number(e.target.value))
              setHighlightMatchId(null)
            }}
            className="tnum border border-[var(--color-border)] bg-[var(--color-panel)] px-2 py-1 text-[12px]"
          >
            {matchweeks.map((mw) => (
              <option key={mw} value={mw}>
                MW {mw}
              </option>
            ))}
          </select>
        </div>
        {/* Searches every real matchweek this league has, not just the
            one currently shown -- jumps the matchweek selector above
            to wherever the team's own real match actually is. */}
        <form
          onSubmit={(e) => {
            e.preventDefault()
            runSearch()
          }}
          className="flex items-center gap-2"
        >
          <label htmlFor="team-search" className="text-[11px] uppercase tracking-wider text-[var(--color-text-faint)]">
            Find team
          </label>
          <input
            id="team-search"
            type="text"
            list={`team-search-list-${leagueId}`}
            value={searchText}
            onChange={(e) => setSearchText(e.target.value)}
            placeholder="e.g. Arsenal"
            className="border border-[var(--color-border)] bg-[var(--color-panel)] px-2 py-1 text-[12px] text-[var(--color-text)] placeholder:text-[var(--color-text-faint)]"
          />
          <datalist id={`team-search-list-${leagueId}`}>
            {teamNames.map((name) => (
              <option key={name} value={name} />
            ))}
          </datalist>
          <button
            type="submit"
            className="rounded-sm border border-[var(--color-border)] bg-[var(--color-panel)] px-2.5 py-1 text-[12px] text-[var(--color-accent)] hover:bg-[var(--color-border)]"
          >
            Search
          </button>
        </form>
        {searchError && <span className="text-[11px] text-[#e05252]">{searchError}</span>}
      </div>
      <div className="border border-[var(--color-border)]">
        {matches.map((m) => (
          <MatchRow
            key={m.match_id}
            match={m}
            margin={marginByMatch.get(m.match_id)}
            highlighted={m.match_id === highlightMatchId}
            meta={metaByMatch.get(m.match_id)}
          />
        ))}
      </div>
    </div>
  )
}
