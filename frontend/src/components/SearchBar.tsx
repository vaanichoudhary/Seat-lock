import { useEffect, useRef, useState, type KeyboardEvent } from 'react'
import { useNavigate, useSearchParams } from 'react-router'
import { api, type EventT } from '../api'
import { formatShortDate } from '../format'
import { SearchIcon } from './Icons'
import { Poster } from './Poster'

const MIN_CHARS = 2

export function SearchBar() {
  const navigate = useNavigate()
  const [params] = useSearchParams()
  const [text, setText] = useState(() => params.get('q') ?? '')
  const [open, setOpen] = useState(false)
  const [active, setActive] = useState(-1)       // which suggestion the arrow keys are on
  const [found, setFound] = useState<{ q: string; events: EventT[] }>({ q: '', events: [] })
  const inputRef = useRef<HTMLInputElement>(null)

  const q = text.trim()

  // "debounce": wait until typing pauses for 200ms before asking the server,
  // so typing "concert" sends 1 request, not 7
  useEffect(() => {
    if (q.length < MIN_CHARS) return
    const timer = setTimeout(() => {
      api<EventT[]>(`/events?limit=6&q=${encodeURIComponent(q)}`)
        .then((events) => setFound({ q, events }))
        .catch(() => {})
    }, 200)
    return () => clearTimeout(timer)
  }, [q])

  // press "/" anywhere (when not typing in a box) to jump to search, like many big sites
  useEffect(() => {
    function onKey(e: globalThis.KeyboardEvent) {
      const typing = e.target instanceof HTMLElement && e.target.closest('input, textarea, select')
      if (e.key === '/' && !typing) {
        e.preventDefault()
        inputRef.current?.focus()
      }
    }
    document.addEventListener('keydown', onKey)
    return () => document.removeEventListener('keydown', onKey)
  }, [])

  // results are only shown if they belong to what is typed right now
  const suggestions = q.length >= MIN_CHARS && found.q === q ? found.events : []
  const showPanel = open && q.length >= MIN_CHARS

  function openEvent(ev: EventT) {
    setOpen(false)
    navigate(`/events/${ev.id}`)
  }

  function searchAll() {
    if (!q) return
    setOpen(false)
    inputRef.current?.blur()
    navigate(`/?q=${encodeURIComponent(q)}`)
  }

  function onKeyDown(e: KeyboardEvent<HTMLInputElement>) {
    if (e.key === 'ArrowDown') {
      e.preventDefault()
      setOpen(true)
      setActive((i) => Math.min(i + 1, suggestions.length - 1))
    } else if (e.key === 'ArrowUp') {
      e.preventDefault()
      setActive((i) => Math.max(i - 1, -1))
    } else if (e.key === 'Enter') {
      e.preventDefault()
      if (active >= 0 && suggestions[active]) openEvent(suggestions[active])
      else searchAll()
    } else if (e.key === 'Escape') {
      setOpen(false)
      inputRef.current?.blur()
    }
  }

  return (
    <div
      className="search-box"
      role="search"
      // close when focus leaves the whole box (but not when clicking a suggestion inside it)
      onBlur={(e) => { if (!e.currentTarget.contains(e.relatedTarget as Node)) setOpen(false) }}
    >
      <SearchIcon size={18} />
      <input
        ref={inputRef}
        type="search"
        value={text}
        placeholder="Search for events, venues and cities"
        aria-label="Search events"
        onChange={(e) => { setText(e.target.value); setOpen(true); setActive(-1) }}
        onFocus={() => setOpen(true)}
        onKeyDown={onKeyDown}
      />
      <kbd className="search-kbd" aria-hidden="true">/</kbd>

      {showPanel && (
        <div className="search-panel">
          {suggestions.length === 0 ? (
            <p className="search-empty">{found.q === q ? `No events found for “${q}”` : 'Searching…'}</p>
          ) : (
            <>
              <span className="search-heading">Events</span>
              {suggestions.map((ev, i) => (
                <button key={ev.id} type="button" className={`search-item ${i === active ? 'active' : ''}`}
                        onMouseEnter={() => setActive(i)} onClick={() => openEvent(ev)}>
                  <Poster event={ev} size="thumb" />
                  <span className="search-item-text">
                    <b>{ev.name}</b>
                    <span className="muted">
                      {formatShortDate(ev.starts_at)}{ev.city ? ` · ${ev.city}` : ''}
                    </span>
                  </span>
                </button>
              ))}
            </>
          )}
          <button type="button" className="search-all" onClick={searchAll}>
            <SearchIcon size={16} /> See all results for “{q}”
          </button>
        </div>
      )}
    </div>
  )
}
