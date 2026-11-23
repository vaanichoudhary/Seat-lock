import { useCallback, useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router'
import { api, ApiError, type Booking, type EventT, type MyHold, type Seat } from '../api'
import { useAuth } from '../auth/AuthContext'
import { Countdown } from '../components/Countdown'
import { Poster } from '../components/Poster'
import { formatDate, formatMoney, formatShortDate, splitSeatNumber } from '../format'
import { useNow } from '../useNow'

const MAX_SEATS = 10
const POLL_MS = 5000

export function EventPage() {
  const eventId = Number(useParams().eventId)
  const { user } = useAuth()
  const navigate = useNavigate()

  const [event, setEvent] = useState<EventT | null>(null)
  const [seats, setSeats] = useState<Seat[]>([])
  const [myHold, setMyHold] = useState<MyHold>({ seat_ids: [], held_until: null })
  const [pending, setPending] = useState<Booking | null>(null) // my unpaid booking for this event
  const [selected, setSelected] = useState<Set<number>>(new Set()) // clicked, not held yet
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  const now = useNow(POLL_MS)

  // read everything that can change: the seat map, my hold, my pending booking
  const load = useCallback(async () => {
    const [seatList, hold, bookings] = await Promise.all([
      api<Seat[]>(`/events/${eventId}/seats`),
      user ? api<MyHold>(`/events/${eventId}/hold`) : { seat_ids: [], held_until: null },
      user ? api<Booking[]>('/bookings/me') : [],
    ])
    const pendingBooking = bookings.find((b) => b.event_id === eventId && b.status === 'pending'
      && new Date(b.expires_at).getTime() > Date.now()) ?? null
    return { seatList, hold, pendingBooking }
  }, [eventId, user])

  // put freshly loaded data into state (called when the data ARRIVES, not during render)
  const show = useCallback((data: Awaited<ReturnType<typeof load>>) => {
    setSeats(data.seatList)
    setMyHold(data.hold)
    setPending(data.pendingBooking)
  }, [])

  const refresh = useCallback(() => load().then(show).catch(() => {}), [load, show])

  useEffect(() => {
    api<EventT>(`/events/${eventId}`).then(setEvent).catch((e) => setError(e.message))
  }, [eventId])

  // load now, then again every 5 seconds, so other people's holds show up
  useEffect(() => {
    load().then(show).catch((e) => setError(e.message))
    const timer = setInterval(refresh, POLL_MS)
    return () => clearInterval(timer)
  }, [load, show, refresh])

  if (error) return <p className="error">{error}</p>
  if (!event) return <p className="muted">Loading…</p>

  const saleOpen = new Date(event.sale_opens_at).getTime() <= now
  const started = new Date(event.starts_at).getTime() <= now
  const canBuy = saleOpen && !started && !!user && !pending
  const mine = new Set([...myHold.seat_ids, ...(pending?.seats.map((s) => s.seat_id) ?? [])])

  function toggle(seat: Seat) {
    setMessage('')
    setSelected((prev) => {
      const next = new Set(prev)
      if (next.has(seat.id)) next.delete(seat.id)
      else if (next.size + myHold.seat_ids.length < MAX_SEATS) next.add(seat.id)
      else setMessage(`You can hold at most ${MAX_SEATS} seats.`)
      return next
    })
  }

  // run a backend action with a "busy" flag and readable errors
  async function act(action: () => Promise<void>) {
    setBusy(true)
    setMessage('')
    try {
      await action()
    } catch (e) {
      setMessage(e instanceof Error ? e.message : 'Something went wrong')
    } finally {
      setBusy(false)
      refresh().catch(() => {})
    }
  }

  const holdSelected = () => act(async () => {
    try {
      await api(`/events/${eventId}/hold`, { method: 'POST', body: { seat_ids: [...selected] } })
      setSelected(new Set())
    } catch (e) {
      // 409: someone was faster. Say which seats, and unselect them.
      const taken = (e instanceof ApiError && e.status === 409
        && (e.detail as { unavailable_seat_ids?: number[] })?.unavailable_seat_ids) || null
      if (!taken) throw e
      const names = seats.filter((s) => taken.includes(s.id)).map((s) => s.seat_number)
      setSelected((prev) => new Set([...prev].filter((id) => !taken.includes(id))))
      throw new Error(
        `Sorry, ${names.join(', ')} ${names.length === 1 ? 'was' : 'were'} just taken. Nothing was held, please try again.`,
        { cause: e },
      )
    }
  })

  const release = () => act(async () => {
    await api(`/events/${eventId}/hold`, { method: 'DELETE' })
  })

  const checkout = () => act(async () => {
    const booking = await api<Booking>('/bookings', { method: 'POST', body: { event_id: eventId } })
    navigate(`/bookings/${booking.id}`)
  })

  // group seats into rows: { A: [A1, A2...], B: [...] }
  const rows = new Map<string, Seat[]>()
  for (const seat of [...seats].sort((a, b) => a.id - b.id)) {
    const { row } = splitSeatNumber(seat.seat_number)
    rows.set(row, [...(rows.get(row) ?? []), seat])
  }

  function seatClass(seat: Seat): string {
    if (mine.has(seat.id)) return 'mine'
    if (selected.has(seat.id)) return 'selected'
    return seat.status // available / held / booked
  }

  const heldCount = myHold.seat_ids.length
  const selectedNames = seats.filter((s) => selected.has(s.id)).map((s) => s.seat_number)
  const heldNames = seats.filter((s) => myHold.seat_ids.includes(s.id)).map((s) => s.seat_number)
  const price = Number(event.ticket_price)
  const availableCount = seats.filter((s) => s.status === 'available').length

  return (
    <>
      <section className="event-banner">
        <div className="event-banner-bg"><Poster event={event} size="hero" /></div>
        <div className="event-banner-inner">
          <Poster event={event} size="thumb" />
          <div className="event-banner-info">
            <Link to="/" className="back-link">← All events</Link>
            <h1>{event.name}</h1>
            {event.description && <p className="hero-desc">{event.description}</p>}
            <div className="meta-row">
              <span className="meta">📅 {formatShortDate(event.starts_at)}</span>
              <span className="meta">🎫 {formatMoney(event.ticket_price)} per seat</span>
              {seats.length > 0 && <span className="meta">💺 {availableCount} of {seats.length} left</span>}
            </div>
          </div>
        </div>
      </section>

      {!saleOpen && <p className="notice">Ticket sales open {formatDate(event.sale_opens_at)}.</p>}
      {started && <p className="notice">This event has already started.</p>}
      {saleOpen && !started && !user && (
        <p className="notice"><Link to={`/login?next=/events/${eventId}`}>Log in</Link> to pick your seats.</p>
      )}
      {pending && (
        <p className="notice">
          You have an unpaid booking for this event (<Countdown until={pending.expires_at} onExpire={refresh} /> left).{' '}
          <Link to={`/bookings/${pending.id}`}>Continue to payment →</Link>
        </p>
      )}

      <section className="seat-card">
        <div className="seat-card-head">
          <h2 className="section-title">Choose your seats</h2>
          <span className="muted">Max {MAX_SEATS} per booking</span>
        </div>

        {seats.length === 0 ? (
          <p className="muted center">The organizer hasn't added seats yet.</p>
        ) : (
          <div className="seat-map">
            <div className="screen"><span>STAGE THIS WAY</span></div>
            {[...rows].map(([row, rowSeats]) => (
              <div key={row} className="seat-row">
                <span className="row-label">{row}</span>
                {rowSeats.map((seat) => {
                  const cls = seatClass(seat)
                  const clickable = canBuy && (cls === 'available' || cls === 'selected')
                  return (
                    <button key={seat.id} className={`seat ${cls}`} disabled={!clickable || busy}
                            onClick={() => toggle(seat)} title={`${seat.seat_number}: ${cls}`}>
                      {splitSeatNumber(seat.seat_number).number}
                    </button>
                  )
                })}
                <span className="row-label">{row}</span>
              </div>
            ))}
          </div>
        )}

        <div className="legend">
          <span><i className="seat available" /> Available</span>
          <span><i className="seat selected" /> Selected</span>
          <span><i className="seat mine" /> Held by you</span>
          <span><i className="seat held" /> Held by others</span>
          <span><i className="seat booked" /> Sold</span>
        </div>
      </section>

      {message && <p className="error center">{message}</p>}

      {/* sticky bar at the bottom of the screen, like every ticketing app */}
      {canBuy && (selected.size > 0 || heldCount > 0) && (
        <div className="checkout-bar">
          <div className="checkout-bar-inner">
            {heldCount > 0 && myHold.held_until ? (
              <>
                <div>
                  <div className="bar-title">{heldNames.join(', ')} held for you</div>
                  <div className="muted">
                    Complete checkout in <Countdown until={myHold.held_until} onExpire={refresh} />
                  </div>
                </div>
                <div className="bar-actions">
                  <button className="ghost" onClick={release} disabled={busy}>Release</button>
                  {selected.size > 0 && (
                    <button className="ghost" onClick={holdSelected} disabled={busy}>+ Lock {selected.size} more</button>
                  )}
                  <button className="primary big" onClick={checkout} disabled={busy}>
                    Checkout · {formatMoney(price * heldCount)}
                  </button>
                </div>
              </>
            ) : (
              <>
                <div>
                  <div className="bar-title">{selected.size} seat{selected.size > 1 ? 's' : ''} · {selectedNames.join(', ')}</div>
                  <div className="muted">We'll lock them for you for a few minutes</div>
                </div>
                <div className="bar-actions">
                  <button className="primary big" onClick={holdSelected} disabled={busy}>
                    {busy ? 'Locking…' : `Lock seats · ${formatMoney(price * selected.size)}`}
                  </button>
                </div>
              </>
            )}
          </div>
        </div>
      )}
    </>
  )
}
