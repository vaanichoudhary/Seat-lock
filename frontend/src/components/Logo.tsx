import { useId } from 'react'

// The Seat Lock logo: a cinema seat whose backrest has a keyhole = "your seat, locked".
// Drawn as SVG (shapes, not a picture file), so it stays sharp at any size.
export function LogoMark({ size = 34 }: { size?: number }) {
  const id = useId() // unique gradient id, in case the logo appears twice on a page
  return (
    <svg width={size} height={size} viewBox="0 0 48 48" aria-hidden="true">
      <defs>
        <linearGradient id={id} x1="0" y1="0" x2="1" y2="1">
          <stop offset="0" stopColor="#a855f7" />
          <stop offset="1" stopColor="#ec4899" />
        </linearGradient>
      </defs>
      <rect width="48" height="48" rx="13" fill={`url(#${id})`} />
      {/* backrest */}
      <rect x="13" y="9" width="22" height="20" rx="6" fill="#fff" />
      {/* keyhole */}
      <circle cx="24" cy="17" r="3.2" fill={`url(#${id})`} />
      <path d="M22.4 18.5h3.2l1 5.5h-5.2z" fill={`url(#${id})`} />
      {/* armrests + cushion */}
      <rect x="9" y="22" width="5" height="12" rx="2.5" fill="#fff" />
      <rect x="34" y="22" width="5" height="12" rx="2.5" fill="#fff" />
      <rect x="12" y="29" width="24" height="6" rx="3" fill="#fff" />
      {/* legs */}
      <rect x="15" y="35" width="3.5" height="5" rx="1.5" fill="#fff" />
      <rect x="29.5" y="35" width="3.5" height="5" rx="1.5" fill="#fff" />
    </svg>
  )
}

export function Logo() {
  return (
    <span className="logo">
      <LogoMark />
      <span className="logo-word">Seat<b>Lock</b></span>
    </span>
  )
}
