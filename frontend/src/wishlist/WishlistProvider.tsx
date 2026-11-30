import { useEffect, useState, type ReactNode } from 'react'
import { api, type EventT } from '../api'
import { useAuth } from '../auth/AuthContext'
import { WishlistContext } from './WishlistContext'

const EMPTY = new Set<number>()

// Knows which events the logged-in user saved, so every heart button on the
// site can show filled/empty without asking the server each time.
export function WishlistProvider({ children }: { children: ReactNode }) {
  const { user } = useAuth()
  const [saved, setSaved] = useState<{ userId: number; ids: Set<number> } | null>(null)

  useEffect(() => {
    if (!user) return
    api<EventT[]>('/wishlist')
      .then((events) => setSaved({ userId: user.id, ids: new Set(events.map((e) => e.id)) }))
      .catch(() => {})
  }, [user])

  // only trust the saved ids if they belong to the user who is logged in now
  const ids = user && saved?.userId === user.id ? saved.ids : EMPTY

  async function toggle(eventId: number) {
    if (!user) return
    const wasSaved = ids.has(eventId)
    const next = new Set(ids)
    if (wasSaved) next.delete(eventId)
    else next.add(eventId)
    // "optimistic update": show the change immediately, undo it if the server says no
    setSaved({ userId: user.id, ids: next })
    try {
      await api(`/wishlist/${eventId}`, { method: wasSaved ? 'DELETE' : 'PUT' })
    } catch {
      setSaved({ userId: user.id, ids })
    }
  }

  return (
    <WishlistContext.Provider value={{ has: (id) => ids.has(id), toggle, count: ids.size }}>
      {children}
    </WishlistContext.Provider>
  )
}
