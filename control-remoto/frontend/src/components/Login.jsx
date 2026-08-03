import { useState } from 'react'
import { login, setToken } from '../api'
import { AvisoError } from './ui'

export default function Login({ onEntrar }) {
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [cargando, setCargando] = useState(false)

  async function entrar(evento) {
    evento.preventDefault()
    setError('')
    setCargando(true)
    try {
      const { token } = await login(password)
      setToken(token)
      onEntrar()
    } catch (e) {
      setError(e.message)
    } finally {
      setCargando(false)
    }
  }

  return (
    <div className="flex min-h-dvh flex-col justify-center px-6 pb-safe pt-safe">
      <div className="mx-auto w-full max-w-sm space-y-8">
        <div className="text-center">
          <div className="mx-auto mb-4 flex h-16 w-16 items-center justify-center rounded-2xl bg-amber-500/10 text-3xl">
            📡
          </div>
          <h1 className="text-2xl font-bold">Control Remoto</h1>
          <p className="mt-1 text-sm text-stone-400">Las torres, desde tu teléfono</p>
        </div>
        <form onSubmit={entrar} className="space-y-4">
          <input
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            placeholder="Contraseña"
            autoFocus
            className="w-full rounded-2xl border border-stone-800 bg-stone-900 px-5 py-4 text-base outline-none placeholder:text-stone-600 focus:border-amber-600"
          />
          <AvisoError mensaje={error} />
          <button
            type="submit"
            disabled={!password || cargando}
            className="w-full rounded-2xl bg-amber-500 py-4 text-base font-semibold text-stone-950 transition active:scale-[0.98] disabled:opacity-40"
          >
            {cargando ? 'Entrando…' : 'Entrar'}
          </button>
        </form>
      </div>
    </div>
  )
}
