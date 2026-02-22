import { useEffect } from 'react'

export function getMetricId(name: string): string {
  return 'metric-' + name.toLowerCase().replace(/\s+/g, '-').replace(/[()]/g, '')
}

export const METRICS = [
  {
    name: 'Age',
    short: 'Age',
    detail: 'Your age in years. Risk for heart disease and diabetes changes with age; recommendations for calories and activity are adjusted by age group.',
  },
  {
    name: 'Sex',
    short: 'Sex',
    detail: 'Biological sex (Male/Female). Some risk factors and healthy ranges differ by sex.',
  },
  {
    name: 'BMI',
    short: 'Body mass index',
    detail: 'Weight relative to height (kg/m²). Under 18.5 is underweight, 18.5–24.9 is normal, 25–29.9 is overweight, 30+ is obese. We use it to tailor calorie and activity advice.',
  },
  {
    name: 'Systolic BP',
    short: 'Systolic blood pressure (mmHg)',
    detail: 'The top number when your blood pressure is taken. Normal is under 120; 120–129 is elevated; 130+ is high. High values increase heart risk and we recommend lower sodium.',
  },
  {
    name: 'Diastolic BP',
    short: 'Diastolic blood pressure (mmHg)',
    detail: 'The bottom number. Normal is under 80; 80–84 is elevated; 85+ is high. Used together with systolic BP to assess cardiovascular risk.',
  },
  {
    name: 'Hypertension',
    short: 'Hypertension (diagnosed)',
    detail: 'Whether a doctor has told you that you have high blood pressure. This affects both risk and nutrition advice (e.g. stricter sodium limits).',
  },
  {
    name: 'Cholesterol',
    short: 'Cholesterol (fasting)',
    detail: 'Normal, above normal, or well above normal—based on your last blood test. High cholesterol increases heart risk; we suggest more fiber and heart-friendly fats.',
  },
  {
    name: 'Glucose (fasting)',
    short: 'Fasting blood glucose category',
    detail: 'Whether your fasting glucose is normal, above normal, or high. Used with HbA1c and blood glucose to assess diabetes risk and carb/spread advice.',
  },
  {
    name: 'Smoking',
    short: 'Smoking',
    detail: 'Whether you currently smoke. Smoking raises heart and circulation risk; we may suggest extra focus on fruits and vegetables and quitting support.',
  },
  {
    name: 'Heart disease',
    short: 'Heart disease (diagnosed)',
    detail: 'Whether a doctor has diagnosed you with heart disease (e.g. coronary artery disease, prior heart attack). Activity advice is tailored to stay safe (e.g. doctor-cleared exercise).',
  },
  {
    name: 'HbA1c',
    short: 'HbA1c (%)',
    detail: 'A blood test that reflects average blood sugar over the past 2–3 months. Under 5.7% is normal; 5.7–6.4% is prediabetes; 6.5%+ may indicate diabetes. Optional if you don’t have a recent result.',
  },
  {
    name: 'Blood glucose',
    short: 'Blood glucose (mg/dL)',
    detail: 'Your fasting blood sugar in milligrams per deciliter. Under 100 is normal; 100–125 is prediabetes range; 126+ may indicate diabetes. Optional if unknown.',
  },
]

export function MetricsExplainer({ onBack, scrollToMetricId, onScrolledTo }: { onBack?: () => void; scrollToMetricId?: string | null; onScrolledTo?: () => void }) {
  useEffect(() => {
    if (!scrollToMetricId || !onScrolledTo) return
    const el = document.getElementById(scrollToMetricId)
    if (el) {
      const t = setTimeout(() => {
        el.scrollIntoView({ behavior: 'smooth', block: 'center' })
        onScrolledTo?.()
      }, 100)
      return () => clearTimeout(t)
    }
    onScrolledTo()
  }, [scrollToMetricId, onScrolledTo])

  return (
    <section className="explainer">
      <header className="app-hero app-hero-short">
        <img
          className="app-hero-image"
          src="https://images.unsplash.com/photo-1506126613408-eca07ce68773?w=1200&q=80"
          alt=""
          loading="lazy"
        />
        <div className="app-hero-overlay" />
        <div className="app-hero-text">
          <h1>What do these metrics mean?</h1>
          <p>Understand each health input we use in your assessment</p>
        </div>
      </header>
      <div className="card">
      <p className="page-intro">
        Short explanations of each input. You can find many of these on your last lab slip or from your doctor.
      </p>
      <ul className="metrics-list">
        {METRICS.map((m) => (
          <li key={m.name} id={getMetricId(m.name)}>
            <strong>{m.short}</strong>
            <p>{m.detail}</p>
          </li>
        ))}
      </ul>

      <h2>What is moderate activity? (heart rate zones)</h2>
      <p>
        <strong>Moderate intensity</strong> means you’re working at 50–70% of your maximum heart rate: you can talk in short sentences but not sing. 
        Your max heart rate is estimated as <strong>220 − your age</strong>. For example, at 45 years old, max HR is about 175 bpm; the moderate zone is about <strong>88–123 bpm</strong>. 
        Aim for <strong>at least 30 minutes per session</strong> and <strong>150 minutes per week</strong> in this zone. Use a watch or chest strap to stay in range, or use the “talk test” (able to talk but not sing).
      </p>
      <p>
        <strong>Vigorous intensity</strong> is 70–85% of max HR: a few words at a time, hard to talk. It counts double (e.g. 75 minutes per week can meet the 150‑minute goal). 
        <strong>Light activity</strong> is below the moderate zone (e.g. slow walk, stretching) and is good for recovery and movement, but doesn’t count toward the 150‑minute cardio goal.
      </p>
      </div>
      {onBack && (
        <button type="button" onClick={onBack} className="back-btn">
          ← Back to assessment
        </button>
      )}
    </section>
  )
}
