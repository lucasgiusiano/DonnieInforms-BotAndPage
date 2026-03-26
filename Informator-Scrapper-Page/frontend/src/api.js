const API_BASE = import.meta.env.VITE_API_URL || '/api'

export async function getLeyes(limite = 20, offset = 0, categoria = null) {
  let url = `${API_BASE}/leyes?limite=${limite}&offset=${offset}`
  if (categoria) url += `&categoria=${encodeURIComponent(categoria)}`
  const res = await fetch(url)
  if (!res.ok) throw new Error('Error cargando leyes')
  return res.json()
}

export async function getLeyesRecientes(limite = 5) {
  const res = await fetch(`${API_BASE}/leyes/recientes?limite=${limite}`)
  if (!res.ok) throw new Error('Error cargando leyes recientes')
  return res.json()
}

export async function getLey(id) {
  const res = await fetch(`${API_BASE}/leyes/${id}`)
  if (!res.ok) throw new Error('Ley no encontrada')
  return res.json()
}

export async function getEstadisticas() {
  const res = await fetch(`${API_BASE}/estadisticas`)
  if (!res.ok) throw new Error('Error cargando estadísticas')
  return res.json()
}

export async function getCategorias() {
  const res = await fetch(`${API_BASE}/categorias`)
  if (!res.ok) throw new Error('Error cargando categorías')
  return res.json()
}
