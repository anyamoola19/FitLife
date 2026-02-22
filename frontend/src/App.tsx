import { useState, useEffect } from 'react'
import { Logo } from './Logo'
import { LaunchPage } from './LaunchPage'
import { HomePage } from './HomePage'
import { MetricsExplainer, getMetricId } from './MetricsExplainer'
import { DailyLog } from './DailyLog'
import { ProgressPage } from './ProgressPage'

const API_BASE = ''
const ASSESSMENT_HISTORY_KEY = 'fitlife_assessment_history'
const MAX_HISTORY = 50

type Tab = 'home' | 'metrics' | 'log' | 'explain' | 'progress'

interface AssessRequest {
  age: number
  sex: string
  bmi: number
  systolic_bp?: number | null
  diastolic_bp?: number | null
  hypertension: number
  cholesterol_ordinal: number
  glucose_ordinal: number
  smoking: number
  heart_disease: number
  hba1c?: number | null
  blood_glucose?: number | null
}

interface ActivityHRGuidance {
  max_hr: number
  moderate_bpm_min: number
  moderate_bpm_max: number
  vigorous_bpm_min: number
  vigorous_bpm_max: number
  minutes_per_session: number
  minutes_per_week_moderate: number
}

interface CalorieGoal {
  min_kcal: number
  max_kcal: number
}

interface BurnEstimate {
  bmr_kcal: number
  tdee_kcal: number
  estimated_weight_kg: number
}

interface AssessResponse {
  cardio_risk: number
  diabetes_risk: number
  nutrition_bullets: string[]
  activity_bullets: string[]
  activity_hr_guidance?: ActivityHRGuidance | null
  calorie_goal?: CalorieGoal | null
  burn_estimate?: BurnEstimate | null
}

const defaultForm: AssessRequest = {
  age: 45,
  sex: 'M',
  bmi: 24,
  systolic_bp: 120,
  diastolic_bp: 80,
  hypertension: 0,
  cholesterol_ordinal: 0,
  glucose_ordinal: 0,
  smoking: 0,
  heart_disease: 0,
  hba1c: 5.5,
  blood_glucose: 100,
}

function App() {
  const [tab, setTab] = useState<Tab>('home')
  const [scrollToMetricId, setScrollToMetricId] = useState<string | null>(null)
  const [form, setForm] = useState<AssessRequest>(defaultForm)
  const [result, setResult] = useState<AssessResponse | null>(null)
  const [lastCalorieGoal, setLastCalorieGoal] = useState<CalorieGoal | null>(() => {
    try {
      const raw = localStorage.getItem('fitlife_calorie_goal')
      if (raw) {
        const g = JSON.parse(raw) as CalorieGoal
        if (typeof g.min_kcal === 'number' && typeof g.max_kcal === 'number') return g
      }
    } catch (_) {}
    return null
  })
  const [lastBurnEstimate, setLastBurnEstimate] = useState<BurnEstimate | null>(() => {
    try {
      const raw = localStorage.getItem('fitlife_burn_estimate')
      if (raw) {
        const b = JSON.parse(raw) as BurnEstimate
        if (typeof b.tdee_kcal === 'number') return b
      }
    } catch (_) {}
    return null
  })
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [launched, setLaunched] = useState(false)
  const [numberDisplay, setNumberDisplay] = useState<Record<string, string>>({})

  const goToMetric = (metricName: string) => {
    setTab('explain')
    setScrollToMetricId(getMetricId(metricName))
  }

  const numericKeys = ['age', 'bmi', 'systolic_bp', 'diastolic_bp', 'hba1c', 'blood_glucose'] as const
  const optionalNumericKeys = ['systolic_bp', 'diastolic_bp', 'hba1c', 'blood_glucose']

  const update = (key: keyof AssessRequest, value: string | number) => {
    let normalized: string | number = value
    if (typeof value === 'string' && value !== '') {
      const stripped = value.replace(/^0+(?=\d)/, '')
      normalized = stripped === '' ? '0' : stripped
    }
    const n = Number(normalized)
    const next = Number.isNaN(n) ? normalized : n
    setForm((prev) => ({ ...prev, [key]: next }))
    if (numericKeys.includes(key as typeof numericKeys[number])) {
      const isEmpty = typeof value === 'string' && value === ''
      const isOptionalCleared = optionalNumericKeys.includes(key) && value === 0
      const display =
        isEmpty || isOptionalCleared ? '' : typeof normalized === 'string' ? normalized : String(normalized)
      setNumberDisplay((prev) => ({ ...prev, [key]: display }))
    }
    setError(null)
    setResult(null)
  }

  const numInputValue = (key: string, formVal: number | null | undefined): string => {
    if (numberDisplay[key] !== undefined) return numberDisplay[key]
    if (formVal == null) return ''
    return String(formVal)
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setLoading(true)
    setError(null)
    setResult(null)
    try {
      const optionalNum = (v: number | string | null | undefined) => {
        if (v === '' || v == null) return null
        const n = Number(v)
        return n === 0 ? null : n
      }
      const payload = {
        ...form,
        systolic_bp: optionalNum(form.systolic_bp),
        diastolic_bp: optionalNum(form.diastolic_bp),
        hba1c: optionalNum(form.hba1c),
        blood_glucose: optionalNum(form.blood_glucose),
      }
      const res = await fetch(`${API_BASE}/assess`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      })
      const body = await res.json().catch(() => ({}))
      if (!res.ok) {
        if (res.status === 503) {
          const msg = typeof body.detail === 'string' ? body.detail : body.detail?.[0]?.msg || body.detail
          throw new Error(msg || 'API not ready. Make sure the API is running and you have run the model build (run_model_building.bat).')
        }
        if (res.status === 422 && Array.isArray(body.detail)) {
          const first = body.detail[0]
          const loc = first?.loc?.slice(1).join('.') || 'field'
          throw new Error(`Invalid input (${loc}): ${first?.msg || 'validation error'}.`)
        }
        const msg = typeof body.detail === 'string' ? body.detail : body.detail?.message || res.statusText
        throw new Error(msg || `Request failed: ${res.status}`)
      }
      setResult(body as AssessResponse)
      const data = body as AssessResponse
      if (data.calorie_goal) {
        setLastCalorieGoal(data.calorie_goal)
        try {
          localStorage.setItem('fitlife_calorie_goal', JSON.stringify(data.calorie_goal))
        } catch (_) {}
      }
      if (data.burn_estimate) {
        setLastBurnEstimate(data.burn_estimate)
        try {
          localStorage.setItem('fitlife_burn_estimate', JSON.stringify(data.burn_estimate))
        } catch (_) {}
      }
      try {
        const date = new Date().toISOString().slice(0, 10)
        const raw = localStorage.getItem(ASSESSMENT_HISTORY_KEY)
        const history = raw ? JSON.parse(raw) : []
        const next = [...history, { date, cardio_risk: data.cardio_risk, diabetes_risk: data.diabetes_risk }].slice(-MAX_HISTORY)
        localStorage.setItem(ASSESSMENT_HISTORY_KEY, JSON.stringify(next))
      } catch (_) {}
    } catch (err) {
      if (err instanceof TypeError && err.message === 'Failed to fetch') {
        setError('Cannot reach the API. Start it from the project folder with run_api.bat (or: python -m uvicorn api:app --reload).')
        return
      }
      setError(err instanceof Error ? err.message : 'Something went wrong')
    } finally {
      setLoading(false)
    }
  }

  if (!launched) {
    return <LaunchPage onEnter={() => { setLaunched(true); setTab('home') }} />
  }

  return (
    <>
      <header className="app-header">
        <div className="menu-wrapper">
          <div className="sidebar-top">
            <div className="header-brand">
              <button type="button" className="header-brand-button" onClick={() => setLaunched(false)} aria-label="Back to FitLife home">
                <Logo className="app-header-logo" showText={true} />
              </button>
            </div>
          </div>
          <nav className="nav-panel" aria-label="Main navigation">
            <button type="button" className={`nav-panel-link ${tab === 'home' ? 'active' : ''}`} onClick={() => setTab('home')}>
              Home
            </button>
            <button type="button" className={`nav-panel-link ${tab === 'metrics' ? 'active' : ''}`} onClick={() => setTab('metrics')}>
              Health metrics
            </button>
            <button type="button" className={`nav-panel-link ${tab === 'log' ? 'active' : ''}`} onClick={() => setTab('log')}>
              Daily log
            </button>
            <button type="button" className={`nav-panel-link ${tab === 'explain' ? 'active' : ''}`} onClick={() => setTab('explain')}>
              What the metrics mean
            </button>
            <button type="button" className={`nav-panel-link ${tab === 'progress' ? 'active' : ''}`} onClick={() => setTab('progress')}>
              Progress
            </button>
          </nav>
        </div>
      </header>

      <main className="main-content">
      {tab === 'home' && <HomePage onNavigate={setTab} />}

      {tab === 'metrics' && (
        <>
          <header className="page-banner">
            <h1>Health metrics</h1>
            <p>Enter your data to get risk estimates and personalized nutrition &amp; activity guidance</p>
          </header>
          <p className="page-intro">
            Enter your health info to get cardiovascular and diabetes risk estimates, plus personalized nutrition and activity guidance.
          </p>
          <div className="metrics-layout">
            {/* Results col: order 1 = right/bottom. Form col: order 0 = left/top. */}
            <div className="metrics-results-col metrics-col-right">
              {error && <p className="error">{error}</p>}
              {result ? (
                <section className="results card">
                  <h2>Your results</h2>
                  <div className="risk-row">
                    <div className="risk-item">
                      <strong>{(result.cardio_risk * 100).toFixed(1)}%</strong>
                      <span>Cardiovascular risk</span>
                    </div>
                    <div className="risk-item">
                      <strong>{(result.diabetes_risk * 100).toFixed(1)}%</strong>
                      <span>Diabetes risk</span>
                    </div>
                  </div>
                  <h2>Nutrition</h2>
                  <ul className="bullets">
                    {result.nutrition_bullets.map((b, i) => (
                      <li key={i}>{b}</li>
                    ))}
                  </ul>
                  <h2>Activity</h2>
                  <ul className="bullets">
                    {result.activity_bullets.map((b, i) => (
                      <li key={i}>{b}</li>
                    ))}
                  </ul>
                  {result.activity_hr_guidance && (
                    <div className="hr-guidance">
                      <h3>Your heart rate targets</h3>
                      <p>
                        Max HR (est.): <strong>{result.activity_hr_guidance.max_hr} bpm</strong> ·
                        Moderate zone: <strong>{result.activity_hr_guidance.moderate_bpm_min}–{result.activity_hr_guidance.moderate_bpm_max} bpm</strong> ·
                        Vigorous: <strong>{result.activity_hr_guidance.vigorous_bpm_min}–{result.activity_hr_guidance.vigorous_bpm_max} bpm</strong>
                      </p>
                      <p>
                        Aim for <strong>{result.activity_hr_guidance.minutes_per_week_moderate} minutes per week</strong> in the moderate zone (or equivalent vigorous),
                        at least <strong>{result.activity_hr_guidance.minutes_per_session} minutes per session</strong>.
                      </p>
                    </div>
                  )}
                </section>
              ) : (
                <div className="metrics-results-placeholder card">
                  <p>Your assessment results will appear here after you submit the form.</p>
                </div>
              )}
            </div>
            <div className="metrics-form-col metrics-col-left">
          <div className="card">
        <h2>Your health metrics</h2>
      <form onSubmit={handleSubmit}>
        <label>
          <button type="button" className="metric-label-link" onClick={() => goToMetric('Age')}>Age</button>
          <input
            type="text"
            inputMode="numeric"
            minLength={1}
            maxLength={3}
            value={numInputValue('age', form.age)}
            onChange={(e) => update('age', e.target.value)}
            required
          />
        </label>
        <label>
          <button type="button" className="metric-label-link" onClick={() => goToMetric('Sex')}>Sex</button>
          <select value={form.sex} onChange={(e) => update('sex', e.target.value)}>
            <option value="M">Male</option>
            <option value="F">Female</option>
          </select>
        </label>
        <label>
          <button type="button" className="metric-label-link" onClick={() => goToMetric('BMI')}>BMI</button>
          <input
            type="text"
            inputMode="decimal"
            value={numInputValue('bmi', form.bmi)}
            onChange={(e) => update('bmi', e.target.value)}
            required
          />
        </label>
        <label>
          <button type="button" className="metric-label-link" onClick={() => goToMetric('Systolic BP')}>Systolic BP (mmHg)</button>
          <input
            type="text"
            inputMode="numeric"
            value={numInputValue('systolic_bp', form.systolic_bp)}
            onChange={(e) => update('systolic_bp', e.target.value === '' ? 0 : e.target.value)}
            placeholder="e.g. 120"
          />
        </label>
        <label>
          <button type="button" className="metric-label-link" onClick={() => goToMetric('Diastolic BP')}>Diastolic BP (mmHg)</button>
          <input
            type="text"
            inputMode="numeric"
            value={numInputValue('diastolic_bp', form.diastolic_bp)}
            onChange={(e) => update('diastolic_bp', e.target.value === '' ? 0 : e.target.value)}
            placeholder="e.g. 80"
          />
        </label>
        <label>
          <button type="button" className="metric-label-link" onClick={() => goToMetric('Hypertension')}>Hypertension (diagnosed)</button>
          <select
            value={form.hypertension}
            onChange={(e) => update('hypertension', Number(e.target.value))}
          >
            <option value={0}>No</option>
            <option value={1}>Yes</option>
          </select>
        </label>
        <label>
          <button type="button" className="metric-label-link" onClick={() => goToMetric('Cholesterol')}>Cholesterol</button>
          <select
            value={form.cholesterol_ordinal}
            onChange={(e) => update('cholesterol_ordinal', Number(e.target.value))}
          >
            <option value={0}>Normal</option>
            <option value={1}>Above normal</option>
            <option value={2}>Well above normal</option>
          </select>
        </label>
        <label>
          <button type="button" className="metric-label-link" onClick={() => goToMetric('Glucose (fasting)')}>Glucose (fasting)</button>
          <select
            value={form.glucose_ordinal}
            onChange={(e) => update('glucose_ordinal', Number(e.target.value))}
          >
            <option value={0}>Normal</option>
            <option value={1}>Above normal</option>
            <option value={2}>Well above normal</option>
          </select>
        </label>
        <label>
          <button type="button" className="metric-label-link" onClick={() => goToMetric('Smoking')}>Smoking</button>
          <select value={form.smoking} onChange={(e) => update('smoking', Number(e.target.value))}>
            <option value={0}>No</option>
            <option value={1}>Yes</option>
          </select>
        </label>
        <label>
          <button type="button" className="metric-label-link" onClick={() => goToMetric('Heart disease')}>Heart disease (diagnosed)</button>
          <select
            value={form.heart_disease}
            onChange={(e) => update('heart_disease', Number(e.target.value))}
          >
            <option value={0}>No</option>
            <option value={1}>Yes</option>
          </select>
        </label>
        <label>
          <button type="button" className="metric-label-link" onClick={() => goToMetric('HbA1c')}>HbA1c (%)</button>
          <input
            type="text"
            inputMode="decimal"
            value={numInputValue('hba1c', form.hba1c)}
            onChange={(e) => update('hba1c', e.target.value === '' ? 0 : e.target.value)}
            placeholder="e.g. 5.5"
          />
        </label>
        <label>
          <button type="button" className="metric-label-link" onClick={() => goToMetric('Blood glucose')}>Blood glucose (mg/dL)</button>
          <input
            type="text"
            inputMode="numeric"
            value={numInputValue('blood_glucose', form.blood_glucose)}
            onChange={(e) => update('blood_glucose', e.target.value === '' ? 0 : e.target.value)}
            placeholder="e.g. 100"
          />
        </label>

        <button type="submit" disabled={loading}>
          {loading ? 'Assessing…' : 'Get assessment'}
        </button>
      </form>
      </div>
            </div>
          </div>
        </>
      )}

      {tab === 'log' && (
        <DailyLog
          onBack={undefined}
          calorieGoal={lastCalorieGoal ?? undefined}
          burnEstimate={lastBurnEstimate ?? undefined}
        />
      )}

      {tab === 'explain' && (
        <MetricsExplainer
          onBack={undefined}
          scrollToMetricId={scrollToMetricId}
          onScrolledTo={() => setScrollToMetricId(null)}
        />
      )}

      {tab === 'progress' && <ProgressPage />}
      </main>
    </>
  )
}

export default App
