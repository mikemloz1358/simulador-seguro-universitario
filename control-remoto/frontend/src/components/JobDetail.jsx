import { useEffect, useState } from 'react'
import { crearJob, hace, verJob, TORRES } from '../api'
import { AvisoError, Cargando, EstadoChip, IconoAtras, TorreTag } from './ui'

export default function JobDetail({ jobId, onCerrar, onAbrir }) {
  const [job, setJob] = useState(null)
  const [error, setError] = useState('')
  const [reenviando, setReenviando] = useState(false)

  useEffect(() => {
    let vivo = true
    let intervalo = null
    async function cargar() {
      try {
        const datos = await verJob(jobId)
        if (!vivo) return
        setJob(datos)
        setError('')
        // Cuando termina, deja de refrescar
        if (intervalo && (datos.estado === 'done' || datos.estado === 'error')) {
          clearInterval(intervalo)
          intervalo = null
        }
      } catch (e) {
        if (vivo) setError(e.message)
      }
    }
    cargar()
    intervalo = setInterval(cargar, 4000)
    return () => {
      vivo = false
      if (intervalo) clearInterval(intervalo)
    }
  }, [jobId])

  async function reenviar() {
    setReenviando(true)
    setError('')
    try {
      const nuevo = await crearJob(job.torre, job.prompt)
      onAbrir(nuevo.id)
    } catch (e) {
      setError(e.message)
    } finally {
      setReenviando(false)
    }
  }

  return (
    <div className="space-y-4 px-4 py-4">
      <button
        onClick={onCerrar}
        className="flex items-center gap-1 py-2 text-sm font-medium text-stone-400 active:text-stone-200"
      >
        <IconoAtras className="h-5 w-5" /> Trabajos
      </button>

      <AvisoError mensaje={error} />
      {!job && !error && <Cargando texto="Cargando trabajo…" />}

      {job && (
        <>
          <div className="flex items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <TorreTag torre={job.torre} />
              <span className="text-xs text-stone-500">{TORRES[job.torre]?.cli}</span>
            </div>
            <EstadoChip estado={job.estado} />
          </div>

          <div className="rounded-2xl border border-stone-800 bg-stone-900/60 p-4">
            <p className="mb-1 text-xs font-medium uppercase tracking-wide text-stone-500">
              Prompt · {hace(job.creado)}
            </p>
            <p className="whitespace-pre-wrap text-sm text-stone-200">{job.prompt}</p>
          </div>

          {job.error && (
            <div className="rounded-2xl border border-rose-900 bg-rose-950/40 p-4">
              <p className="mb-1 text-xs font-medium uppercase tracking-wide text-rose-400">
                Error
              </p>
              <p className="text-sm text-rose-200">{job.error}</p>
              <button
                onClick={reenviar}
                disabled={reenviando}
                className="mt-3 w-full rounded-xl bg-rose-900/60 py-3 text-sm font-semibold text-rose-100 active:scale-[0.98] disabled:opacity-40"
              >
                {reenviando ? 'Reenviando…' : 'Reenviar como trabajo nuevo'}
              </button>
            </div>
          )}

          <div className="rounded-2xl border border-stone-800 bg-stone-900/60 p-4">
            <p className="mb-1 text-xs font-medium uppercase tracking-wide text-stone-500">
              Salida
            </p>
            {job.salida ? (
              <pre className="overflow-x-auto whitespace-pre-wrap break-words font-mono text-xs leading-relaxed text-stone-300">
                {job.salida}
              </pre>
            ) : (
              <p className="text-sm text-stone-500">
                {job.estado === 'running' || job.estado === 'queued'
                  ? 'La torre sigue trabajando… esta pantalla se refresca sola.'
                  : 'Sin salida.'}
              </p>
            )}
          </div>
        </>
      )}
    </div>
  )
}
