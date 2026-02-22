interface LogoProps {
  className?: string
  showText?: boolean
}

export function Logo({ className = '', showText = true }: LogoProps) {
  return (
    <div className={`fitlife-logo ${className}`} aria-hidden="true">
      <svg
        viewBox="0 0 48 48"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        className="logo-mark"
      >
        <defs>
          <linearGradient id="leaf-gradient" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stopColor="#3db87a" />
            <stop offset="50%" stopColor="#2d9d6a" />
            <stop offset="100%" stopColor="#1e7a52" />
          </linearGradient>
          <linearGradient id="leaf-shine" x1="0%" y1="0%" x2="0%" y2="100%">
            <stop offset="0%" stopColor="rgba(255,255,255,0.35)" />
            <stop offset="60%" stopColor="rgba(255,255,255,0)" />
          </linearGradient>
        </defs>
        {/* Main leaf shape: asymmetric with stem */}
        <path
          d="M24 4C14 8 6 16 6 24c0 4 2 8 6 10 2 4 6 8 12 10 6-2 10-6 12-10 4-2 6-6 6-10 0-8-8-16-18-20z"
          fill="url(#leaf-gradient)"
        />
        {/* Center vein */}
        <path
          d="M22 8h4v32h-4z"
          fill="rgba(0,0,0,0.07)"
        />
        {/* Subtle shine overlay */}
        <path
          d="M24 4C14 8 6 16 6 24c0 4 2 8 6 10 2 4 6 8 12 10 6-2 10-6 12-10 4-2 6-6 6-10 0-8-8-16-18-20z"
          fill="url(#leaf-shine)"
        />
      </svg>
      {showText && <span className="logo-wordmark">FitLife</span>}
    </div>
  )
}
