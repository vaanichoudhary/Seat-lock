import type { EventT } from '../api'

// Events don't have images yet, so we "paint" a poster from the event itself:
// the same event always gets the same colours (picked from its id), so it looks designed, not random.
const PALETTES = [
  ['#ff3d77', '#7b2ff7'],
  ['#ff8a00', '#e52e71'],
  ['#00c6ff', '#0072ff'],
  ['#f7971e', '#ffd200'],
  ['#11998e', '#38ef7d'],
  ['#fc466b', '#3f5efb'],
  ['#8e2de2', '#4a00e0'],
  ['#ee0979', '#ff6a00'],
]

function posterColors(id: number): [string, string] {
  const [a, b] = PALETTES[id % PALETTES.length]
  return [a, b]
}

type Props = { event: EventT; size?: 'card' | 'hero' | 'thumb' }

export function Poster({ event, size = 'card' }: Props) {
  const [a, b] = posterColors(event.id)
  const gradient = `linear-gradient(135deg, ${a}, ${b})`
  if (event.photo_url) {
    // the gradient sits UNDER the photo: it shows while the photo loads, or if the link breaks
    return (
      <div className={`poster poster-photo poster-${size}`}
           style={{ backgroundImage: `url("${event.photo_url}"), ${gradient}` }} />
    )
  }
  return (
    <div className={`poster poster-${size}`} style={{ background: gradient }}>
      <div className="poster-shapes" />
      {size !== 'thumb' && <span className="poster-title">{event.name}</span>}
    </div>
  )
}
