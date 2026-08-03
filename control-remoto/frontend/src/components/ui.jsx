// Piezas visuales compartidas: chips de estado, etiquetas de torre e iconos.

const ESTADOS = {
  queued: { texto: 'en cola', clase: 'bg-stone-800 text-stone-300' },
  running: { texto: 'trabajando', clase: 'bg-sky-950 text-sky-300' },
  done: { texto: 'listo', clase: 'bg-emerald-950 text-emerald-300' },
  error: { texto: 'error', clase: 'bg-rose-950 text-rose-300' },
}

export function EstadoChip({ estado }) {
  const e = ESTADOS[estado] || ESTADOS.queued
  return (
    <span className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-xs font-medium ${e.clase}`}>
      {estado === 'running' && (
        <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-sky-400" />
      )}
      {e.texto}
    </span>
  )
}

export function TorreTag({ torre }) {
  const esAureum = torre === 'aureum'
  return (
    <span
      className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${
        esAureum ? 'bg-amber-950 text-amber-300' : 'bg-orange-950 text-orange-300'
      }`}
    >
      {esAureum ? 'Aureum' : 'Igneo'}
    </span>
  )
}

export function Cargando({ texto = 'Cargando…' }) {
  return <p className="py-10 text-center text-sm text-stone-500">{texto}</p>
}

export function AvisoError({ mensaje }) {
  if (!mensaje) return null
  return (
    <p className="rounded-xl border border-rose-900 bg-rose-950/50 px-4 py-3 text-sm text-rose-200">
      {mensaje}
    </p>
  )
}

// Iconos (trazos SVG simples, heredan currentColor)
const base = {
  fill: 'none',
  stroke: 'currentColor',
  strokeWidth: 1.8,
  strokeLinecap: 'round',
  strokeLinejoin: 'round',
  viewBox: '0 0 24 24',
}

export const IconoEnviar = (p) => (
  <svg {...base} {...p}>
    <path d="M22 2 11 13" />
    <path d="M22 2 15 22l-4-9-9-4Z" />
  </svg>
)

export const IconoTrabajos = (p) => (
  <svg {...base} {...p}>
    <rect x="3" y="4" width="18" height="6" rx="2" />
    <rect x="3" y="14" width="18" height="6" rx="2" />
  </svg>
)

export const IconoTablero = (p) => (
  <svg {...base} {...p}>
    <path d="M9 3v18M15 8v13M3 6l6-3 6 5 6-3v13l-6 3-6-5-6 3Z" />
  </svg>
)

export const IconoAtras = (p) => (
  <svg {...base} {...p}>
    <path d="M15 18l-6-6 6-6" />
  </svg>
)
