export function formatDate(iso: string): string {
  return new Date(iso).toLocaleString(undefined, { dateStyle: 'medium', timeStyle: 'short' })
}

// "Sat, 20 Dec · 7:00 pm"
export function formatShortDate(iso: string): string {
  const d = new Date(iso)
  const day = d.toLocaleDateString('en-IN', { weekday: 'short', day: 'numeric', month: 'short' })
  const time = d.toLocaleTimeString('en-IN', { hour: 'numeric', minute: '2-digit' })
  return `${day} · ${time}`
}

// { day: "20", month: "DEC" }
export function dateChip(iso: string): { day: string; month: string } {
  const d = new Date(iso)
  return { day: String(d.getDate()), month: d.toLocaleDateString('en-IN', { month: 'short' }).toUpperCase() }
}

export function formatMoney(amount: string | number): string {
  return `₹${Number(amount).toLocaleString('en-IN', { minimumFractionDigits: 0, maximumFractionDigits: 2 })}`
}

// "B12" -> { row: "B", number: 12 }
export function splitSeatNumber(seatNumber: string): { row: string; number: number } {
  const match = /^([A-Z]+)(\d+)$/.exec(seatNumber)
  return match ? { row: match[1], number: Number(match[2]) } : { row: '?', number: 0 }
}

// the booking code customers see (same as in emails): 12 -> "SL000012"
export function bookingRef(id: number): string {
  return `SL${String(id).padStart(6, '0')}`
}
