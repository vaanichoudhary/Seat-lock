import { useEffect, useState } from 'react'
import { Link } from 'react-router'
import { api, type Booking, type EventT } from '../api'
import { Poster } from '../components/Poster'
import { formatMoney, formatShortDate } from '../format'

const STATUS_TEXT: Record<Booking['status'], string> = {
  pending: 'Awaiting payment',
  confirmed: 'Confirmed',
  failed: 'Failed',
  expired: 'Expired',
  cancelled: 'Cancelled',
}

export function MyBookingsPage() {
  const [bookings, setBookings] = useState<Booking[] | null>(null)
  const [events, setEvents] = useState<Map<number, EventT>>(new Map())
  const [error, setError] = useState('')

  useEffect(() => {
    api<Booking[]>('/bookings/me').then(setBookings).catch((e) => setError(e.message))
    // bookings only carry event_id, so load the events once and look them up by id
    api<EventT[]>('/events?limit=100')
      .then((all) => setEvents(new Map(all.map((e) => [e.id, e]))))
      .catch(() => {})
  }, [])

  if (error) return <p className="error">{error}</p>
  if (!bookings) return <div className="stack">{[1, 2, 3].map((i) => <div key={i} className="skeleton" style={{ height: 110 }} />)}</div>

  return (
    <>
      <h1 className="page-title">Your tickets</h1>
      {bookings.length === 0 && (
        <div className="empty">
          <span className="empty-icon">🎟️</span>
          <p>No tickets yet.</p>
          <Link to="/" className="btn primary">Find an event</Link>
        </div>
      )}
      <div className="stack">
        {bookings.map((b) => {
          const ev = events.get(b.event_id)
          return (
            <Link key={b.id} to={`/bookings/${b.id}`} className={`stub ${b.status}`}>
              {ev ? <Poster event={ev} size="thumb" /> : <div className="poster poster-thumb" />}
              <div className="stub-body">
                <span className={`status-pill ${b.status}`}>{STATUS_TEXT[b.status]}</span>
                <h3>{ev?.name ?? `Event #${b.event_id}`}</h3>
                <p className="muted">
                  {ev && `${formatShortDate(ev.starts_at)} · `}Seats {b.seats.map((s) => s.seat_number).join(', ')}
                </p>
              </div>
              <div className="stub-side">
                <span className="label">#{b.id}</span>
                <b>{formatMoney(b.total_amount)}</b>
              </div>
            </Link>
          )
        })}
      </div>
    </>
  )
}
