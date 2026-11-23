import { useEffect, useRef } from 'react'
import { useNow } from '../useNow'

// Shows "4:59" counting down to `until`, and calls onExpire once when it hits 0:00.
export function Countdown({ until, onExpire }: { until: string; onExpire?: () => void }) {
  const now = useNow(1000)
  const left = Math.max(0, new Date(until).getTime() - now)
  const expired = left === 0

  // call onExpire only once, even if the component re-renders after 0:00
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
