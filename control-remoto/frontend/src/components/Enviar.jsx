import { useState } from 'react'
import { crearJob, TORRES } from '../api'
import { AvisoError } from './ui'

const ESTILO_TORRE = {
  aureum: {
    activa: 'border-amber-500 bg-amber-500/10',
    punto: 'bg-amber-400',
  },
  igneo: {
    activa: 'border-orange-500 bg-orange-500/10',
    punto: 'bg-orange-400',
  },
}

export default function Enviar({ onVerJob }) {
  const [torre, setTorre] = useState('aureum')
  const [prompt, setPrompt] = useState('')
  const [enviando, setEnviando] = useState(false)
  const [error, setError] = useState('')
  const [enviado, setEnviado] = useState(null)

  async function enviar() {
    setError('')
    setEnviando(true)
    try {
      const job = await crearJob(torre, prompt.trim())
      setEnviado(job)
      setPrompt('')
    } catch (e) {
      setError(e.message)
    } finally {
      setEnviando(false)
    }
  }

  if (enviado) {
    return (
      <div className="space-y-4 px-4 py-6">
        <div className="rounded-2xl border border-emerald-900 bg-emerald-950/40 p-5 text-center">
          <p className="text-3xl">✓</p>
          <p className="mt-2 font-semibold text-emerald-200">
            Enviado a {TORRES[enviado.torre].nombre}
          </p>
          <p className="mt-1 text-sm text-stone-400">
            La torre ya está trabajando. Puedes cerrar la app y revisar después.
          </p>
        </div>
        <button
          onClick={() => onVerJob(enviado.id)}
          className="w-full rounded-2xl bg-amber-500 py-4 font-semibold text-stone-950 active:scale-[0.98]"
        >
          Ver el trabajo
        </button>
        <button
          onClick={() => setEnviado(null)}
          className="w-full rounded-2xl border border-stone-800 py-4 font-semibold text-stone-300 active:scale-[0.98]"
        >
          Mandar otro
        </button>
      </div>
    )
  }

  return (
    <div className="space-y-5 px-4 py-6">
      <div>
        <p className="mb-2 text-sm font-medium text-stone-400">¿A qué torre va?</p>
        <div className="grid grid-cols-2 gap-3">
          {Object.entries(TORRES).map(([id, info]) => (
            <button
              key={id}
              onClick={() => setTorre(id)}
              className={`rounded-2xl border-2 p-4 text-left transition active:scale-[0.98] ${
                torre === id ? ESTILO_TORRE[id].activa : 'border-stone-800 bg-stone-900/50'
              }`}
            >
              <span className="flex items-center gap-2">
                <span className={`h-2.5 w-2.5 rounded-full ${ESTILO_TORRE[id].punto}`} />
                <span className="font-bold">{info.nombre}</span>
              </span>
              <span className="mt-1 block text-xs text-stone-400">{info.cli}</span>
            </button>
          ))}
        </div>
      </div>

      <div>
        <p className="mb-2 text-sm font-medium text-stone-400">
          Prompt <span className="text-stone-600">(escribe o usa el dictado del teclado 🎙️)</span>
        </p>
        <textarea
          value={prompt}
          onChange={(e) => setPrompt(e.target.value)}
          rows={7}
          placeholder="¿Qué quieres que haga la torre?"
          className="w-full resize-y rounded-2xl border border-stone-800 bg-stone-900 px-4 py-3 text-base leading-relaxed outline-none placeholder:text-stone-600 focus:border-amber-600"
        />
      </div>

      <AvisoError mensaje={error} />

      <button
        onClick={enviar}
        disabled={!prompt.trim() || enviando}
        className="w-full rounded-2xl bg-amber-500 py-4 text-base font-semibold text-stone-950 transition active:scale-[0.98] disabled:opacity-40"
      >
        {enviando ? 'Enviando…' : `Enviar a ${TORRES[torre].nombre}`}
      </button>
    </div>
  )
}
