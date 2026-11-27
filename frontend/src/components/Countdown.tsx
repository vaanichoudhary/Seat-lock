import { useEffect, useRef } from 'react'
import { useNow } from '../useNow'

// Counts down to `until` and calls onExpire once at 0:00.
export function Countdown({ until, onExpire }: { until: string; onExpire?: () => void }) {
  const now = useNow(1000)
  const left = Math.max(0, new Date(until).getTime() - now)
  const expired = left === 0

  const fired = useRef(false)
  useEffect(() => {
    if (expired && !fired.current) {
      fired.current = true
      onExpire?.()
    }
  }, [expired, onExpire])

  const minutes = Math.floor(left / 60000)
  const seconds = Math.floor((left % 60000) / 1000)
  return (
    <span className={`countdown ${left < 60000 ? 'urgent' : ''}`}>
      {minutes}:{String(seconds).padStart(2, '0')}
    </span>
  )
}
