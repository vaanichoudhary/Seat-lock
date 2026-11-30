// ---------- types (mirror the backend's Pydantic schemas) ----------
export type Role = 'user' | 'organizer' | 'admin'
export type User = { id: number; username: string; email: string; role: Role }
export type Tokens = { access_token: string; refresh_token: string }

export type EventT = {
  id: number
  organizer_id: number
  name: string
  description: string | null
  photo_url: string | null
  venue: string | null
  city: string | null
  starts_at: string
  sale_opens_at: string
  ticket_price: string
}

export type SeatStatus = 'available' | 'held' | 'booked'
export type Seat = { id: number; event_id: number; seat_number: string; status: SeatStatus }
export type MyHold = { seat_ids: number[]; held_until: string | null }

export type BookingStatus = 'pending' | 'confirmed' | 'failed' | 'expired' | 'cancelled'
export type Booking = {
  id: number
  event_id: number
  status: BookingStatus
  total_amount: string
  expires_at: string
  created_at: string
  seats: { seat_id: number; seat_number: string; price: string }[]
}
export type Payment = { id: number; booking_id: number; amount: string; status: string; gateway_ref: string }
export type GatewayResult = { payment_status: string; booking_status: BookingStatus }

export type ApplicationStatus = 'pending' | 'approved' | 'rejected'
export type ApplicationInput = {
  full_name: string
  phone: string
  organization_name: string
  city: string
  website: string
  about: string
}
export type OrganizerApplication = Omit<ApplicationInput, 'website'> & {
  id: number
  user_id: number
  website: string | null
  status: ApplicationStatus
  review_note: string | null
  reviewed_at: string | null
  created_at: string
}
export type AdminApplication = OrganizerApplication & { username: string; email: string }

// '/api' is proxied to FastAPI by the Vite dev server; production builds set VITE_API_URL
export const API_URL = ((import.meta.env.VITE_API_URL as string | undefined) || '/api').replace(/\/+$/, '')

// ---------- errors ----------
export class ApiError extends Error {
  status: number
  detail: unknown

  constructor(status: number, detail: unknown) {
    super(messageFrom(detail))
    this.status = status
    this.detail = detail
  }
}

// normalize FastAPI's error shapes into one message
function messageFrom(detail: unknown): string {
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail)) {
    // 422 validation errors
    return detail.map((d: { msg?: string }) => (d.msg ?? 'Invalid input').replace(/^Value error, /, '')).join('; ')
  }
  if (detail && typeof detail === 'object' && 'message' in detail) return String(detail.message)
  return 'Something went wrong'
}

// ---------- tokens ----------
// Stored in localStorage for simplicity; an httpOnly refresh cookie would be safer against XSS.
const TOKENS_KEY = 'seatlock.tokens'

export function getTokens(): Tokens | null {
  const raw = localStorage.getItem(TOKENS_KEY)
  return raw ? (JSON.parse(raw) as Tokens) : null
}

export function setTokens(tokens: Tokens | null) {
  if (tokens) localStorage.setItem(TOKENS_KEY, JSON.stringify(tokens))
  else localStorage.removeItem(TOKENS_KEY)
}

// concurrent 401s share a single in-flight refresh
let refreshing: Promise<boolean> | null = null

function refreshTokens(): Promise<boolean> {
  refreshing ??= (async () => {
    const tokens = getTokens()
    if (!tokens) return false
    const r = await fetch(`${API_URL}/auth/refresh`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ refresh_token: tokens.refresh_token }),
    })
    if (!r.ok) {
      setTokens(null)
      return false
    }
    setTokens(await r.json())
    return true
  })().finally(() => {
    refreshing = null
  })
  return refreshing
}

// ---------- request helper ----------
type Options = { method?: string; body?: unknown; headers?: Record<string, string> }

export async function api<T>(path: string, options: Options = {}, retried = false): Promise<T> {
  const tokens = getTokens()
  const headers: Record<string, string> = { ...options.headers }
  if (options.body !== undefined) headers['Content-Type'] = 'application/json'
  if (tokens) headers['Authorization'] = `Bearer ${tokens.access_token}`

  const r = await fetch(`${API_URL}${path}`, {
    method: options.method ?? 'GET',
    headers,
    body: options.body === undefined ? undefined : JSON.stringify(options.body),
  })

  // expired access token: refresh and retry once
  if (r.status === 401 && tokens && !retried && (await refreshTokens())) {
    return api<T>(path, options, true)
  }

  const data = r.status === 204 ? null : await r.json().catch(() => null)
  if (!r.ok) throw new ApiError(r.status, data?.detail)
  return data as T
}
