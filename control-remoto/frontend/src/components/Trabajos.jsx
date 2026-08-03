import { useEffect, useState } from 'react'
import { hace, listarJobs } from '../api'
import JobDetail from './JobDetail'
import { AvisoError, Cargando, EstadoChip, TorreTag } from './ui'

export default function Trabajos({ jobAbierto, onAbrir, onCerrar }) {
  const [jobs, setJobs] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    if (jobAbierto) return
    let vivo = true
    async function cargar() {
      try {
        const datos = await listarJobs()
        if (vivo) {
          setJobs(datos)
          setError('')
        }
      } catch (e) {
        if (vivo) setError(e.message)
      }
    }
    cargar()
    const intervalo = setInterval(cargar, 5000)
    return () => {
      vivo = false
      clearInterval(intervalo)
    }
  }, [jobAbierto])

  if (jobAbierto) {
    return <JobDetail jobId={jobAbierto} onCerrar={onCerrar} onAbrir={onAbrir} />
  }

  return (
    <div className="space-y-3 px-4 py-6">
      <AvisoError mensaje={error} />
      {jobs === null && !error && <Cargando texto="Cargando trabajos…" />}
      {jobs !== null && jobs.length === 0 && (
        <p className="py-16 text-center text-sm text-stone-500">
          Todavía no hay trabajos.
          <br />
          Manda el primero desde la pestaña Enviar.
        </p>
      )}
      {(jobs || []).map((job) => (
        <button
          key={job.id}
          onClick={() => onAbrir(job.id)}
          className="block w-full rounded-2xl border border-stone-800 bg-stone-900/60 p-4 text-left transition active:scale-[0.99]"
        >
          <div className="flex items-center justify-between gap-2">
            <TorreTag torre={job.torre} />
            <EstadoChip estado={job.estado} />
          </div>
          <p className="mt-2 line-clamp-2 text-sm text-stone-200">{job.prompt}</p>
          <p className="mt-2 text-xs text-stone-500">{hace(job.creado)}</p>
        </button>
      ))}
    </div>
  )
}
