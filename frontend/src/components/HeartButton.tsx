import { useLocation as useRouterLocation, useNavigate } from 'react-router'
import { useAuth } from '../auth/AuthContext'
import { useWishlist } from '../wishlist/WishlistContext'
import { HeartIcon } from './Icons'

// The heart on event cards and event pages. Logged out? It sends you to log in first.
export function HeartButton({ eventId, className = '' }: { eventId: number; className?: string }) {
  const { user } = useAuth()
  const { has, toggle } = useWishlist()
  const navigate = useNavigate()
  const here = useRouterLocation()
  const saved = has(eventId)

  return (
    <button
      type="button"
      className={`heart-btn ${saved ? 'saved' : ''} ${className}`}
      aria-pressed={saved}
      aria-label={saved ? 'Remove from wishlist' : 'Save to wishlist'}
      title={saved ? 'Remove from wishlist' : 'Save to wishlist'}
      onClick={(e) => {
        // the heart sits inside a card link: don't open the event when it's clicked
        e.preventDefault()
        e.stopPropagation()
        if (!user) navigate(`/login?next=${encodeURIComponent(here.pathname + here.search)}`)
        else toggle(eventId)
      }}
    >
      <HeartIcon size={18} filled={saved} />
    </button>
  )
}
