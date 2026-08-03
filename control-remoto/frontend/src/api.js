// Cliente del API del VPS. El token de sesión vive en localStorage; si el
// backend responde 401 se limpia y la app vuelve a la pantalla de entrada.
const LLAVE = 'cr_token'

export const getToken = () => localStorage.getItem(LLAVE)
export const setToken = (t) => localStorage.setItem(LLAVE, t)
export const clearToken = () => localStorage.removeItem(LLAVE)

async function req(path, opciones = {}) {
  const headers = { ...(opciones.headers || {}) }
  const token = getToken()
  if (token) headers.Authorization = `Bearer ${token}`
  if (opciones.body) headers['Content-Type'] = 'application/json'

  const resp = await fetch(`/api${path}`, { ...opciones, headers })
  if (resp.status === 401 && path !== '/auth/login') {
    clearToken()
    window.dispatchEvent(new Event('cr:logout'))
    throw new Error('Sesión expirada')
  }
  if (!resp.ok) {
    let detalle = `Error ${resp.status}`
    try {
      const data = await resp.json()
      if (data.detail) detalle = String(data.detail)
    } catch {
      /* respuesta sin JSON */
    }
    throw new Error(detalle)
  }
  return resp.json()
}

export const login = (password) =>
  req('/auth/login', { method: 'POST', body: JSON.stringify({ password }) })

export const crearJob = (torre, prompt) =>
  req('/jobs', { method: 'POST', body: JSON.stringify({ torre, prompt }) })

export const listarJobs = () => req('/jobs')
export const verJob = (id) => req(`/jobs/${encodeURIComponent(id)}`)
export const verTablero = () => req('/tablero')

// "hace 5 min" a partir de epoch en segundos
export function hace(epoch) {
  const seg = Math.max(0, Date.now() / 1000 - epoch)
  if (seg < 60) return 'hace un momento'
  if (seg < 3600) return `hace ${Math.floor(seg / 60)} min`
  if (seg < 86400) return `hace ${Math.floor(seg / 3600)} h`
  return `hace ${Math.floor(seg / 86400)} d`
}

export const TORRES = {
  aureum: { nombre: 'Aureum', cli: 'Claude Code' },
  igneo: { nombre: 'Igneo', cli: 'Codex' },
}
