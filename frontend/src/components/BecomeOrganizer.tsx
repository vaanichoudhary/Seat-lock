import { useEffect, useState, type FormEvent } from 'react'
import { api, type ApplicationInput, type OrganizerApplication } from '../api'
import { useAuth } from '../auth/AuthContext'
import { formatShortDate } from '../format'

const EMPTY: ApplicationInput = { full_name: '', phone: '', organization_name: '', city: '', website: '', about: '' }

// Shown on the Host page to accounts that can't create events yet.
export function BecomeOrganizer() {
  const { refreshUser } = useAuth()
  const [application, setApplication] = useState<OrganizerApplication | null | undefined>(undefined)
  const [form, setForm] = useState<ApplicationInput>(EMPTY)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    api<OrganizerApplication | null>('/organizer-applications/me')
      .then((a) => {
        setApplication(a)
        // approved since the page loaded the user: pick up the new role
        if (a?.status === 'approved') refreshUser().catch(() => {})
        if (a?.status === 'rejected') {
          const { full_name, phone, organization_name, city, website, about } = a
          setForm({ full_name, phone, organization_name, city, website: website ?? '', about })
        }
      })
      .catch((e) => setError(e.message))
  }, [refreshUser])

  const set = (field: keyof ApplicationInput) => (e: { target: { value: string } }) =>
    setForm({ ...form, [field]: e.target.value })

  async function submit(e: FormEvent) {
    e.preventDefault()
    setBusy(true)
    setError('')
    try {
      setApplication(await api<OrganizerApplication>('/organizer-applications', { method: 'POST', body: form }))
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Something went wrong')
    } finally {
      setBusy(false)
    }
  }

  if (application === undefined) {
    return error ? <p className="error">{error}</p> : <div className="skeleton" style={{ height: 320 }} />
  }

  if (application?.status === 'pending') {
    return (
      <>
        <h1 className="page-title">Host an event</h1>
        <div className="card stack" style={{ maxWidth: 640 }}>
          <div><span className="status-pill pending">Under review</span></div>
          <h2 className="section-title">Application received</h2>
          <p className="muted">
            You applied on {formatShortDate(application.created_at)}. Our team will review it and email you
            with a decision. Once approved, this page becomes your event dashboard.
          </p>
          <ApplicationSummary application={application} />
        </div>
      </>
    )
  }

  if (application?.status === 'approved') return <p className="muted">Application approved. Loading your dashboard…</p>

  const rejected = application?.status === 'rejected'
  return (
    <>
      <h1 className="page-title">Become an organizer</h1>
      <div className="two-col">
        <div className="stack">
          {rejected && (
            <div className="card stack">
              <div><span className="status-pill failed">Not approved</span></div>
              <p><b>Reason:</b> {application.review_note}</p>
              <p className="muted">Update your details below and apply again.</p>
            </div>
          )}
          <div className="card stack">
            <h2 className="section-title">Sell tickets on Seat Lock</h2>
            <p className="muted">
              Tell us about you and the events you plan to host. Every application is reviewed by our
              team, and complete, accurate details help us approve it faster.
            </p>
            <ol className="muted" style={{ margin: 0, paddingLeft: '1.2rem', lineHeight: 1.7 }}>
              <li>Submit your application</li>
              <li>Our team reviews it, usually within 1–2 business days</li>
              <li>Once approved, start creating events and selling tickets</li>
            </ol>
          </div>
        </div>

        <form onSubmit={submit} className="card stack">
          <label>Your full name
            <input value={form.full_name} onChange={set('full_name')} minLength={2} maxLength={100} required
                   autoComplete="name" />
          </label>
          <label>Phone number
            <input type="tel" value={form.phone} onChange={set('phone')} required placeholder="+91 98765 43210"
                   pattern="\+?[0-9][0-9 ()\-]{6,18}" title="Digits, spaces, + ( ) - only" autoComplete="tel" />
          </label>
          <label>Organization or brand name
            <input value={form.organization_name} onChange={set('organization_name')} minLength={2} maxLength={100}
                   required placeholder="Use your own name if you host alone" />
          </label>
          <label>City
            <input value={form.city} onChange={set('city')} minLength={2} maxLength={100} required
                   autoComplete="address-level2" />
          </label>
          <label>Website or social media link (optional)
            <input type="url" value={form.website} onChange={set('website')} maxLength={255}
                   placeholder="https://instagram.com/yourpage" />
          </label>
          <label>What events will you host?
            <textarea value={form.about} onChange={set('about')} minLength={30} maxLength={1000} required rows={5}
                      placeholder="Type of events, usual venue, expected audience size, past events you've run…" />
            <span style={{ alignSelf: 'flex-end' }}>{form.about.length}/1000</span>
          </label>
          {error && <p className="error">{error}</p>}
          <button className="primary big" disabled={busy}>{busy ? 'Sending…' : 'Submit application'}</button>
        </form>
      </div>
    </>
  )
}

export function ApplicationSummary({ application }: { application: OrganizerApplication }) {
  const rows: [string, string][] = [
    ['Name', application.full_name],
    ['Phone', application.phone],
    ['Organization', application.organization_name],
    ['City', application.city],
  ]
  return (
    <div className="stack">
      <table className="lines">
        <tbody>
          {rows.map(([label, value]) => (
            <tr key={label}><td>{label}</td><td style={{ textAlign: 'right', color: 'var(--text)' }}>{value}</td></tr>
          ))}
          {application.website && (
            <tr>
              <td>Link</td>
              <td style={{ textAlign: 'right' }}>
                <a href={application.website} target="_blank" rel="noopener noreferrer nofollow">{application.website}</a>
              </td>
            </tr>
          )}
        </tbody>
      </table>
      <p style={{ margin: 0, whiteSpace: 'pre-wrap' }}>{application.about}</p>
    </div>
  )
}
