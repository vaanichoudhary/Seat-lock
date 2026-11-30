import { useState } from 'react'
import { Link, NavLink, Outlet, useNavigate, useSearchParams } from 'react-router'
import { useAuth } from '../auth/AuthContext'
import { useLocation } from '../location/LocationContext'
import { useTheme } from '../useTheme'
import { useWishlist } from '../wishlist/WishlistContext'
import { CalendarIcon, ChevronDownIcon, HeartIcon, LogoutIcon, MoonIcon, PlusIcon, SunIcon, TicketIcon } from './Icons'
import { LocationPicker } from './LocationPicker'
import { Logo } from './Logo'
import { SearchBar } from './SearchBar'

export function Layout() {
  const { user } = useAuth()
  const { count } = useWishlist()
  const [params] = useSearchParams()

  return (
    <>
      <header className="topbar">
        <div className="topbar-row">
          <Link to="/" className="logo-link" aria-label="Seat Lock home"><Logo /></Link>
          <LocationPicker />
          {/* key: when the URL's ?q= changes (e.g. "Clear search"), the box resets to match */}
          <SearchBar key={params.get('q') ?? ''} />
          <div className="topbar-actions">
            <Link to="/organizer" className="btn host-btn"><PlusIcon size={16} /> <span>List your event</span></Link>
            {user ? (
              <AccountMenu />
            ) : (
              <>
                <Link to="/login" className="btn ghost small">Log in</Link>
                <Link to="/login?mode=register" className="btn primary small">Sign up</Link>
              </>
            )}
          </div>
        </div>

        <nav className="topnav" aria-label="Main">
          <div className="topnav-inner">
            <NavLink to="/" end><CalendarIcon size={17} /> Events</NavLink>
            <NavLink to="/bookings"><TicketIcon size={17} /> My tickets</NavLink>
            <NavLink to="/wishlist">
              <HeartIcon size={17} /> Wishlist {count > 0 && <span className="nav-count">{count}</span>}
            </NavLink>
            {user?.role === 'admin' && <NavLink to="/admin">Admin</NavLink>}
          </div>
        </nav>
      </header>

      <main className="page">
        <Outlet />
      </main>

      <Footer />
    </>
  )
}

function AccountMenu() {
  const { user, logout } = useAuth()
  const { theme, toggle } = useTheme()
  const navigate = useNavigate()
  const [open, setOpen] = useState(false)
  if (!user) return null
  const firstName = user.username.split(/[\s._-]/)[0]

  const go = (to: string) => { setOpen(false); navigate(to) }

  return (
    <div className="account" onBlur={(e) => { if (!e.currentTarget.contains(e.relatedTarget as Node)) setOpen(false) }}>
      <button type="button" className="account-chip" aria-haspopup="menu" aria-expanded={open}
              aria-label="Account menu" onClick={() => setOpen((o) => !o)}>
        <span className="avatar">{user.username.slice(0, 1).toUpperCase()}</span>
        <span className="account-chip-text">
          <span className="muted">Hello,</span>
          <b>{firstName}</b>
        </span>
        <ChevronDownIcon />
      </button>
      {open && (
        <div className="menu account-menu" role="menu">
          <div className="account-head">
            <span className="avatar large">{user.username.slice(0, 1).toUpperCase()}</span>
            <div>
              <b>{user.username}</b>
              <span className="muted">{user.email}</span>
            </div>
          </div>
          <button type="button" role="menuitem" onClick={() => go('/bookings')}><TicketIcon size={17} /> My tickets</button>
          <button type="button" role="menuitem" onClick={() => go('/wishlist')}><HeartIcon size={17} /> Wishlist</button>
          <button type="button" role="menuitem" onClick={() => go('/organizer')}><PlusIcon size={17} /> List your event</button>
          {user.role === 'admin' && (
            <button type="button" role="menuitem" onClick={() => go('/admin')}><CalendarIcon size={17} /> Admin dashboard</button>
          )}
          <hr />
          <button type="button" role="menuitemcheckbox" aria-checked={theme === 'dark'} className="theme-row" onClick={toggle}>
            {theme === 'dark' ? <MoonIcon size={17} /> : <SunIcon size={17} />}
            <span>Dark mode</span>
            <span className={`switch ${theme === 'dark' ? 'on' : ''}`} aria-hidden="true"><i /></span>
          </button>
          <hr />
          <button type="button" role="menuitem" className="danger-text"
                  onClick={() => { setOpen(false); logout(); navigate('/') }}>
            <LogoutIcon size={17} /> Log out
          </button>
        </div>
      )}
    </div>
  )
}

function Footer() {
  const { cities, setCity } = useLocation()
  const { theme, toggle } = useTheme()
  const navigate = useNavigate()

  return (
    <footer className="footer">
      <div className="footer-inner">
        <div className="footer-brand">
          <Logo />
          <p className="muted">
            Your ticket to concerts, comedy, theatre and more. Choose your seats, pay securely and you're in.
          </p>
        </div>
        <div className="footer-links">
          <div>
            <span className="label">Explore</span>
            <Link to="/">All events</Link>
            <Link to="/bookings">My tickets</Link>
            <Link to="/wishlist">Wishlist</Link>
          </div>
          {cities.length > 0 && (
            <div>
              <span className="label">Cities</span>
              {cities.slice(0, 5).map((c) => (
                <button key={c} type="button" className="footer-link-btn"
                        onClick={() => { setCity(c); navigate('/'); window.scrollTo(0, 0) }}>
                  Events in {c}
                </button>
              ))}
            </div>
          )}
          <div>
            <span className="label">For organisers</span>
            <Link to="/organizer">List your event</Link>
            <Link to="/login">Create an account</Link>
          </div>
        </div>
      </div>
      <div className="footer-bottom">
        <span>© {new Date().getFullYear()} Seat Lock. All rights reserved.</span>
        <button type="button" className="footer-theme" onClick={toggle}>
          {theme === 'dark' ? <SunIcon size={15} /> : <MoonIcon size={15} />}
          {theme === 'dark' ? 'Light mode' : 'Dark mode'}
        </button>
      </div>
    </footer>
  )
}
