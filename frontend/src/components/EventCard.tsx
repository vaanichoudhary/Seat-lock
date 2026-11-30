import { Link } from 'react-router'
import type { EventT } from '../api'
import { dateChip, formatMoney, formatShortDate } from '../format'
import { HeartButton } from './HeartButton'
import { Poster } from './Poster'

export function EventCard({ event, now }: { event: EventT; now: number }) {
  const chip = dateChip(event.starts_at)
  const saleOpen = new Date(event.sale_opens_at).getTime() <= now
  const place = [event.venue, event.city].filter(Boolean).join(', ')

  return (
    <Link to={`/events/${event.id}`} className="event-card">
      <div className="event-card-media">
        <Poster event={event} />
        <span className="date-chip"><b>{chip.day}</b>{chip.month}</span>
        <HeartButton eventId={event.id} className="on-media" />
        {saleOpen
          ? <span className="tag live">● On sale</span>
          : <span className="tag">Opens {formatShortDate(event.sale_opens_at)}</span>}
      </div>
      <div className="event-card-body">
        <h3>{event.name}</h3>
        <p className="muted">{formatShortDate(event.starts_at)}</p>
        {place && <p className="muted card-place">{place}</p>}
        <p className="price">{formatMoney(event.ticket_price)} <span className="muted">onwards</span></p>
      </div>
    </Link>
  )
}
