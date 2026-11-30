import { useState } from 'react'
import { useLocation as useRouterLocation, useNavigate } from 'react-router'
import { useLocation } from '../location/LocationContext'
import { ChevronDownIcon, PinIcon } from './Icons'

export function LocationPicker() {
  const { city, cities, setCity } = useLocation()
  const [open, setOpen] = useState(false)
  const navigate = useNavigate()
  const here = useRouterLocation()

  function choose(next: string | null) {
    setCity(next)
    setOpen(false)
    if (here.pathname !== '/') navigate('/')   // show the events for the new city
  }

  return (
    <div className="location" onBlur={(e) => { if (!e.currentTarget.contains(e.relatedTarget as Node)) setOpen(false) }}>
      <button type="button" className="location-btn" aria-haspopup="listbox" aria-expanded={open}
              onClick={() => setOpen((o) => !o)}>
        <PinIcon size={18} />
        <span className="location-text">
          <span className="location-label">Location</span>
          <b>{city ?? 'All cities'}</b>
        </span>
        <ChevronDownIcon />
      </button>

      {open && (
        <div className="menu location-menu" role="listbox" aria-label="Choose a city">
          <span className="menu-heading">Choose your city</span>
          <button type="button" role="option" aria-selected={city === null}
                  className={city === null ? 'active' : ''} onClick={() => choose(null)}>
            All cities
          </button>
          {cities.map((c) => (
            <button key={c} type="button" role="option" aria-selected={city === c}
                    className={city === c ? 'active' : ''} onClick={() => choose(c)}>
              {c}
            </button>
          ))}
        </div>
      )}
    </div>
  )
}
