import { createContext, useContext } from 'react'

export type WishlistState = {
  has: (eventId: number) => boolean
  toggle: (eventId: number) => Promise<void>
  count: number
}

export const WishlistContext = createContext<WishlistState | null>(null)

export function useWishlist(): WishlistState {
  const value = useContext(WishlistContext)
  if (!value) throw new Error('useWishlist must be used inside <WishlistProvider>')
  return value
}
