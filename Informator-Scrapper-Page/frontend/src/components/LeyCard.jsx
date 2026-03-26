import { useNavigate } from 'react-router-dom'

const CATEGORY_ICONS = {
  'Economía': 'trending_up',
  'Social': 'people',
  'Política': 'account_balance',
  'Internacional': 'public',
  'Salud': 'health_and_safety',
  'Educación': 'school',
  'Medio Ambiente': 'eco',
  'Seguridad': 'shield',
  'Otros': 'article',
}

function getCategoryClass(cat) {
  const map = {
    'Economía': 'economia',
    'Social': 'social',
    'Política': 'politica',
    'Internacional': 'internacional',
    'Salud': 'salud',
    'Educación': 'educacion',
    'Medio Ambiente': 'medio-ambiente',
    'Seguridad': 'seguridad',
  }
  return map[cat] || ''
}

function formatDate(dateStr) {
  if (!dateStr) return ''
  const d = new Date(dateStr)
  return d.toLocaleDateString('es-UY', { day: 'numeric', month: 'short', year: 'numeric' })
}

export default function LeyCard({ ley }) {
  const navigate = useNavigate()
  const icon = CATEGORY_ICONS[ley.categoria] || 'article'

  return (
    <article className="card" onClick={() => navigate(`/ley/${ley.id}`)}>
      <div className="card-image-placeholder">
        <span className="material-symbols-outlined">{icon}</span>
      </div>
      <div className="card-body">
        <div className="card-meta">
          <span className={`badge ${getCategoryClass(ley.categoria)}`}>
            {ley.categoria}
          </span>
          <span className="card-date">{formatDate(ley.fecha)}</span>
        </div>
        <h3 className="card-title">{ley.titulo}</h3>
        <p className="card-excerpt">{ley.resumen_tweet}</p>
        <div className="card-tags">
          {ley.etiquetas?.map(tag => (
            <span key={tag} className="tag">{tag}</span>
          ))}
        </div>
        <div className="card-footer">
          <span className="approved-label">Aprobada: {formatDate(ley.fecha)}</span>
          <button className="btn-primary" onClick={e => { e.stopPropagation(); navigate(`/ley/${ley.id}`) }}>
            Leer más
            <span className="material-symbols-outlined" style={{fontSize:'16px'}}>arrow_forward</span>
          </button>
        </div>
      </div>
    </article>
  )
}
