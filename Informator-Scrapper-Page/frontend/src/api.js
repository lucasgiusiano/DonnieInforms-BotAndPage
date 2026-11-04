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

export async function getLegisladores(camara = null, partido = null) {
  let url = `${API_BASE}/legisladores`
  const params = []
  if (camara) params.push(`camara=${encodeURIComponent(camara)}`)
  if (partido) params.push(`partido=${encodeURIComponent(partido)}`)
  if (params.length) url += '?' + params.join('&')
  const res = await fetch(url)
  if (!res.ok) throw new Error('Error cargando legisladores')
  return res.json()
}

export async function getLegislador(id) {
  const res = await fetch(`${API_BASE}/legisladores/${id}`)
  if (!res.ok) throw new Error('Legislador no encontrado')
  return res.json()
}

export async function getProyectos(estado = null, limite = 50, offset = 0) {
  let url = `${API_BASE}/proyectos?limite=${limite}&offset=${offset}`
  if (estado) url += `&estado=${encodeURIComponent(estado)}`
  const res = await fetch(url)
  if (!res.ok) throw new Error('Error cargando proyectos')
  return res.json()
}

export async function getProyecto(id) {
  const res = await fetch(`${API_BASE}/proyectos/${id}`)
  if (!res.ok) throw new Error('Proyecto no encontrado')
  return res.json()
}

export async function getNoticias(limite = 20, offset = 0, categoria = null) {
  let url = `${API_BASE}/noticias?limite=${limite}&offset=${offset}`
  if (categoria) url += `&categoria=${encodeURIComponent(categoria)}`
  const res = await fetch(url)
  if (!res.ok) throw new Error('Error cargando noticias')
  return res.json()
}

// ── Gasto público ─────────────────────────────────────────────────

export async function getAniosGasto() {
  const res = await fetch(`${API_BASE}/gasto/anios`)
  if (!res.ok) throw new Error('Error cargando años de gasto')
  return res.json()
}

export async function getPresupuestoPorOrganismo(anio) {
  const res = await fetch(`${API_BASE}/gasto/presupuesto?anio=${anio}`)
  if (!res.ok) throw new Error('Error cargando presupuesto')
  return res.json()
}

export async function getGastoPorArea(anio) {
  const res = await fetch(`${API_BASE}/gasto/areas?anio=${anio}`)
  if (!res.ok) throw new Error('Error cargando gasto por área')
  return res.json()
}

export async function getComprasDirectas(anio) {
  const res = await fetch(`${API_BASE}/gasto/compras/directas?anio=${anio}`)
  if (!res.ok) throw new Error('Error cargando compras directas')
  return res.json()
}

export async function getTopProveedores(anio) {
  const res = await fetch(`${API_BASE}/gasto/compras/proveedores?anio=${anio}`)
  if (!res.ok) throw new Error('Error cargando proveedores')
  return res.json()
}

export async function getComprasPorTipo(anio) {
  const res = await fetch(`${API_BASE}/gasto/compras/tipo?anio=${anio}`)
  if (!res.ok) throw new Error('Error cargando tipos de compra')
  return res.json()
}

export async function getEgresosIntendencias(anio) {
  const res = await fetch(`${API_BASE}/gasto/intendencias?anio=${anio}`)
  if (!res.ok) throw new Error('Error cargando datos de intendencias')
  return res.json()
}
