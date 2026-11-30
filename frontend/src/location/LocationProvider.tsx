import { useEffect, useState, type ReactNode } from 'react'
import { api } from '../api'
import { LocationContext } from './LocationContext'

const STORAGE_KEY = 'seatlock.city'

function savedCity(): string | null {
  try { return localStorage.getItem(STORAGE_KEY) } catch { return null }
}

// Remembers the chosen city (in this browser) and loads the list of cities once.
export function LocationProvider({ children }: { children: ReactNode }) {
  const [city, setCityState] = useState<string | null>(savedCity)
  const [cities, setCities] = useState<string[]>([])

  useEffect(() => {
    api<string[]>('/events/cities').then(setCities).catch(() => {})
  }, [])

  function setCity(next: string | null) {
    try {
      if (next) localStorage.setItem(STORAGE_KEY, next)
      else localStorage.removeItem(STORAGE_KEY)
    } catch { /* storage unavailable: just don't remember */ }
    setCityState(next)
  }

  return <LocationContext.Provider value={{ city, cities, setCity }}>{children}</LocationContext.Provider>
}
