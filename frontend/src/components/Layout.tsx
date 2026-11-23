import { Link, NavLink, Outlet, useNavigate } from 'react-router'
import { useAuth } from '../auth/AuthContext'
import { useTheme } from '../useTheme'
import { Logo } from './Logo'

export function Layout() {
  const { user, logout } = useAuth()
  const { theme, toggle } = useTheme()
  const navigate = useNavigate()

  return (
    <>
      <header className="topbar">
        <div className="topbar-inner">
          <Link to="/" aria-label="Seat Lock home"><Logo /></Link>

          <nav className="nav-pills">
            <NavLink to="/" end>Events</NavLink>
            {user && <NavLink to="/bookings">My tickets</NavLink>}
            {user && user.role !== 'user' && <NavLink to="/organizer">Host</NavLink>}
          </nav>

          <div className="account">
            <button className="icon-btn" onClick={toggle}
                    aria-label={`Switch to ${theme === 'dark' ? 'light' : 'dark'} mode`}
                    title={`Switch to ${theme === 'dark' ? 'light' : 'dark'} mode`}>
              {theme === 'dark' ? <SunIcon /> : <MoonIcon />}
            </button>
            {user ? (
              <div className="user-chip">
                <span className="avatar">{user.username.slice(0, 1).toUpperCase()}</span>
                <span className="account-name">{user.username}</span>
                <button className="link-btn" onClick={() => { logout(); navigate('/') }}>Log out</button>
              </div>
            ) : (
              <Link to="/login" className="btn primary small">Log in</Link>
            )}
          </div>
        </div>
      </header>

      <main className="page">
        {/* the current page (whatever the URL matches) is drawn here */}
        <Outlet />
      </main>

      <footer className="footer">
        <div className="footer-inner">
          <div className="footer-brand">
            <Logo />
            <p className="muted">Pick a seat, it's yours while you pay. No double bookings.</p>
          </div>
          <div className="footer-links">
            <div>
              <span className="label">Explore</span>
              <Link to="/">All events</Link>
              <Link to="/bookings">My tickets</Link>
            </div>
            <div>
              <span className="label">Organisers</span>
              <Link to="/organizer">Host an event</Link>
              <Link to="/login">Sign up</Link>
            </div>
          </div>
        </div>
        <div className="footer-bottom">© {new Date().getFullYear()} Seat Lock</div>
      </footer>
    </>
  )
}

function SunIcon() {
  return (
    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round">
      <circle cx="12" cy="12" r="4" />
      <path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4" />
    </svg>
  )
}

function MoonIcon() {
  return (
    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinejoin="round">
      <path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z" />
    </svg>
  )
}
