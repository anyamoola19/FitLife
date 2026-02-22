import { Logo } from './Logo'

export function HomePage({ onNavigate }: { onNavigate: (tab: 'metrics' | 'log' | 'explain' | 'progress') => void }) {
  return (
    <>
      <header className="app-hero">
        <img
          className="app-hero-image"
          src="https://images.unsplash.com/photo-1544367567-0f2fcb009e0b?w=1200&q=80"
          alt=""
          loading="lazy"
        />
        <div className="app-hero-overlay" />
        <div className="app-hero-text">
          <Logo className="hero-logo" showText={true} />
          <p className="hero-tagline">Your health at a glance — risk, nutrition & activity</p>
        </div>
      </header>

      <div className="ticker-strip" aria-hidden="true">
        <div className="ticker-inner">
          <span>Health metrics</span>
          <span>Daily log</span>
          <span>Nutrition & activity</span>
          <span>Risk assessment</span>
          <span>Heart rate zones</span>
          <span>Calorie goal</span>
          <span>Health metrics</span>
          <span>Daily log</span>
          <span>Nutrition & activity</span>
          <span>Risk assessment</span>
          <span>Heart rate zones</span>
          <span>Calorie goal</span>
        </div>
      </div>

      <div className="card">
        <h2>Welcome to FitLife</h2>
        <p className="page-intro" style={{ marginBottom: 0 }}>
          FitLife helps you understand your cardiovascular disease and diabetes risk and gives you personalized nutrition and activity guidance based on your health metrics. 
          Use the menu above to get started.
        </p>
      </div>

      <div className="home-overview">
        <div className="home-card" onClick={() => onNavigate('metrics')}>
          <h3>Health metrics</h3>
          <p>Enter your age, BMI, blood pressure, and other health data to get your cardio and diabetes risk scores plus tailored nutrition and activity advice.</p>
          <span className="home-card-link">Go to Health metrics</span>
        </div>
        <div className="home-card" onClick={() => onNavigate('log')}>
          <h3>Daily food & exercise log</h3>
          <p>Track what you eat and how you move. See daily totals for calories, macros, and activity by intensity (light, moderate, vigorous).</p>
          <span className="home-card-link">Go to Daily log</span>
        </div>
        <div className="home-card" onClick={() => onNavigate('explain')}>
          <h3>What the metrics mean</h3>
          <p>Plain-language explanations of every input we use — from BMI and blood pressure to HbA1c — plus heart rate zones and moderate activity.</p>
          <span className="home-card-link">Learn about metrics</span>
        </div>
        <div className="home-card" onClick={() => onNavigate('progress')}>
          <h3>Progress</h3>
          <p>See your risk scores over time and a summary of the last 7 days of food and activity from your daily log.</p>
          <span className="home-card-link">View progress</span>
        </div>
      </div>
    </>
  )
}
