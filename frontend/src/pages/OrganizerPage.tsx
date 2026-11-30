import { useEffect, useState, type FormEvent } from 'react'
import { Link } from 'react-router'
import { api, type EventT } from '../api'
import { useAuth } from '../auth/AuthContext'
import { BecomeOrganizer } from '../components/BecomeOrganizer'
import { Poster } from '../components/Poster'
import { formatMoney, formatShortDate } from '../format'

// datetime-local values have no timezone; the API requires an aware datetime
const toIso = (local: string) => new Date(local).toISOString()

export function OrganizerPage() {
  const { user } = useAuth()
  return user?.role === 'user' ? <BecomeOrganizer /> : <HostDashboard />
}

function HostDashboard() {
  const { user } = useAuth()
  const [events, setEvents] = useState<EventT[]>([])
  const [form, setForm] = useState({
    name: '', description: '', venue: '', city: '', starts_at: '', sale_opens_at: '', ticket_price: '', rows: '5', seats_per_row: '10',
  })
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    api<EventT[]>('/events?limit=100')
      .then((all) => setEvents(all.filter((e) => e.organizer_id === user?.id || user?.role === 'admin')))
      .catch((e) => setError(e.message))
  }, [user, message])

  const set = (field: keyof typeof form) => (e: { target: { value: string } }) =>
    setForm({ ...form, [field]: e.target.value })

  async function submit(e: FormEvent) {
    e.preventDefault()
    setBusy(true)
    setError('')
    setMessage('')
    try {
      const event = await api<EventT>('/events', {
        method: 'POST',
        body: {
          name: form.name,
          description: form.description || null,
          venue: form.venue.trim() || null,
          city: form.city.trim() || null,
          starts_at: toIso(form.starts_at),
          sale_opens_at: toIso(form.sale_opens_at),
          ticket_price: form.ticket_price,
        },
      })
      await api(`/events/${event.id}/seats`, {
        method: 'POST',
        body: { rows: Number(form.rows), seats_per_row: Number(form.seats_per_row) },
      })
      setMessage(`Created "${event.name}" with ${Number(form.rows) * Number(form.seats_per_row)} seats.`)
      setForm({ ...form, name: '', description: '' })
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Something went wrong')
    } finally {
      setBusy(false)
    }
  }

  return (
    <>
      <h1 className="page-title">Host an event</h1>
      <div className="two-col">
        <form onSubmit={submit} className="card stack">
          <Poster event={{ id: events.length + 1, organizer_id: 0, name: form.name || 'Your event name',
                           description: null, photo_url: null, venue: null, city: null, starts_at: '', sale_opens_at: '', ticket_price: '' }} />
          <label>Event name<input value={form.name} onChange={set('name')} maxLength={100} required /></label>
          <label>Description<input value={form.description} onChange={set('description')} maxLength={255} /></label>
          <div className="inline">
            <label>Venue<input value={form.venue} onChange={set('venue')} maxLength={120} required
                                placeholder="e.g. Royal Opera Hall" /></label>
            <label>City<input value={form.city} onChange={set('city')} maxLength={60} required
                               placeholder="e.g. Mumbai" /></label>
          </div>
          <label>Ticket sales open<input type="datetime-local" value={form.sale_opens_at} onChange={set('sale_opens_at')} required /></label>
          <label>Event starts<input type="datetime-local" value={form.starts_at} onChange={set('starts_at')} required /></label>
          <label>Price per seat (₹)<input type="number" min="1" step="0.01" value={form.ticket_price} onChange={set('ticket_price')} required /></label>
          <div className="inline">
            <label>Rows (A–Z)<input type="number" min="1" max="26" value={form.rows} onChange={set('rows')} required /></label>
            <label>Seats per row<input type="number" min="1" max="100" value={form.seats_per_row} onChange={set('seats_per_row')} required /></label>
          </div>
          {error && <p className="error">{error}</p>}
          {message && <p className="success">{message}</p>}
          <button className="primary big" disabled={busy}>{busy ? 'Creating…' : 'Create event'}</button>
        </form>

        <div className="stack">
          <h2 className="section-title">Your events</h2>
          {events.length === 0 && <p className="muted">You haven't created any events yet.</p>}
          {events.map((ev) => (
            <Link key={ev.id} to={`/events/${ev.id}`} className="stub">
              <Poster event={ev} size="thumb" />
              <div className="stub-body">
                <h3>{ev.name}</h3>
                <p className="muted">{formatShortDate(ev.starts_at)}</p>
              </div>
              <div className="stub-side"><b>{formatMoney(ev.ticket_price)}</b></div>
            </Link>
          ))}
        </div>
      </div>
    </>
  )
}
