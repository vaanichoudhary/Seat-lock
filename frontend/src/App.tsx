import { BrowserRouter, Link, Route, Routes } from 'react-router'
import { AuthProvider } from './auth/AuthProvider'
import { Layout } from './components/Layout'
import { RequireAuth } from './components/RequireAuth'
import { LocationProvider } from './location/LocationProvider'
import { AdminPage } from './pages/AdminPage'
import { BookingPage } from './pages/BookingPage'
import { EventPage } from './pages/EventPage'
import { EventsPage } from './pages/EventsPage'
import { LoginPage } from './pages/LoginPage'
import { MyBookingsPage } from './pages/MyBookingsPage'
import { OrganizerPage } from './pages/OrganizerPage'
import { WishlistPage } from './pages/WishlistPage'
import { WishlistProvider } from './wishlist/WishlistProvider'

// Providers wrap the app so any page can read: who is logged in, the chosen city, the wishlist.
export default function App() {
  return (
    <AuthProvider>
      <LocationProvider>
        <WishlistProvider>
          <BrowserRouter>
            <Routes>
              <Route element={<Layout />}>
                <Route index element={<EventsPage />} />
                <Route path="login" element={<LoginPage />} />
                <Route path="events/:eventId" element={<EventPage />} />
                <Route path="bookings" element={<RequireAuth><MyBookingsPage /></RequireAuth>} />
                <Route path="bookings/:bookingId" element={<RequireAuth><BookingPage /></RequireAuth>} />
                <Route path="wishlist" element={<RequireAuth><WishlistPage /></RequireAuth>} />
                <Route path="organizer" element={<RequireAuth><OrganizerPage /></RequireAuth>} />
                <Route path="admin" element={<RequireAuth><AdminPage /></RequireAuth>} />
                <Route path="*" element={<NotFound />} />
              </Route>
            </Routes>
          </BrowserRouter>
        </WishlistProvider>
      </LocationProvider>
    </AuthProvider>
  )
}

function NotFound() {
  return (
    <div className="empty">
      <span className="empty-icon">🎭</span>
      <h2>Page not found</h2>
      <p>The page you're looking for doesn't exist or has moved.</p>
      <Link className="btn primary" to="/">Back to events</Link>
    </div>
  )
}
