import { useState, useEffect } from 'react'
import { useNavigate, useLocation, NavLink } from 'react-router-dom'

export default function Header() {
  const navigate = useNavigate()
  const location = useLocation()
  const [searchOpen, setSearchOpen] = useState(false)
  const [searchTerm, setSearchTerm] = useState('')
  const [darkMode, setDarkMode] = useState(() => localStorage.getItem('theme') === 'dark')

  useEffect(() => {
    if (darkMode) {
      document.body.classList.add('dark')
      localStorage.setItem('theme', 'dark')
    } else {
      document.body.classList.remove('dark')
      localStorage.setItem('theme', 'light')
    }
  }, [darkMode])

  useEffect(() => {
    if (!location.pathname.startsWith('/leyes')) {
      setSearchTerm('')
      setSearchOpen(false)
    }
  }, [location.pathname])

  const handleSearchChange = (e) => {
    const val = e.target.value
    setSearchTerm(val)
    if (val.trim()) {
      navigate(`/leyes?q=${encodeURIComponent(val.trim())}`)
    } else {
      navigate('/leyes')
    }
  }

  const handleSearchToggle = () => {
    if (searchOpen) {
      setSearchTerm('')
      navigate(location.pathname.startsWith('/leyes') ? '/leyes' : location.pathname)
    } else {
      if (!location.pathname.startsWith('/leyes')) {
        navigate('/leyes')
      }
    }
    setSearchOpen(!searchOpen)
  }

  return (
    <header className="header">
      <div style={{display:'flex', alignItems:'center', justifyContent:'space-between', width:'100%', maxWidth:'1200px', margin:'0 auto', gap:'12px'}}>
        
        {/* Logo */}
        {!searchOpen && (
          <div className="header-logo" onClick={() => navigate('/')} style={{cursor:'pointer', flexShrink:0}}>
            <div className="logo-icon">DI</div>
            <span className="logo-text">Donnie <span>Informs</span></span>
          </div>
        )}

        {/* Search input */}
        {searchOpen && (
          <input
            autoFocus
            type="text"
            value={searchTerm}
            onChange={handleSearchChange}
            placeholder="Buscar leyes..."
            style={{
              flex: 1,
              border: '2px solid var(--primary)',
              padding: '8px 14px',
              fontSize: '15px',
              fontFamily: "'Public Sans', sans-serif",
              fontWeight: '600',
              background: 'var(--card-bg)',
              color: 'var(--text)',
              outline: 'none',
            }}
          />
        )}

        {/* Desktop nav */}
        {!searchOpen && (
          <nav className="header-nav" style={{display:'none'}}>
            <NavLink to="/" className={({isActive}) => `header-nav-link${isActive ? ' active' : ''}`} end>Inicio</NavLink>
            <NavLink to="/leyes" className={({isActive}) => `header-nav-link${isActive ? ' active' : ''}`}>Leyes</NavLink>
            <NavLink to="/legisladores" className={({isActive}) => `header-nav-link${isActive ? ' active' : ''}`}>Legisladores</NavLink>
            <NavLink to="/proyectos" className={({isActive}) => `header-nav-link${isActive ? ' active' : ''}`}>Proyectos</NavLink>
            <NavLink to="/noticias" className={({isActive}) => `header-nav-link${isActive ? ' active' : ''}`}>Noticias</NavLink>
            {/* CAMBIADO: /watch → /estadisticas */}
            <NavLink to="/estadisticas" className={({isActive}) => `header-nav-link${isActive ? ' active' : ''}`}>Estadísticas</NavLink>
          </nav>
        )}

        {/* Actions */}
        <div style={{display:'flex', alignItems:'center', gap:'4px', flexShrink:0}}>
          <button
            className="header-search"
            onClick={() => setDarkMode(!darkMode)}
            title={darkMode ? 'Modo claro' : 'Modo oscuro'}
          >
            <span className="material-symbols-outlined">
              {darkMode ? 'light_mode' : 'dark_mode'}
            </span>
          </button>

          <button className="header-search" onClick={handleSearchToggle}>
            <span className="material-symbols-outlined">
              {searchOpen ? 'close' : 'search'}
            </span>
          </button>
        </div>

      </div>
    </header>
  )
}
