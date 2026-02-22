import { Logo } from './Logo'

export function LaunchPage({ onEnter }: { onEnter: () => void }) {
  return (
    <div className="launch-page" onClick={onEnter} onKeyDown={(e) => e.key === 'Enter' && onEnter()} role="button" tabIndex={0} aria-label="Enter FitLife">
      <div className="launch-page-inner">
        <Logo className="launch-logo" showText={true} />
        <p className="launch-tagline">Your health at a glance</p>
        <p className="launch-enter">Tap to enter</p>
      </div>
    </div>
  )
}
