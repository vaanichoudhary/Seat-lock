import { useEffect, useState } from 'react'
import { Navigate } from 'react-router'
import { api, type AdminApplication, type ApplicationStatus } from '../api'
import { useAuth } from '../auth/AuthContext'
import { ApplicationSummary } from '../components/BecomeOrganizer'
import { formatShortDate } from '../format'

const TABS: { status: ApplicationStatus; label: string }[] = [
  { status: 'pending', label: 'Waiting' },
  { status: 'approved', label: 'Approved' },
  { status: 'rejected', label: 'Rejected' },
]

export function AdminPage() {
  const { user } = useAuth()
  const [tab, setTab] = useState<ApplicationStatus>('pending')
  const [applications, setApplications] = useState<AdminApplication[] | null>(null)
  const [error, setError] = useState('')

  useEffect(() => {
    if (user?.role !== 'admin') return
    api<AdminApplication[]>(`/admin/organizer-applications?status=${tab}`)
      .then(setApplications)
      .catch((e) => setError(e.message))
  }, [tab, user])

  if (user?.role !== 'admin') return <Navigate to="/" replace />

  const switchTab = (next: ApplicationStatus) => {
    if (next === tab) return
    setApplications(null)
    setError('')
    setTab(next)
  }
  const removeReviewed =(id: number) => setApplications((list) => list?.filter((a) => a.id !== id) ?? null)

  return (
    <>
      <h1 className="page-title">Organizer applications</h1>
      <div className="segmented" style={{ maxWidth: 420 }}>
        {TABS.map((t) => (
          <button key={t.status} className={tab === t.status ? 'active' : ''} onClick={() => switchTab(t.status)}>
            {t.label}
          </button>
        ))}
      </div>

      {error && <p className="error">{error}</p>}
      {!applications && !error && <div className="skeleton" style={{ height: 220, marginTop: '1rem' }} />}
      {applications?.length === 0 && (
        <div className="empty">
          <span className="empty-icon">📭</span>
          <p>No applications to show.</p>
        </div>
      )}
      <div className="stack" style={{ marginTop: '1rem' }}>
        {applications?.map((a) => (
          <ApplicationCard key={a.id} application={a} onReviewed={() => removeReviewed(a.id)} />
        ))}
      </div>
    </>
  )
}

function ApplicationCard({ application: a, onReviewed }: { application: AdminApplication; onReviewed: () => void }) {
  const [rejecting, setRejecting] = useState(false)
  const [reason, setReason] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  async function review(action: 'approve' | 'reject') {
    setBusy(true)
    setError('')
    try {
      await api(`/admin/organizer-applications/${a.id}/${action}`, {
        method: 'POST',
        body: action === 'reject' ? { reason } : undefined,
      })
      onReviewed()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Something went wrong')
      setBusy(false)
    }
  }

  return (
    <div className="card stack">
      <div className="section-head" style={{ margin: 0 }}>
        <div>
          <h2 className="section-title">{a.organization_name}</h2>
          <p className="muted" style={{ margin: 0 }}>
            @{a.username} · {a.email} · applied {formatShortDate(a.created_at)}
          </p>
        </div>
        <span className={`status-pill ${a.status}`}>{a.status}</span>
      </div>

      <ApplicationSummary application={a} />

      {a.status === 'rejected' && a.review_note && <p><b>Reason given:</b> {a.review_note}</p>}
      {a.reviewed_at && <p className="muted" style={{ margin: 0 }}>Reviewed {formatShortDate(a.reviewed_at)}</p>}

      {a.status === 'pending' && (
        <>
          {rejecting && (
            <label>Why are you rejecting it? The applicant sees this in their email.
              <textarea value={reason} onChange={(e) => setReason(e.target.value)} rows={3} minLength={5}
                        maxLength={500} placeholder="e.g. Please add a link to your past events" autoFocus />
            </label>
          )}
          {error && <p className="error">{error}</p>}
          <div className="actions" style={{ marginTop: 0 }}>
            {rejecting ? (
              <>
                <button className="danger" disabled={busy || reason.trim().length < 5} onClick={() => review('reject')}>
                  {busy ? 'Rejecting…' : 'Confirm reject'}
                </button>
                <button className="ghost" disabled={busy} onClick={() => setRejecting(false)}>Cancel</button>
              </>
            ) : (
              <>
                <button className="success-btn" disabled={busy} onClick={() => review('approve')}>
                  {busy ? 'Approving…' : 'Approve'}
                </button>
                <button className="ghost" disabled={busy} onClick={() => setRejecting(true)}>Reject…</button>
              </>
            )}
          </div>
        </>
      )}
    </div>
  )
}
