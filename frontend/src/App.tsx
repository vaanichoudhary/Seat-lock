import { BrowserRouter, Route, Routes } from 'react-router'
import { AuthProvider } from './auth/AuthProvider'
import { Layout } from './components/Layout'
import { RequireAuth } from './components/RequireAuth'
import { BookingPage } from './pages/BookingPage'
import { EventPage } from './pages/EventPage'
import { EventsPage } from './pages/EventsPage'
import { LoginPage } from './pages/LoginPage'
import { MyBookingsPage } from './pages/MyBookingsPage'
import { OrganizerPage } from './pages/OrganizerPage'

// Which page to show for which URL. Everything sits inside <Layout> (the top bar).
export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route element={<Layout />}>
            <Route index element={<EventsPage />} />
            <Route path="login" element={<LoginPage />} />
            <Route path="events/:eventId" element={<EventPage />} />
            <Route path="bookings" element={<RequireAuth><MyBookingsPage /></RequireAuth>} />
            <Route path="bookings/:bookingId" element={<RequireAuth><BookingPage /></RequireAuth>} />
            <Route path="organizer" element={<RequireAuth><OrganizerPage /></RequireAuth>} />
            <Route path="*" element={<p>Page not found.</p>} />
          </Route>
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  )
}
