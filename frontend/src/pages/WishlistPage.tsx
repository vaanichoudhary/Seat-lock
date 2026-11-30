import { useEffect, useState } from 'react'
import { Link } from 'react-router'
import { api, type EventT } from '../api'
import { EventCard } from '../components/EventCard'
import { useNow } from '../useNow'
import { useWishlist } from '../wishlist/WishlistContext'

export function WishlistPage() {
  const [events, setEvents] = useState<EventT[] | null>(null)
  const [error, setError] = useState('')
  const { has } = useWishlist()
  const now = useNow(30_000)

  useEffect(() => {
    api<EventT[]>('/wishlist').then(setEvents).catch((e) => setError(e.message))
  }, [])

  if (error) return <p className="error">{error}</p>
  if (!events) return <div className="poster-grid">{[1, 2, 3, 4].map((i) => <div key={i} className="skeleton skeleton-card" />)}</div>

  // un-hearting a card removes it from this page straight away
  const saved = events.filter((ev) => has(ev.id))

  return (
    <>
      <h1 className="page-title">Your wishlist</h1>
      <p className="muted page-sub">Events you've saved. Book before they sell out.</p>
      {saved.length === 0 ? (
        <div className="empty">
          <span className="empty-icon">💜</span>
          <h2>Your wishlist is empty</h2>
          <p>Tap the heart on any event to save it here.</p>
          <Link to="/" className="btn primary">Explore events</Link>
        </div>
      ) : (
        <div className="poster-grid">
          {saved.map((ev) => <EventCard key={ev.id} event={ev} now={now} />)}
        </div>
      )}
    </>
  )
}
