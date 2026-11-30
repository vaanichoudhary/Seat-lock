import { createContext, useContext } from 'react'

export type LocationState = {
  city: string | null            // null = all cities
  cities: string[]               // cities that have events (from the backend)
  setCity: (city: string | null) => void
}

export const LocationContext = createContext<LocationState | null>(null)

export function useLocation(): LocationState {
  const value = useContext(LocationContext)
  if (!value) throw new Error('useLocation must be used inside <LocationProvider>')
  return value
}
