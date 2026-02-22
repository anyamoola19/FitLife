import { useState, useEffect } from 'react'

const ASSESSMENT_HISTORY_KEY = 'fitlife_assessment_history'
const LOG_KEY = 'fitlife_daily_log'
const CALORIE_GOAL_KEY = 'fitlife_calorie_goal'

const MAX_HISTORY = 50

export interface AssessmentHistoryEntry {
  date: string
  cardio_risk: number
  diabetes_risk: number
}

function loadAssessmentHistory(): AssessmentHistoryEntry[] {
  try {
    const raw = localStorage.getItem(ASSESSMENT_HISTORY_KEY)
    if (raw) {
      const arr = JSON.parse(raw) as AssessmentHistoryEntry[]
      if (Array.isArray(arr)) return arr.slice(-MAX_HISTORY)
    }
  } catch (_) {}
  return []
}

function getLast7Days(): string[] {
  const out: string[] = []
  for (let i = 0; i < 7; i++) {
    const d = new Date()
    d.setDate(d.getDate() - i)
    out.push(d.toISOString().slice(0, 10))
  }
  return out
}

function loadLogSummary(): { date: string; calories: number; exerciseMin: number }[] {
  try {
    const raw = localStorage.getItem(LOG_KEY)
    if (!raw) return []
    const log = JSON.parse(raw) as { food: Record<string, { calories: number }[]>; exercise: Record<string, { durationMin: number }[]> }
    const dates = getLast7Days()
    return dates.map((date) => {
      const food = log.food?.[date] ?? []
      const exercise = log.exercise?.[date] ?? []
      const calories = food.reduce((s, f) => s + (f.calories || 0), 0)
      const exerciseMin = exercise.reduce((s, e) => s + (e.durationMin || 0), 0)
      return { date, calories, exerciseMin }
    })
  } catch (_) {}
  return getLast7Days().map((date) => ({ date, calories: 0, exerciseMin: 0 }))
}

function loadCalorieGoal(): { min: number; max: number } | null {
  try {
    const raw = localStorage.getItem(CALORIE_GOAL_KEY)
    if (raw) {
      const g = JSON.parse(raw) as { min_kcal: number; max_kcal: number }
      if (typeof g.min_kcal === 'number' && typeof g.max_kcal === 'number') return { min: g.min_kcal, max: g.max_kcal }
    }
  } catch (_) {}
  return null
}

export function ProgressPage() {
  const [history, setHistory] = useState<AssessmentHistoryEntry[]>([])
  const [logSummary, setLogSummary] = useState<{ date: string; calories: number; exerciseMin: number }[]>([])
  const [calorieGoal, setCalorieGoal] = useState<{ min: number; max: number } | null>(null)

  useEffect(() => {
    setHistory(loadAssessmentHistory())
    setLogSummary(loadLogSummary())
    setCalorieGoal(loadCalorieGoal())
  }, [])

  const formatDate = (iso: string) => {
    const d = new Date(iso + 'T12:00:00')
    return d.toLocaleDateString(undefined, { weekday: 'short', month: 'short', day: 'numeric' })
  }

  // Wheel data: calories-in-range days (with data), activity min vs 150, latest cardio risk
  const daysInRange = calorieGoal
    ? logSummary.filter(
        (row) => row.calories > 0 && row.calories >= calorieGoal.min && row.calories <= calorieGoal.max
      ).length
    : 0
  const daysWithLog = logSummary.filter((row) => row.calories > 0).length
  const calorieDaysPct = daysWithLog > 0 ? Math.round((daysInRange / daysWithLog) * 100) : 0
  const totalActivityMin = logSummary.reduce((s, row) => s + row.exerciseMin, 0)
  const activityPct = Math.min(100, Math.round((totalActivityMin / 150) * 100))
  const latestCardioPct = history.length > 0 ? Math.round(history[history.length - 1].cardio_risk * 100) : 0
  const latestDiabetesPct = history.length > 0 ? Math.round(history[history.length - 1].diabetes_risk * 100) : 0

  return (
    <>
      <header className="page-banner">
        <h1>Progress</h1>
        <p>Your risk over time and last 7 days food &amp; activity summary</p>
      </header>
    <div className="progress-layout">
      <div className="progress-main">
      <div className="card">
        <h2>Risk over time</h2>
        <p className="page-intro" style={{ marginBottom: '1rem' }}>
          Your past health assessments (most recent first). Run a new assessment on Health metrics to add a point.
        </p>
        {history.length === 0 ? (
          <p className="muted">No assessments yet. Get your first result on Health metrics.</p>
        ) : (
          <ul className="progress-history">
            {[...history].reverse().map((entry, i) => (
              <li key={`${entry.date}-${i}`}>
                <span className="progress-date">{formatDate(entry.date)}</span>
                <span className="progress-risks">
                  Cardio <strong>{(entry.cardio_risk * 100).toFixed(1)}%</strong>
                  <span className="progress-sep"> · </span>
                  Diabetes <strong>{(entry.diabetes_risk * 100).toFixed(1)}%</strong>
                </span>
              </li>
            ))}
          </ul>
        )}
      </div>

      <div className="card">
        <h2>Last 7 days — food & activity</h2>
        <p className="page-intro" style={{ marginBottom: '1rem' }}>
          Daily totals from your log. Compare to your calorie goal and 150 min/week moderate activity.
        </p>
        <div className="progress-log-table-wrap">
          <table className="progress-log-table">
            <thead>
              <tr>
                <th>Date</th>
                <th>Calories</th>
                <th>Activity (min)</th>
                {calorieGoal && <th>Goal</th>}
              </tr>
            </thead>
            <tbody>
              {logSummary.map((row) => (
                <tr key={row.date}>
                  <td>{formatDate(row.date)}</td>
                  <td>{row.calories > 0 ? row.calories.toLocaleString() : '—'}</td>
                  <td>{row.exerciseMin > 0 ? row.exerciseMin : '—'}</td>
                  {calorieGoal && (
                    <td>
                      {row.calories > 0 ? (
                        row.calories >= calorieGoal.min && row.calories <= calorieGoal.max ? (
                          <span className="progress-ok">In range</span>
                        ) : row.calories < calorieGoal.min ? (
                          <span className="progress-under">Under</span>
                        ) : (
                          <span className="progress-over">Over</span>
                        )
                      ) : (
                        '—'
                      )}
                    </td>
                  )}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {calorieGoal && (
          <p className="progress-goal-note">
            Goal: {calorieGoal.min}–{calorieGoal.max} kcal/day
          </p>
        )}
      </div>
      </div>

      <aside className="progress-wheels">
        <div className="progress-wheel-card">
          <h3>Calorie goal</h3>
          <ProgressWheel value={calorieDaysPct} max={100} label="days in range" sublabel={daysWithLog ? `${daysInRange}/${daysWithLog} days` : 'Log food to see'} color="var(--green-accent)" />
        </div>
        <div className="progress-wheel-card">
          <h3>Weekly activity</h3>
          <ProgressWheel value={activityPct} max={100} label="of 150 min" sublabel={`${totalActivityMin} min`} color="var(--green-accent)" />
        </div>
        <div className="progress-wheel-card">
          <h3>Cardio risk</h3>
          <ProgressWheel value={latestCardioPct} max={100} label="latest" sublabel={history.length ? `${latestCardioPct}%` : 'Run assessment'} inverse color="#c0392b" />
        </div>
        <div className="progress-wheel-card">
          <h3>Diabetes risk</h3>
          <ProgressWheel value={latestDiabetesPct} max={100} label="latest" sublabel={history.length ? `${latestDiabetesPct}%` : 'Run assessment'} inverse color="#c0392b" />
        </div>
      </aside>
    </div>
    </>
  )
}

/** Circular progress wheel. value/max = fill; inverse = lower is better (red when high). */
function ProgressWheel({
  value,
  max,
  label,
  sublabel,
  color,
  inverse = false,
}: {
  value: number
  max: number
  label: string
  sublabel: string
  color: string
  inverse?: boolean
}) {
  const size = 120
  const stroke = 10
  const r = (size - stroke) / 2
  const circumference = 2 * Math.PI * r
  const pct = max > 0 ? Math.min(1, value / max) : 0
  const dashOffset = circumference * (1 - pct)
  const fillColor = inverse && pct >= 0.6 ? '#c0392b' : inverse && pct >= 0.3 ? '#e67e22' : color

  return (
    <div className="progress-wheel">
      <svg width={size} height={size} viewBox={`0 0 ${size} ${size}`} aria-hidden="true">
        <circle
          className="progress-wheel-bg"
          cx={size / 2}
          cy={size / 2}
          r={r}
          fill="none"
          strokeWidth={stroke}
        />
        <circle
          className="progress-wheel-fill"
          cx={size / 2}
          cy={size / 2}
          r={r}
          fill="none"
          strokeWidth={stroke}
          stroke={fillColor}
          strokeDasharray={circumference}
          strokeDashoffset={dashOffset}
          strokeLinecap="round"
          transform={`rotate(-90 ${size / 2} ${size / 2})`}
        />
      </svg>
      <div className="progress-wheel-center">
        <span className="progress-wheel-value">{value}%</span>
        <span className="progress-wheel-label">{label}</span>
        <span className="progress-wheel-sublabel">{sublabel}</span>
      </div>
    </div>
  )
}
