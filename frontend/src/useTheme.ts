import { useState } from 'react'

export type Theme = 'light' | 'dark'
const STORAGE_KEY = 'seatlock.theme'

// data-theme is set by an inline script in index.html before React mounts (no flash).
export function useTheme() {
  const [theme, setTheme] = useState<Theme>(
    () => (document.documentElement.dataset.theme as Theme) || 'dark',
  )

  function toggle() {
    const next: Theme = theme === 'dark' ? 'light' : 'dark'
    document.documentElement.dataset.theme = next
    try { localStorage.setItem(STORAGE_KEY, next) } catch { /* storage unavailable */ }
    setTheme(next)
  }

  return { theme, toggle }
}
