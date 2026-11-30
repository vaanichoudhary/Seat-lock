import { useId } from 'react'

// The mark: a cinema seat whose backrest has a keyhole cut into it = "your seat, locked".
export function LogoMark({ size = 36 }: { size?: number }) {
  const id = useId() // unique gradient id per instance (the logo appears in header and footer)
  return (
    <svg width={size} height={size} viewBox="0 0 48 48" aria-hidden="true" className="logo-mark">
      <defs>
        <linearGradient id={id} x1="0" y1="0" x2="1" y2="1">
          <stop offset="0" stopColor="#8b5cf6" />
          <stop offset="1" stopColor="#ec4899" />
        </linearGradient>
      </defs>
      <rect width="48" height="48" rx="14" fill={`url(#${id})`} />
      {/* backrest */}
      <rect x="14" y="9" width="20" height="20" rx="7" fill="#fff" />
      {/* keyhole */}
      <circle cx="24" cy="17" r="3.1" fill={`url(#${id})`} />
      <path d="M22.5 19h3l.9 5.2h-4.8z" fill={`url(#${id})`} />
      {/* seat + legs */}
      <rect x="10" y="27" width="28" height="7" rx="3.5" fill="#fff" />
      <rect x="14" y="33" width="4" height="6" rx="2" fill="#fff" />
      <rect x="30" y="33" width="4" height="6" rx="2" fill="#fff" />
    </svg>
  )
}

export function Logo({ size }: { size?: number }) {
  return (
    <span className="logo">
      <LogoMark size={size} />
      <span className="logo-word">seat<span>lock</span></span>
    </span>
  )
}
