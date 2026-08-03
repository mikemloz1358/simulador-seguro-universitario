import { useEffect, useState } from 'react'
import { clearToken, getToken } from './api'
import Enviar from './components/Enviar'
import Login from './components/Login'
import Tablero from './components/Tablero'
import Trabajos from './components/Trabajos'
import { IconoEnviar, IconoTablero, IconoTrabajos } from './components/ui'

const PESTANAS = [
  { id: 'enviar', etiqueta: 'Enviar', Icono: IconoEnviar },
  { id: 'trabajos', etiqueta: 'Trabajos', Icono: IconoTrabajos },
  { id: 'tablero', etiqueta: 'Tablero', Icono: IconoTablero },
]

export default function App() {
  const [sesion, setSesion] = useState(() => Boolean(getToken()))
  const [pestana, setPestana] = useState('enviar')
  const [jobAbierto, setJobAbierto] = useState(null)

  useEffect(() => {
    const salir = () => setSesion(false)
    window.addEventListener('cr:logout', salir)
    return () => window.removeEventListener('cr:logout', salir)
  }, [])

  if (!sesion) return <Login onEntrar={() => setSesion(true)} />

  function abrirJob(id) {
    setJobAbierto(id)
    setPestana('trabajos')
  }

  return (
    <div className="mx-auto flex min-h-dvh max-w-lg flex-col">
      <header className="pt-safe sticky top-0 z-10 border-b border-stone-900 bg-stone-950/90 backdrop-blur">
        <div className="flex items-center justify-between px-4 py-3">
          <h1 className="text-lg font-bold">
            <span className="text-amber-400">●</span> Control Remoto
          </h1>
          <button
            onClick={() => {
              clearToken()
              setSesion(false)
            }}
            className="text-xs text-stone-500 active:text-stone-300"
          >
            Salir
          </button>
        </div>
      </header>

      <main className="flex-1 pb-28">
        {pestana === 'enviar' && <Enviar onVerJob={abrirJob} />}
        {pestana === 'trabajos' && (
          <Trabajos
            jobAbierto={jobAbierto}
            onAbrir={abrirJob}
            onCerrar={() => setJobAbierto(null)}
          />
        )}
        {pestana === 'tablero' && <Tablero />}
      </main>

      <nav className="pb-safe fixed inset-x-0 bottom-0 z-10 border-t border-stone-900 bg-stone-950/95 backdrop-blur">
        <div className="mx-auto grid max-w-lg grid-cols-3">
          {PESTANAS.map(({ id, etiqueta, Icono }) => (
            <button
              key={id}
              onClick={() => {
                setPestana(id)
                if (id !== 'trabajos') setJobAbierto(null)
              }}
              className={`flex flex-col items-center gap-1 py-3 text-xs font-medium transition ${
                pestana === id ? 'text-amber-400' : 'text-stone-500'
              }`}
            >
              <Icono className="h-6 w-6" />
              {etiqueta}
            </button>
          ))}
        </div>
      </nav>
    </div>
  )
}
