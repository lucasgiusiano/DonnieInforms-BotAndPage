import { Routes, Route } from 'react-router-dom'
import Header from './components/Header'
import BottomNav from './components/BottomNav'
import Home from './pages/Home'
import Laws from './pages/Laws'
import Watch from './pages/Watch'
import LeyDetail from './pages/LeyDetail'
import Privacy from './pages/Privacy'
import Contact from './pages/Contact'
import About from './pages/About'

export default function App() {
  return (
    <>
      <Header />
      <Routes>
        <Route path="/" element={<Home />} />
        <Route path="/leyes" element={<Laws />} />
        <Route path="/watch" element={<Watch />} />
        <Route path="/ley/:id" element={<LeyDetail />} />
        <Route path="/privacidad" element={<Privacy />} />
        <Route path="/contacto" element={<Contact />} />
        <Route path="/sobre-nosotros" element={<About />} />
      </Routes>
      <BottomNav />
    </>
  )
}
