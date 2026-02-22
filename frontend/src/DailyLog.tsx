import { useState, useEffect } from 'react'

const STORAGE_KEY = 'fitlife_daily_log'
const CALORIE_GOAL_KEY = 'fitlife_calorie_goal'
const BURN_ESTIMATE_KEY = 'fitlife_burn_estimate'

export interface CalorieGoal {
  min_kcal: number
  max_kcal: number
}

export interface BurnEstimate {
  bmr_kcal: number
  tdee_kcal: number
  estimated_weight_kg: number
}

function loadCalorieGoal(): CalorieGoal | null {
  try {
    const raw = localStorage.getItem(CALORIE_GOAL_KEY)
    if (raw) {
      const parsed = JSON.parse(raw) as CalorieGoal
      if (typeof parsed.min_kcal === 'number' && typeof parsed.max_kcal === 'number') return parsed
    }
  } catch (_) {}
  return null
}

function loadBurnEstimate(): BurnEstimate | null {
  try {
    const raw = localStorage.getItem(BURN_ESTIMATE_KEY)
    if (raw) {
      const b = JSON.parse(raw) as BurnEstimate
      if (typeof b.tdee_kcal === 'number') return b
    }
  } catch (_) {}
  return null
}

/** METs × weight_kg × time_hours ≈ kcal burned (rough). */
function exerciseBurnKcal(durationMin: number, intensity: 'light' | 'moderate' | 'vigorous', weightKg: number): number {
  const met = intensity === 'light' ? 2.5 : intensity === 'moderate' ? 4 : 7
  const hours = durationMin / 60
  return Math.round(met * weightKg * hours)
}

export interface FoodEntry {
  id: string
  name: string
  calories: number
  protein?: number
  carbs?: number
  fat?: number
  sodium?: number
  fiber?: number
}

export interface ExerciseEntry {
  id: string
  name: string
  durationMin: number
  intensity: 'light' | 'moderate' | 'vigorous'
}

interface StoredLog {
  food: Record<string, FoodEntry[]>
  exercise: Record<string, ExerciseEntry[]>
}

function todayKey() {
  return new Date().toISOString().slice(0, 10)
}

function loadLog(): StoredLog {
  try {
    const raw = localStorage.getItem(STORAGE_KEY)
    if (raw) {
      const parsed = JSON.parse(raw) as StoredLog
      if (parsed.food && parsed.exercise) return parsed
    }
  } catch (_) {}
  return { food: {}, exercise: {} }
}

function saveLog(log: StoredLog) {
  localStorage.setItem(STORAGE_KEY, JSON.stringify(log))
}

export function DailyLog({ onBack, calorieGoal: calorieGoalProp, burnEstimate: burnEstimateProp }: { onBack?: () => void; calorieGoal?: CalorieGoal | null; burnEstimate?: BurnEstimate | null }) {
  const [log, setLog] = useState<StoredLog>(loadLog)
  const [calorieGoalStored, setCalorieGoalStored] = useState<CalorieGoal | null>(loadCalorieGoal)
  const [burnEstimateStored, setBurnEstimateStored] = useState<BurnEstimate | null>(loadBurnEstimate)
  const dateKey = todayKey()
  const calorieGoal = calorieGoalProp ?? calorieGoalStored
  const burnEstimate = burnEstimateProp ?? burnEstimateStored

  const foodToday = log.food[dateKey] ?? []
  const exerciseToday = log.exercise[dateKey] ?? []

  const exerciseBurnToday = burnEstimate
    ? exerciseToday.reduce((sum, e) => sum + exerciseBurnKcal(e.durationMin, e.intensity, burnEstimate.estimated_weight_kg), 0)
    : 0

  useEffect(() => {
    setCalorieGoalStored(loadCalorieGoal())
    setBurnEstimateStored(loadBurnEstimate())
  }, [])

  useEffect(() => {
    saveLog(log)
  }, [log])

  const totals = {
    calories: foodToday.reduce((s, f) => s + (f.calories || 0), 0),
    protein: foodToday.reduce((s, f) => s + (f.protein || 0), 0),
    carbs: foodToday.reduce((s, f) => s + (f.carbs || 0), 0),
    fat: foodToday.reduce((s, f) => s + (f.fat || 0), 0),
    sodium: foodToday.reduce((s, f) => s + (f.sodium || 0), 0),
    fiber: foodToday.reduce((s, f) => s + (f.fiber || 0), 0),
  }
  const activityTotals = {
    light: exerciseToday.filter((e) => e.intensity === 'light').reduce((s, e) => s + e.durationMin, 0),
    moderate: exerciseToday.filter((e) => e.intensity === 'moderate').reduce((s, e) => s + e.durationMin, 0),
    vigorous: exerciseToday.filter((e) => e.intensity === 'vigorous').reduce((s, e) => s + e.durationMin, 0),
  }

  const addFood = (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault()
    const form = e.currentTarget
    const name = (form.querySelector('[name="foodName"]') as HTMLInputElement).value.trim()
    const calories = Number((form.querySelector('[name="foodCalories"]') as HTMLInputElement).value) || 0
    if (!name) return
    const entry: FoodEntry = {
      id: crypto.randomUUID(),
      name,
      calories,
      protein: Number((form.querySelector('[name="foodProtein"]') as HTMLInputElement).value) || undefined,
      carbs: Number((form.querySelector('[name="foodCarbs"]') as HTMLInputElement).value) || undefined,
      fat: Number((form.querySelector('[name="foodFat"]') as HTMLInputElement).value) || undefined,
      sodium: Number((form.querySelector('[name="foodSodium"]') as HTMLInputElement).value) || undefined,
      fiber: Number((form.querySelector('[name="foodFiber"]') as HTMLInputElement).value) || undefined,
    }
    setLog((prev) => ({
      ...prev,
      food: {
        ...prev.food,
        [dateKey]: [...(prev.food[dateKey] ?? []), entry],
      },
    }))
    form.reset()
  }

  const addExercise = (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault()
    const form = e.currentTarget
    const name = (form.querySelector('[name="exerciseName"]') as HTMLInputElement).value.trim()
    const durationMin = Number((form.querySelector('[name="exerciseDuration"]') as HTMLInputElement).value) || 0
    const intensity = (form.querySelector('[name="exerciseIntensity"]') as HTMLSelectElement).value as 'light' | 'moderate' | 'vigorous'
    if (!name || durationMin <= 0) return
    const entry: ExerciseEntry = {
      id: crypto.randomUUID(),
      name,
      durationMin,
      intensity,
    }
    setLog((prev) => ({
      ...prev,
      exercise: {
        ...prev.exercise,
        [dateKey]: [...(prev.exercise[dateKey] ?? []), entry],
      },
    }))
    form.reset()
  }

  const removeFood = (id: string) => {
    setLog((prev) => ({
      ...prev,
      food: {
        ...prev.food,
        [dateKey]: (prev.food[dateKey] ?? []).filter((f) => f.id !== id),
      },
    }))
  }

  const removeExercise = (id: string) => {
    setLog((prev) => ({
      ...prev,
      exercise: {
        ...prev.exercise,
        [dateKey]: (prev.exercise[dateKey] ?? []).filter((e) => e.id !== id),
      },
    }))
  }

  return (
    <section className="daily-log">
      <header className="app-hero app-hero-short">
        <img
          className="app-hero-image"
          src="https://images.unsplash.com/photo-1571008887538-b36bb32f4571?w=1200&q=80"
          alt=""
          loading="lazy"
        />
        <div className="app-hero-overlay" />
        <div className="app-hero-text">
          <h1>Daily log</h1>
          <p>Food &amp; exercise — track nutrition and activity</p>
        </div>
      </header>
      <p className="page-intro">
        Log what you eat and how you move. Totals are for today. Data is stored on this device only.
      </p>

      {calorieGoal && (
        <div className="card calorie-goal-card">
          <h2>Your daily calorie goal</h2>
          <p className="calorie-goal-source">Based on your Health metrics assessment (age &amp; BMI).</p>
          <p className="calorie-goal-range">
            <strong>{calorieGoal.min_kcal}–{calorieGoal.max_kcal} kcal</strong> per day
          </p>
          <p className="calorie-goal-today">
            Today: <strong>{totals.calories.toLocaleString()} kcal</strong>
            {totals.calories < calorieGoal.min_kcal && (
              <span className="calorie-hint"> — aim for at least {calorieGoal.min_kcal} kcal</span>
            )}
            {totals.calories >= calorieGoal.min_kcal && totals.calories <= calorieGoal.max_kcal && (
              <span className="calorie-ok"> — within your goal range</span>
            )}
            {totals.calories > calorieGoal.max_kcal && (
              <span className="calorie-hint"> — above your target (max {calorieGoal.max_kcal} kcal)</span>
            )}
          </p>
        </div>
      )}

      {burnEstimate && (
        <div className="card burn-estimate-card">
          <h2>Estimated daily burn</h2>
          <p className="burn-source">Based on your Health metrics (age, sex, BMI; assumes light activity).</p>
          <p className="burn-tdee">
            <strong>~{burnEstimate.tdee_kcal.toLocaleString()} kcal</strong> per day
            <span className="burn-bmr"> (resting: ~{burnEstimate.bmr_kcal.toLocaleString()} kcal)</span>
          </p>
          {exerciseBurnToday > 0 && (
            <p className="burn-exercise">
              From exercise today: <strong>~{exerciseBurnToday} kcal</strong>
            </p>
          )}
        </div>
      )}

      <p className="log-date">Today: {new Date().toLocaleDateString(undefined, { weekday: 'long', month: 'short', day: 'numeric', year: 'numeric' })}</p>

      <div className="card log-section-card">
        <div className="section-image-wrap section-image-food" role="img" aria-hidden="true">
          <img src="https://images.unsplash.com/photo-1512621776951-a57141f2eefd?w=800&q=80" alt="" />
        </div>
      <h2>Add food</h2>
      <form className="log-form" onSubmit={addFood}>
        <div className="log-form-row">
          <input name="foodName" placeholder="Food or meal name" required />
          <input name="foodCalories" type="number" min={0} placeholder="Calories" required />
        </div>
        <div className="log-form-row optional">
          <input name="foodProtein" type="number" min={0} placeholder="Protein (g)" />
          <input name="foodCarbs" type="number" min={0} placeholder="Carbs (g)" />
          <input name="foodFat" type="number" min={0} placeholder="Fat (g)" />
          <input name="foodSodium" type="number" min={0} placeholder="Sodium (mg)" />
          <input name="foodFiber" type="number" min={0} placeholder="Fiber (g)" />
        </div>
        <button type="submit">Add food</button>
      </form>
      </div>

      <div className="card">
      <h2>Today&apos;s nutrition</h2>
      {foodToday.length === 0 ? (
        <p className="muted">No foods logged yet.</p>
      ) : (
        <>
          <ul className="log-entries">
            {foodToday.map((f) => (
              <li key={f.id}>
                <span>{f.name}</span>
                <span>{f.calories} kcal</span>
                <button type="button" className="remove-btn" onClick={() => removeFood(f.id)} aria-label="Remove">×</button>
              </li>
            ))}
          </ul>
          <div className="daily-totals">
            <strong>Totals:</strong> {totals.calories} kcal
            {totals.protein > 0 && ` · Protein ${totals.protein}g`}
            {totals.carbs > 0 && ` · Carbs ${totals.carbs}g`}
            {totals.fat > 0 && ` · Fat ${totals.fat}g`}
            {totals.sodium > 0 && ` · Sodium ${totals.sodium} mg`}
            {totals.fiber > 0 && ` · Fiber ${totals.fiber}g`}
          </div>
        </>
      )}
      </div>

      <div className="card log-section-card">
        <div className="section-image-wrap section-image-exercise" role="img" aria-hidden="true">
          <img src="https://images.unsplash.com/photo-1534438327276-14e5300c3a48?w=800&q=80" alt="" />
        </div>
      <h2>Add exercise</h2>
      <form className="log-form" onSubmit={addExercise}>
        <div className="log-form-row">
          <input name="exerciseName" placeholder="Activity (e.g. Weight lifting, brisk walk)" />
          <input name="exerciseDuration" type="number" min={1} placeholder="Minutes" required />
          <select name="exerciseIntensity">
            <option value="light">Light</option>
            <option value="moderate">Moderate</option>
            <option value="vigorous">Vigorous</option>
          </select>
        </div>
        <button type="submit">Add exercise</button>
      </form>
      </div>

      <div className="card">
      <h2>Today&apos;s activity</h2>
      {exerciseToday.length === 0 ? (
        <p className="muted">No exercises logged yet.</p>
      ) : (
        <>
          <ul className="log-entries">
            {exerciseToday.map((e) => (
              <li key={e.id}>
                <span>{e.name}</span>
                <span>{e.durationMin} min ({e.intensity})</span>
                <button type="button" className="remove-btn" onClick={() => removeExercise(e.id)} aria-label="Remove">×</button>
              </li>
            ))}
          </ul>
          <div className="daily-totals">
            <strong>Totals:</strong>
            {activityTotals.light > 0 && ` Light ${activityTotals.light} min`}
            {activityTotals.moderate > 0 && ` · Moderate ${activityTotals.moderate} min`}
            {activityTotals.vigorous > 0 && ` · Vigorous ${activityTotals.vigorous} min`}
            {activityTotals.light + activityTotals.moderate + activityTotals.vigorous === 0 && ' —'}
          </div>
        </>
      )}
      </div>

      {onBack && (
        <button type="button" className="back-btn" onClick={onBack} style={{ marginTop: '1rem' }}>
          ← Back to assessment
        </button>
      )}
    </section>
  )
}
