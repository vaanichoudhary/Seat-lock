import { useState } from 'react'

export type Theme = 'light' | 'dark'
const STORAGE_KEY = 'seatlock.theme'

// index.html already put data-theme="light" or "dark" on <html> before React started,
// so we just read it. Toggling changes the attribute (CSS reacts to it) and remembers the choice.
export function useTheme() {
  const [theme, setTheme] = useState<Theme>(
    () => (document.documentElement.dataset.theme as Theme) || 'dark',
  )

  function toggle() {
    const next: Theme = theme === 'dark' ? 'light' : 'dark'
    document.documentElement.dataset.theme = next
    try { localStorage.setItem(STORAGE_KEY, next) } catch { /* private mode: just don't remember */ }
    setTheme(next)
  }

  return { theme, toggle }
}
