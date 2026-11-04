import { Routes, Route } from "react-router-dom";
import Header from "./components/Header";
import BottomNav from "./components/BottomNav";
import Home from "./pages/Home";
import Laws from "./pages/Laws";
import LeyDetail from "./pages/LeyDetail";
import Privacy from "./pages/Privacy";
import Contact from "./pages/Contact";
import About from "./pages/About";
import Legisladores from "./pages/Legisladores";
import LegisladorDetail from "./pages/LegisladorDetail";
import Proyectos from "./pages/Proyectos";
import Noticias from "./pages/Noticias";
import ProyectoDetail from "./pages/ProyectoDetail";
import CookieBanner from "./components/CookieBanner";
import Estadisticas from "./pages/Estadisticas";

export default function App() {
  return (
    <>
      <Header />
      <Routes>
        <Route path="/" element={<Home />} />
        <Route path="/leyes" element={<Laws />} />
        <Route path="/ley/:id" element={<LeyDetail />} />
        <Route path="/privacidad" element={<Privacy />} />
        <Route path="/contacto" element={<Contact />} />
        <Route path="/sobre-nosotros" element={<About />} />
        <Route path="/legisladores" element={<Legisladores />} />
        <Route path="/legislador/:id" element={<LegisladorDetail />} />
        <Route path="/proyectos" element={<Proyectos />} />
        <Route path="/proyecto/:id" element={<ProyectoDetail />} />
        <Route path="/noticias" element={<Noticias />} />
        <Route path="/estadisticas" element={<Estadisticas />} />
      </Routes>
      <BottomNav />
      <CookieBanner />
    </>
  );
}
