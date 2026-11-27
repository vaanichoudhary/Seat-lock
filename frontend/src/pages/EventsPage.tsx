import { useEffect, useState } from 'react'
import { Link } from 'react-router'
import { api, type EventT } from '../api'
import { Poster } from '../components/Poster'
import { dateChip, formatMoney, formatShortDate } from '../format'
import { useNow } from '../useNow'

type Filter = 'all' | 'onsale' | 'soon'
const FILTERS: { key: Filter; label: string }[] = [
  { key: 'all', label: 'All events' },
  { key: 'onsale', label: '🔥 On sale now' },
  { key: 'soon', label: '⏳ Opening soon' },
]

export function EventsPage() {
  const [events, setEvents] = useState<EventT[] | null>(null)
  const [error, setError] = useState('')
  const [filter, setFilter] = useState<Filter>('all')
  const [query, setQuery] = useState('')
  const now = useNow(30_000)

  useEffect(() => {
    api<EventT[]>('/events?limit=100')
      .then(setEvents)
      .catch((e) => setError(e.message))
  }, [])

  if (error) return <p className="error">{error}</p>
  if (!events) return <SkeletonGrid />

  const withState = events
    .map((ev) => {
      const saleOpen = new Date(ev.sale_opens_at).getTime() <= now
      const started = new Date(ev.starts_at).getTime() <= now
      return { ev, saleOpen, started }
    })
    .filter(({ started }) => !started)
    .sort((a, b) => new Date(a.ev.starts_at).getTime() - new Date(b.ev.starts_at).getTime())

  const featured = withState.find((x) => x.saleOpen) ?? withState[0]
  const shown = withState.filter(({ ev, saleOpen }) => {
    if (filter === 'onsale' && !saleOpen) return false
    if (filter === 'soon' && saleOpen) return false
    return ev.name.toLowerCase().includes(query.trim().toLowerCase())
  })

  return (
    <>
      {featured && (
        <Link to={`/events/${featured.ev.id}`} className="hero">
          <Poster event={featured.ev} size="hero" />
          <div className="hero-body">
            <span className="eyebrow">{featured.saleOpen ? 'Featured · On sale' : 'Featured · Coming soon'}</span>
            <h1 className="hero-title">{featured.ev.name}</h1>
            {featured.ev.description && <p className="hero-desc">{featured.ev.description}</p>}
            <p className="hero-meta">{formatShortDate(featured.ev.starts_at)}</p>
            <span className="btn primary">
              {featured.saleOpen ? `Book from ${formatMoney(featured.ev.ticket_price)}` : 'View details'}
            </span>
          </div>
        </Link>
      )}

      <div className="section-head">
        <h2 className="section-title">Upcoming events</h2>
        <input className="search" placeholder="Search events…" value={query} onChange={(e) => setQuery(e.target.value)} />
      </div>

      <div className="chips">
        {FILTERS.map((f) => (
          <button key={f.key} className={`chip ${filter === f.key ? 'active' : ''}`} onClick={() => setFilter(f.key)}>
            {f.label}
          </button>
        ))}
      </div>

      {shown.length === 0 ? (
        <div className="empty">
          <span className="empty-icon">🎭</span>
          <p>No events match. Try another filter.</p>
        </div>
      ) : (
        <div className="poster-grid">
          {shown.map(({ ev, saleOpen }) => {
            const chip = dateChip(ev.starts_at)
            return (
              <Link key={ev.id} to={`/events/${ev.id}`} className="event-card">
                <div className="event-card-media">
                  <Poster event={ev} />
                  <span className="date-chip"><b>{chip.day}</b>{chip.month}</span>
                  {saleOpen
                    ? <span className="tag live">● Selling fast</span>
                    : <span className="tag">Opens {formatShortDate(ev.sale_opens_at)}</span>}
                </div>
                <div className="event-card-body">
                  <h3>{ev.name}</h3>
                  <p className="muted">{formatShortDate(ev.starts_at)}</p>
                  <p className="price">{formatMoney(ev.ticket_price)} <span className="muted">onwards</span></p>
                </div>
              </Link>
            )
          })}
        </div>
      )}
    </>
  )
}

function SkeletonGrid() {
  // free-tier backend can take up to a minute to wake from sleep
  const [slow, setSlow] = useState(false)
  useEffect(() => {
    const t = setTimeout(() => setSlow(true), 4000)
    return () => clearTimeout(t)
  }, [])

  return (
    <>
      {slow && (
        <p className="muted" style={{ textAlign: 'center' }}>
          ☕ Waking up the server (free hosting sleeps when idle). This can take up to a minute…
        </p>
      )}
      <div className="hero skeleton" />
      <div className="poster-grid">
        {Array.from({ length: 4 }, (_, i) => <div key={i} className="skeleton skeleton-card" />)}
      </div>
    </>
  )
}
