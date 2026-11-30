import { useEffect, useState } from 'react'
import { Link, useSearchParams } from 'react-router'
import { api, type EventT } from '../api'
import { EventCard } from '../components/EventCard'
import { HeartButton } from '../components/HeartButton'
import { Poster } from '../components/Poster'
import { formatMoney, formatShortDate } from '../format'
import { useLocation } from '../location/LocationContext'
import { useNow } from '../useNow'

type Filter = 'all' | 'onsale' | 'soon' | 'week'
const FILTERS: { key: Filter; label: string }[] = [
  { key: 'all', label: 'All' },
  { key: 'onsale', label: 'On sale now' },
  { key: 'week', label: 'This week' },
  { key: 'soon', label: 'Opening soon' },
]
const WEEK = 7 * 24 * 60 * 60 * 1000

export function EventsPage() {
  const [params, setParams] = useSearchParams()
  const q = (params.get('q') ?? '').trim()
  const { city, setCity } = useLocation()
  const [filter, setFilter] = useState<Filter>('all')
  const [error, setError] = useState('')
  const now = useNow(30_000)

  // remember WHICH search the data belongs to, so we know when it is out of date
  const key = `${q}|${city ?? ''}`
  const [data, setData] = useState<{ key: string; events: EventT[] } | null>(null)

  useEffect(() => {
    const search = new URLSearchParams({ limit: '100' })
    if (q) search.set('q', q)
    if (city) search.set('city', city)
    api<EventT[]>(`/events?${search}`)
      .then((events) => setData({ key: `${q}|${city ?? ''}`, events }))
      .catch((e) => setError(e.message))
  }, [q, city])

  if (error) return <p className="error">{error}</p>
  if (!data) return <SkeletonGrid />
  const refreshing = data.key !== key   // new search running; keep showing the old results meanwhile

  const upcoming = data.events
    .filter((ev) => new Date(ev.starts_at).getTime() > now)
    .sort((a, b) => new Date(a.starts_at).getTime() - new Date(b.starts_at).getTime())
  const isOnSale = (ev: EventT) => new Date(ev.sale_opens_at).getTime() <= now
  const shown = upcoming.filter((ev) => {
    if (filter === 'onsale') return isOnSale(ev)
    if (filter === 'soon') return !isOnSale(ev)
    if (filter === 'week') return new Date(ev.starts_at).getTime() - now < WEEK
    return true
  })
  const featured = upcoming.find(isOnSale) ?? upcoming[0]
  const where = city ? ` in ${city}` : ''

  return (
    <div className={refreshing ? 'is-refreshing' : ''}>
      {q ? (
        <div className="results-head">
          <div>
            <span className="eyebrow">Search results</span>
            <h1 className="page-title">“{q}”{where}</h1>
            <p className="muted">{upcoming.length} {upcoming.length === 1 ? 'event' : 'events'} found</p>
          </div>
          <button className="ghost" onClick={() => setParams({})}>Clear search</button>
        </div>
      ) : (
        featured && <Hero event={featured} onSale={isOnSale(featured)} />
      )}

      <div className="section-head">
        <h2 className="section-title">{q ? 'Matching events' : `Upcoming events${where}`}</h2>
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
          <h2>{city && !q ? `No upcoming events in ${city} yet` : 'No events found'}</h2>
          <p>{q ? 'Try a different search term or check the spelling.' : 'Try a different filter, or look in another city.'}</p>
          {city && <button className="primary" onClick={() => setCity(null)}>Show events in all cities</button>}
        </div>
      ) : (
        <div className="poster-grid">
          {shown.map((ev) => <EventCard key={ev.id} event={ev} now={now} />)}
        </div>
      )}
    </div>
  )
}

function Hero({ event, onSale }: { event: EventT; onSale: boolean }) {
  const place = [event.venue, event.city].filter(Boolean).join(', ')
  return (
    <Link to={`/events/${event.id}`} className="hero">
      <Poster event={event} size="hero" />
      <div className="hero-body">
        <span className="eyebrow">{onSale ? 'Featured · Tickets on sale' : 'Featured · Coming soon'}</span>
        <h1 className="hero-title">{event.name}</h1>
        {event.description && <p className="hero-desc">{event.description}</p>}
        <p className="hero-meta">
          {formatShortDate(event.starts_at)}{place && <><br /><span className="muted">{place}</span></>}
        </p>
        <div className="hero-actions">
          <span className="btn primary">{onSale ? `Book from ${formatMoney(event.ticket_price)}` : 'View details'}</span>
          <HeartButton eventId={event.id} className="large" />
        </div>
      </div>
    </Link>
  )
}

function SkeletonGrid() {
  // a hosted backend on a free plan can take a while to wake up after being idle
  const [slow, setSlow] = useState(false)
  useEffect(() => {
    const t = setTimeout(() => setSlow(true), 4000)
    return () => clearTimeout(t)
  }, [])

  return (
    <>
      {slow && <p className="muted center">Loading the latest events, this can take a few seconds…</p>}
      <div className="hero skeleton" />
      <div className="poster-grid">
        {Array.from({ length: 4 }, (_, i) => <div key={i} className="skeleton skeleton-card" />)}
      </div>
    </>
  )
}
