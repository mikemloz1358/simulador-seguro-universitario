import { useEffect, useState } from 'react'
import { marked } from 'marked'
import { verTablero } from '../api'
import { AvisoError, Cargando } from './ui'

export default function Tablero() {
  const [items, setItems] = useState(null)
  const [error, setError] = useState('')
  const [abierto, setAbierto] = useState(null)
  const [cargando, setCargando] = useState(false)

  async function cargar() {
    setCargando(true)
    try {
      const datos = await verTablero()
      setItems(datos)
      setError('')
      if (datos.length === 1) setAbierto(datos[0].ruta)
    } catch (e) {
      setError(e.message)
    } finally {
      setCargando(false)
    }
  }

  useEffect(() => {
    cargar()
  }, [])

  return (
    <div className="space-y-3 px-4 py-6">
      <div className="flex items-center justify-between">
        <p className="text-sm text-stone-400">Proyectos y etapas del vault</p>
        <button
          onClick={cargar}
          disabled={cargando}
          className="rounded-xl border border-stone-800 px-3 py-1.5 text-xs font-medium text-stone-300 active:scale-95 disabled:opacity-40"
        >
          {cargando ? 'Leyendo…' : 'Actualizar'}
        </button>
      </div>

      <AvisoError mensaje={error} />
      {items === null && !error && <Cargando texto="Leyendo el Tablero vía Mercurio…" />}
      {items !== null && items.length === 0 && (
        <p className="py-16 text-center text-sm text-stone-500">El Tablero está vacío.</p>
      )}

      {(items || []).map((item) => {
        const estaAbierto = abierto === item.ruta
        return (
          <div key={item.ruta} className="rounded-2xl border border-stone-800 bg-stone-900/60">
            <button
              onClick={() => setAbierto(estaAbierto ? null : item.ruta)}
              className="flex w-full items-center justify-between p-4 text-left"
            >
              <span className="font-semibold text-stone-100">{item.nombre}</span>
              <span className="text-stone-500">{estaAbierto ? '▾' : '▸'}</span>
            </button>
            {estaAbierto && (
              <div
                className="md-body border-t border-stone-800 px-4 pb-4"
                dangerouslySetInnerHTML={{ __html: marked.parse(item.contenido) }}
              />
            )}
          </div>
        )
      })}
    </div>
  )
}
