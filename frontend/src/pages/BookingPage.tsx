import { useCallback, useEffect, useState } from 'react'
import { Link, useParams } from 'react-router'
import { api, type Booking, type EventT, type GatewayResult, type Payment } from '../api'
import { Countdown } from '../components/Countdown'
import { Poster } from '../components/Poster'
import { bookingRef, formatDate, formatMoney, formatShortDate } from '../format'

// One idempotency key per booking (per tab), so reloads and double clicks never charge twice.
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
  pending: 'Payment pending',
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

  // with a real gateway this would redirect to its hosted payment page
  const startPayment = () => act(async () => {
    const p = await api<Payment>(`/bookings/${bookingId}/pay`, {
      method: 'POST',
      headers: { 'Idempotency-Key': idempotencyKeyFor(bookingId) },
    })
    setPayment(p)
  })

  // demo only: act as the gateway completing the payment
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
          <div><span className="label">Booking ID</span><b>{bookingRef(booking.id)}</b></div>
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
            <tr className="total"><td>Total amount</td><td>{formatMoney(booking.total_amount)}</td></tr>
          </tbody>
        </table>

        {booking.status === 'confirmed' && (
          <div className="confirmed-box">
            <span className="big-check">✓</span>
            <div>
              <b>Booking confirmed</b>
              <p className="muted">
                Your tickets have been sent to your email. Show booking ID {bookingRef(booking.id)} at the venue entrance.
              </p>
            </div>
          </div>
        )}

        {isPending && (
          <>
            <div className="timer-box">
              Complete payment within <Countdown until={booking.expires_at} onExpire={load} /> to confirm your seats.
            </div>

            {!payment ? (
              <div className="actions">
                <button className="primary big grow" onClick={startPayment} disabled={busy}>
                  {busy ? 'Please wait…' : `Proceed to pay ${formatMoney(booking.total_amount)}`}
                </button>
                <button className="ghost" onClick={cancel} disabled={busy}>Cancel booking</button>
              </div>
            ) : (
              <div className="gateway">
                <div className="gateway-head">
                  <b>Secure checkout</b>
                  <span className="status-pill">Demo mode</span>
                </div>
                <p className="muted">This is a demo checkout. No real money will be charged.</p>
                <div className="actions">
                  <button className="primary big grow" onClick={() => finishPayment('succeeded')} disabled={busy}>
                    {busy ? 'Processing…' : `Pay ${formatMoney(booking.total_amount)}`}
                  </button>
                </div>
                <button className="text-btn" onClick={() => finishPayment('failed')} disabled={busy}>
                  Simulate a declined payment
                </button>
              </div>
            )}
          </>
        )}

        {booking.status === 'failed' && (
          <p className="notice">
            Your payment was unsuccessful and no money was charged. The seats have been released.{' '}
            <Link to={`/events/${booking.event_id}`}>Choose seats again</Link>
          </p>
        )}
        {booking.status === 'expired' && (
          <p className="notice">
            This booking expired because payment wasn't completed in time.{' '}
            <Link to={`/events/${booking.event_id}`}>Book again</Link>
          </p>
        )}
        {booking.status === 'cancelled' && (
          <p className="notice">
            This booking was cancelled. <Link to={`/events/${booking.event_id}`}>Book again</Link>
          </p>
        )}
        {error && <p className="error">{error}</p>}
      </article>
    </div>
  )
}
