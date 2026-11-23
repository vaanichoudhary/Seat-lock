import { useCallback, useEffect, useState } from 'react'
import { Link, useParams } from 'react-router'
import { api, type Booking, type EventT, type GatewayResult, type Payment } from '../api'
import { Countdown } from '../components/Countdown'
import { Poster } from '../components/Poster'
import { formatDate, formatMoney, formatShortDate } from '../format'

// One idempotency key per booking, kept for this browser tab. If the page reloads or
// "Pay" is clicked twice, the same key is sent again, so the backend replays the first
// answer instead of charging twice.
function idempotencyKeyFor(bookingId: number): string {
  const storageKey = `seatlock.pay-key.${bookingId}`
  let key = sessionStorage.getItem(storageKey)
  if (!key) {
    key = crypto.randomUUID()
    sessionStorage.setItem(storageKey, key)
  }
  return key
}

const STATUS_TEXT: Record<Booking['status'], string> = {
  pending: 'Awaiting payment',
  confirmed: 'Confirmed',
  failed: 'Payment failed',
  expired: 'Expired',
  cancelled: 'Cancelled',
}

export function BookingPage() {
  const bookingId = Number(useParams().bookingId)
  const [booking, setBooking] = useState<Booking | null>(null)
  const [event, setEvent] = useState<EventT | null>(null)
  const [payment, setPayment] = useState<Payment | null>(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  const load = useCallback(async () => {
    setBooking(await api<Booking>(`/bookings/${bookingId}`))
  }, [bookingId])

  useEffect(() => {
    api<Booking>(`/bookings/${bookingId}`).then(setBooking).catch((e) => setError(e.message))
  }, [bookingId])

  // the booking only has event_id, so fetch the event for its name and poster
  const eventId = booking?.event_id
  useEffect(() => {
    if (eventId) api<EventT>(`/events/${eventId}`).then(setEvent).catch(() => {})
  }, [eventId])

  async function act(action: () => Promise<void>) {
    setBusy(true)
    setError('')
    try {
      await action()
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Something went wrong')
    } finally {
      setBusy(false)
    }
  }

  // step 1: create the payment (with a real gateway, we'd now redirect to its page)
  const startPayment = () => act(async () => {
    const p = await api<Payment>(`/bookings/${bookingId}/pay`, {
      method: 'POST',
      headers: { 'Idempotency-Key': idempotencyKeyFor(bookingId) },
    })
    setPayment(p)
  })

  // step 2 (dev only): pretend to be the gateway finishing the payment
  const finishPayment = (outcome: 'succeeded' | 'failed') => act(async () => {
    await api<GatewayResult>(`/payments/mock/${payment!.gateway_ref}/complete`, {
      method: 'POST',
      body: { status: outcome },
    })
    setPayment(null)
    await load()
  })

  const cancel = () => act(async () => {
    setBooking(await api<Booking>(`/bookings/${bookingId}/cancel`, { method: 'POST' }))
  })

  if (!booking) return error ? <p className="error">{error}</p> : <div className="ticket skeleton" style={{ height: 420 }} />

  const isPending = booking.status === 'pending'
  return (
    <div className="booking-wrap">
      <Link to={`/events/${booking.event_id}`} className="back-link">← Back to event</Link>

      <article className={`ticket ${booking.status}`}>
        <div className="ticket-top">
          {event && <Poster event={event} size="thumb" />}
          <div className="ticket-head">
            <span className={`status-pill ${booking.status}`}>{STATUS_TEXT[booking.status]}</span>
            <h1>{event?.name ?? 'Your booking'}</h1>
            {event && <p className="muted">{formatShortDate(event.starts_at)}</p>}
          </div>
        </div>

        <div className="ticket-grid">
          <div><span className="label">Booking ID</span><b>#{booking.id}</b></div>
          <div><span className="label">Seats</span><b>{booking.seats.map((s) => s.seat_number).join(', ')}</b></div>
          <div><span className="label">Tickets</span><b>{booking.seats.length}</b></div>
          <div><span className="label">Booked</span><b>{formatDate(booking.created_at)}</b></div>
        </div>

        <div className="perforation" />

        <table className="lines">
          <tbody>
            {booking.seats.map((s) => (
              <tr key={s.seat_id}><td>Seat {s.seat_number}</td><td>{formatMoney(s.price)}</td></tr>
            ))}
            <tr className="total"><td>Total</td><td>{formatMoney(booking.total_amount)}</td></tr>
          </tbody>
        </table>

        {booking.status === 'confirmed' && (
          <div className="confirmed-box">
            <span className="big-check">✓</span>
            <div>
              <b>You're going!</b>
              <p className="muted">Show booking #{booking.id} at the entry gate.</p>
            </div>
          </div>
        )}

        {isPending && (
          <>
            <div className="timer-box">
              Pay within <Countdown until={booking.expires_at} onExpire={load} /> or your seats are released.
            </div>

            {!payment ? (
              <div className="actions">
                <button className="primary big grow" onClick={startPayment} disabled={busy}>
                  {busy ? 'Starting payment…' : `Pay ${formatMoney(booking.total_amount)}`}
                </button>
                <button className="ghost" onClick={cancel} disabled={busy}>Cancel</button>
              </div>
            ) : (
              <div className="gateway">
                <div className="gateway-head">
                  <b>Mock payment gateway</b>
                  <span className="tag">DEV ONLY</span>
                </div>
                <p className="muted">A real site would now open the bank's page. Pick what happens:</p>
                <div className="actions">
                  <button className="success-btn grow" onClick={() => finishPayment('succeeded')} disabled={busy}>
                    ✓ Payment succeeds
                  </button>
                  <button className="danger grow" onClick={() => finishPayment('failed')} disabled={busy}>
                    ✕ Payment fails
                  </button>
                </div>
              </div>
            )}
          </>
        )}

        {booking.status === 'failed' && (
          <p className="notice">Your seats were released. <Link to={`/events/${booking.event_id}`}>Pick seats again</Link>.</p>
        )}
        {booking.status === 'expired' && (
          <p className="notice">Time ran out and the seats were released. <Link to={`/events/${booking.event_id}`}>Try again</Link>.</p>
        )}
        {error && <p className="error">{error}</p>}
      </article>
    </div>
  )
}
