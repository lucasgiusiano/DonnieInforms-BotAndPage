import { useState, useEffect } from "react";
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer,
  PieChart, Pie, Cell, Legend,
} from "recharts";
import {
  getEstadisticas,
  getAniosGasto,
  getPresupuestoPorOrganismo,
  getGastoPorArea,
  getComprasDirectas,
  getTopProveedores,
  getComprasPorTipo,
  getEgresosIntendencias,
} from "../api";
import Footer from "../components/Footer";

// ── Helpers ────────────────────────────────────────────────────────

function formatMiles(n) {
  if (!n) return "$0";
  if (n >= 1_000_000_000) return `$${(n / 1_000_000_000).toFixed(1)}M`;
  if (n >= 1_000_000) return `$${(n / 1_000_000).toFixed(0)}k`;
  return `$${n.toLocaleString("es-UY")}`;
}

function formatMillones(n) {
  if (!n) return "$0";
  return `$${(n / 1_000_000).toFixed(0)}M`;
}

const COLORES_PRIMARIOS = [
  "#003366", "#FFD700", "#1e5799", "#b45309", "#065f46",
  "#7c3aed", "#be185d", "#0369a1", "#92400e", "#166534",
  "#4338ca", "#b91c1c", "#0891b2", "#854d0e", "#14532d",
];

const TABS = [
  { id: "portal", label: "Portal", icon: "monitoring" },
  { id: "presupuesto", label: "Presupuesto", icon: "account_balance" },
  { id: "compras", label: "Compras", icon: "shopping_cart" },
  { id: "intendencias", label: "Intendencias", icon: "location_city" },
];

// ── Tooltip personalizado ──────────────────────────────────────────

function TooltipCustom({ active, payload, label, formatter }) {
  if (!active || !payload?.length) return null;
  return (
    <div style={{
      background: "var(--card-bg)", border: "2px solid var(--border)",
      padding: "10px 14px", fontSize: "13px", color: "var(--text)", maxWidth: "260px",
    }}>
      <p style={{ fontWeight: "700", marginBottom: "6px", lineHeight: "1.4" }}>{label}</p>
      {payload.map((p, i) => (
        <p key={i} style={{ color: p.color, margin: "2px 0" }}>
          {p.name}: {formatter ? formatter(p.value) : p.value}
        </p>
      ))}
    </div>
  );
}

// ── Sección: Portal (estadísticas de leyes) ────────────────────────

function SeccionPortal({ stats }) {
  if (!stats) return <div className="loading"><div className="loading-bar" />Cargando...</div>;

  const maxCat = Math.max(...stats.por_categoria.map((c) => c.cantidad));
  const maxMes = Math.max(...stats.por_mes.map((m) => m.cantidad));

  return (
    <div>
      <div className="stats-grid">
        <div className="stat-card">
          <div className="stat-number">{stats.total_leyes}</div>
          <div className="stat-label">Leyes analizadas</div>
        </div>
        <div className="stat-card">
          <div className="stat-number accent">{stats.leyes_este_mes}</div>
          <div className="stat-label">Este mes</div>
        </div>
        <div className="stat-card" style={{ gridColumn: "span 2" }}>
          <div style={{ fontSize: "13px", fontWeight: "700", color: "var(--text-muted)", textTransform: "uppercase", letterSpacing: "1px", marginBottom: "6px" }}>Categoría más activa</div>
          <div style={{ fontFamily: "'Bebas Neue', sans-serif", fontSize: "32px", color: "var(--primary)" }}>{stats.categoria_mas_activa}</div>
        </div>
      </div>

      <div className="chart-container">
        <div className="chart-title">
          <span className="material-symbols-outlined" style={{ fontSize: "18px" }}>bar_chart</span>
          Leyes por categoría
        </div>
        {stats.por_categoria.map((cat) => (
          <div key={cat.categoria} className="category-bar">
            <span className="category-bar-label">{cat.categoria}</span>
            <div className="category-bar-track">
              <div className="category-bar-fill" style={{ width: `${(cat.cantidad / maxCat) * 100}%` }} />
            </div>
            <span className="category-bar-count">{cat.cantidad}</span>
          </div>
        ))}
      </div>

      <div className="chart-container">
        <div className="chart-title">
          <span className="material-symbols-outlined" style={{ fontSize: "18px" }}>calendar_month</span>
          Actividad mensual
        </div>
        {stats.por_mes.map((mes) => (
          <div key={mes.mes} className="category-bar">
            <span className="category-bar-label">{mes.mes}</span>
            <div className="category-bar-track">
              <div className="category-bar-fill" style={{ width: `${(mes.cantidad / maxMes) * 100}%`, background: "#b45309" }} />
            </div>
            <span className="category-bar-count">{mes.cantidad}</span>
          </div>
        ))}
      </div>

      <div className="chart-container">
        <div className="chart-title">
          <span className="material-symbols-outlined" style={{ fontSize: "18px" }}>label</span>
          Temas más legislados
        </div>
        <div className="tags-cloud">
          {stats.etiquetas_frecuentes.map((item, i) => (
            <span key={item.etiqueta} className={`tag-cloud-item ${i < 3 ? "lg" : i > 6 ? "sm" : ""}`}>
              {item.etiqueta} ({item.cantidad})
            </span>
          ))}
        </div>
      </div>
    </div>
  );
}

// ── Sección: Presupuesto Nacional ─────────────────────────────────

function SeccionPresupuesto({ anio, setAnio, anios }) {
  const [organismos, setOrganismos] = useState([]);
  const [areas, setAreas] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!anio) return;
    setLoading(true);
    Promise.all([
      getPresupuestoPorOrganismo(anio),
      getGastoPorArea(anio),
    ]).then(([orgs, ars]) => {
      setOrganismos(orgs);
      setAreas(ars);
    }).catch(console.error)
      .finally(() => setLoading(false));
  }, [anio]);

  const totalCredito = organismos.reduce((s, o) => s + (o.credito || 0), 0);
  const totalEjecutado = organismos.reduce((s, o) => s + (o.ejecutado || 0), 0);
  const pctGlobal = totalCredito ? (totalEjecutado / totalCredito * 100).toFixed(1) : 0;

  // Top 10 para el gráfico
  const top10 = organismos.slice(0, 10).map(o => ({
    name: o.organismo.replace("Ministerio de ", "Min. ").replace("Ministerio del ", "Min. "),
    Crédito: Math.round(o.credito / 1_000_000),
    Ejecutado: Math.round(o.ejecutado / 1_000_000),
  }));

  return (
    <div>
      {/* Selector de año */}
      <div style={{ display: "flex", gap: "8px", flexWrap: "wrap", marginBottom: "20px" }}>
        {anios.map(a => (
          <button key={a} onClick={() => setAnio(a)}
            className={`filter-btn ${anio === a ? "active" : ""}`}>
            {a}
          </button>
        ))}
      </div>

      {loading ? (
        <div className="loading"><div className="loading-bar" />Cargando datos de presupuesto...</div>
      ) : organismos.length === 0 ? (
        <div style={{ textAlign: "center", padding: "40px", color: "var(--text-muted)" }}>
          <span className="material-symbols-outlined" style={{ fontSize: "48px", display: "block", marginBottom: "12px" }}>
            hourglass_empty
          </span>
          <p style={{ fontWeight: "700", fontSize: "14px" }}>
            Datos no disponibles todavía. El scraper corre el 1° de enero y agosto.
          </p>
          <p style={{ fontSize: "12px", marginTop: "8px" }}>
            Podés correrlo manualmente: <code>python3 /app/src/scraping/gasto_scraper.py</code>
          </p>
        </div>
      ) : (
        <>
          {/* KPIs globales */}
          <div className="stats-grid" style={{ marginBottom: "24px" }}>
            <div className="stat-card">
              <div className="stat-number" style={{ fontSize: "22px" }}>{formatMillones(totalCredito)}</div>
              <div className="stat-label">Presupuesto asignado {anio}</div>
            </div>
            <div className="stat-card">
              <div className="stat-number accent" style={{ fontSize: "22px" }}>{formatMillones(totalEjecutado)}</div>
              <div className="stat-label">Ejecutado</div>
            </div>
            <div className="stat-card" style={{ gridColumn: "span 2" }}>
              <div style={{ fontSize: "13px", fontWeight: "700", color: "var(--text-muted)", textTransform: "uppercase", letterSpacing: "1px", marginBottom: "6px" }}>
                Ejecución global
              </div>
              <div style={{ fontFamily: "'Bebas Neue', sans-serif", fontSize: "36px", color: "var(--primary)" }}>
                {pctGlobal}%
              </div>
              <div style={{ height: "8px", background: "var(--border)", borderRadius: "4px", marginTop: "8px" }}>
                <div style={{ height: "100%", width: `${pctGlobal}%`, background: "var(--primary)", borderRadius: "4px", transition: "width 0.6s ease" }} />
              </div>
            </div>
          </div>

          {/* Gráfico: top 10 organismos */}
          <div className="chart-container">
            <div className="chart-title">
              <span className="material-symbols-outlined" style={{ fontSize: "18px" }}>bar_chart</span>
              Top 10 organismos — crédito vs ejecutado (millones $)
            </div>
            <div style={{ width: "100%", height: 340 }}>
              <ResponsiveContainer>
                <BarChart data={top10} margin={{ top: 10, right: 10, left: 0, bottom: 80 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" />
                  <XAxis dataKey="name" tick={{ fontSize: 10, fill: "var(--text-muted)" }} angle={-35} textAnchor="end" interval={0} />
                  <YAxis tick={{ fontSize: 10, fill: "var(--text-muted)" }} tickFormatter={v => `$${v}M`} />
                  <Tooltip content={<TooltipCustom formatter={v => `$${v}M`} />} />
                  <Legend wrapperStyle={{ fontSize: "12px" }} />
                  <Bar dataKey="Crédito" fill="#003366" radius={[2, 2, 0, 0]} />
                  <Bar dataKey="Ejecutado" fill="#FFD700" radius={[2, 2, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          {/* Tabla completa */}
          <div className="chart-container">
            <div className="chart-title">
              <span className="material-symbols-outlined" style={{ fontSize: "18px" }}>table_chart</span>
              Todos los organismos — ejecución {anio}
            </div>
            <div style={{ overflowX: "auto" }}>
              <table style={{ width: "100%", borderCollapse: "collapse", fontSize: "13px" }}>
                <thead>
                  <tr style={{ borderBottom: "2px solid var(--primary)" }}>
                    <th style={{ textAlign: "left", padding: "8px 4px", color: "var(--text-muted)", fontWeight: "700", fontSize: "11px", textTransform: "uppercase" }}>Organismo</th>
                    <th style={{ textAlign: "right", padding: "8px 4px", color: "var(--text-muted)", fontWeight: "700", fontSize: "11px", textTransform: "uppercase" }}>Crédito</th>
                    <th style={{ textAlign: "right", padding: "8px 4px", color: "var(--text-muted)", fontWeight: "700", fontSize: "11px", textTransform: "uppercase" }}>Ejecutado</th>
                    <th style={{ textAlign: "right", padding: "8px 4px", color: "var(--text-muted)", fontWeight: "700", fontSize: "11px", textTransform: "uppercase" }}>% Ejec.</th>
                  </tr>
                </thead>
                <tbody>
                  {organismos.map((o, i) => (
                    <tr key={i} style={{ borderBottom: "1px solid var(--border)", background: i % 2 === 0 ? "transparent" : "var(--surface)" }}>
                      <td style={{ padding: "8px 4px", fontWeight: "600", color: "var(--text)" }}>{o.organismo}</td>
                      <td style={{ padding: "8px 4px", textAlign: "right", color: "var(--text-muted)" }}>{formatMillones(o.credito)}</td>
                      <td style={{ padding: "8px 4px", textAlign: "right", color: "var(--text)" }}>{formatMillones(o.ejecutado)}</td>
                      <td style={{ padding: "8px 4px", textAlign: "right" }}>
                        <span style={{
                          fontWeight: "700",
                          color: o.pct_ejecucion > 90 ? "#065f46" : o.pct_ejecucion < 30 ? "#b91c1c" : "var(--text)",
                        }}>
                          {o.pct_ejecucion}%
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          {/* Donut: distribución por área */}
          {areas.length > 0 && (
            <div className="chart-container">
              <div className="chart-title">
                <span className="material-symbols-outlined" style={{ fontSize: "18px" }}>donut_large</span>
                ¿En qué se gasta? — Distribución por área programática
              </div>
              <div style={{ width: "100%", height: 360 }}>
                <ResponsiveContainer>
                  <PieChart>
                    <Pie data={areas.slice(0, 10)} dataKey="credito" nameKey="area"
                      cx="50%" cy="50%" outerRadius={120} label={({ area, pct_del_total }) =>
                        pct_del_total > 3 ? `${pct_del_total}%` : ""}>
                      {areas.slice(0, 10).map((_, i) => (
                        <Cell key={i} fill={COLORES_PRIMARIOS[i % COLORES_PRIMARIOS.length]} />
                      ))}
                    </Pie>
                    <Tooltip formatter={(v) => formatMillones(v)} />
                    <Legend formatter={(v) => v.length > 28 ? v.slice(0, 28) + "..." : v}
                      wrapperStyle={{ fontSize: "11px" }} />
                  </PieChart>
                </ResponsiveContainer>
              </div>
            </div>
          )}
        </>
      )}

      <p style={{ fontSize: "11px", color: "var(--text-muted)", marginTop: "16px", lineHeight: "1.6" }}>
        Fuente: Portal de Transparencia Presupuestaria — OPP (opp.gub.uy). Datos preliminares para el año en curso.
        Los montos están en pesos corrientes (sin ajuste por inflación). Comparar años distintos requiere
        considerar que la inflación acumulada 2022–2025 supera el 40%.
      </p>
    </div>
  );
}

// ── Sección: Compras del Estado ────────────────────────────────────

function SeccionCompras({ anio, setAnio, anios }) {
  const [directas, setDirectas] = useState([]);
  const [proveedores, setProveedores] = useState([]);
  const [tipos, setTipos] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!anio) return;
    setLoading(true);
    Promise.all([
      getComprasDirectas(anio),
      getTopProveedores(anio),
      getComprasPorTipo(anio),
    ]).then(([cd, prov, tp]) => {
      setDirectas(cd);
      setProveedores(prov);
      setTipos(tp);
    }).catch(console.error)
      .finally(() => setLoading(false));
  }, [anio]);

  const totalCompras = tipos.reduce((s, t) => s + (t.monto_total || 0), 0);

  return (
    <div>
      <div style={{ display: "flex", gap: "8px", flexWrap: "wrap", marginBottom: "20px" }}>
        {anios.map(a => (
          <button key={a} onClick={() => setAnio(a)}
            className={`filter-btn ${anio === a ? "active" : ""}`}>
            {a}
          </button>
        ))}
      </div>

      {loading ? (
        <div className="loading"><div className="loading-bar" />Cargando datos de compras...</div>
      ) : tipos.length === 0 ? (
        <div style={{ textAlign: "center", padding: "40px", color: "var(--text-muted)" }}>
          <span className="material-symbols-outlined" style={{ fontSize: "48px", display: "block", marginBottom: "12px" }}>
            hourglass_empty
          </span>
          <p style={{ fontWeight: "700", fontSize: "14px" }}>
            Datos no disponibles todavía.
          </p>
          <p style={{ fontSize: "12px", marginTop: "8px" }}>
            Podés correrlo manualmente: <code>python3 /app/src/scraping/compras_scraper.py</code>
          </p>
        </div>
      ) : (
        <>
          {/* KPIs */}
          <div className="stats-grid" style={{ marginBottom: "24px" }}>
            <div className="stat-card">
              <div className="stat-number" style={{ fontSize: "20px" }}>{formatMillones(totalCompras)}</div>
              <div className="stat-label">Total adjudicado {anio}</div>
            </div>
            {tipos.map(t => (
              <div key={t.tipo} className="stat-card">
                <div className="stat-number accent" style={{ fontSize: "20px" }}>{formatMillones(t.monto_total)}</div>
                <div className="stat-label">{t.tipo}</div>
              </div>
            ))}
          </div>

          {/* Distribución por tipo */}
          {tipos.length > 0 && (
            <div className="chart-container">
              <div className="chart-title">
                <span className="material-symbols-outlined" style={{ fontSize: "18px" }}>donut_large</span>
                Compras directas vs licitaciones — {anio}
              </div>
              <div style={{ width: "100%", height: 300 }}>
                <ResponsiveContainer>
                  <PieChart>
                    <Pie data={tipos.map(t => ({ name: t.tipo, value: t.monto_total }))}
                      dataKey="value" nameKey="name" cx="50%" cy="50%" outerRadius={110}
                      label={({ name, percent }) => `${(percent * 100).toFixed(0)}%`}>
                      {tipos.map((_, i) => (
                        <Cell key={i} fill={COLORES_PRIMARIOS[i]} />
                      ))}
                    </Pie>
                    <Tooltip formatter={(v) => formatMillones(v)} />
                    <Legend wrapperStyle={{ fontSize: "12px" }} />
                  </PieChart>
                </ResponsiveContainer>
              </div>
            </div>
          )}

          {/* Ranking: organismos con más compras directas */}
          {directas.length > 0 && (
            <div className="chart-container">
              <div className="chart-title">
                <span className="material-symbols-outlined" style={{ fontSize: "18px" }}>receipt_long</span>
                Organismos con más compras directas (sin licitación)
              </div>
              {directas.map((d, i) => {
                const max = directas[0]?.monto_total || 1;
                return (
                  <div key={i} className="category-bar">
                    <span className="category-bar-label" style={{ fontSize: "12px" }}>
                      {d.organismo.length > 32 ? d.organismo.slice(0, 32) + "…" : d.organismo}
                    </span>
                    <div className="category-bar-track">
                      <div className="category-bar-fill" style={{ width: `${(d.monto_total / max) * 100}%`, background: "#b45309" }} />
                    </div>
                    <span className="category-bar-count">{formatMillones(d.monto_total)}</span>
                  </div>
                );
              })}
            </div>
          )}

          {/* Ranking: proveedores */}
          {proveedores.length > 0 && (
            <div className="chart-container">
              <div className="chart-title">
                <span className="material-symbols-outlined" style={{ fontSize: "18px" }}>business</span>
                Empresas que más facturaron al Estado — {anio}
              </div>
              <div style={{ overflowX: "auto" }}>
                <table style={{ width: "100%", borderCollapse: "collapse", fontSize: "13px" }}>
                  <thead>
                    <tr style={{ borderBottom: "2px solid var(--primary)" }}>
                      <th style={{ textAlign: "left", padding: "8px 4px", color: "var(--text-muted)", fontWeight: "700", fontSize: "11px", textTransform: "uppercase" }}>#</th>
                      <th style={{ textAlign: "left", padding: "8px 4px", color: "var(--text-muted)", fontWeight: "700", fontSize: "11px", textTransform: "uppercase" }}>Empresa</th>
                      <th style={{ textAlign: "right", padding: "8px 4px", color: "var(--text-muted)", fontWeight: "700", fontSize: "11px", textTransform: "uppercase" }}>Contratos</th>
                      <th style={{ textAlign: "right", padding: "8px 4px", color: "var(--text-muted)", fontWeight: "700", fontSize: "11px", textTransform: "uppercase" }}>Total</th>
                    </tr>
                  </thead>
                  <tbody>
                    {proveedores.map((p, i) => (
                      <tr key={i} style={{ borderBottom: "1px solid var(--border)", background: i % 2 === 0 ? "transparent" : "var(--surface)" }}>
                        <td style={{ padding: "8px 4px", color: "var(--text-muted)", fontWeight: "700" }}>{i + 1}</td>
                        <td style={{ padding: "8px 4px", fontWeight: "600" }}>
                          {p.proveedor}
                          {p.departamento && <span style={{ fontSize: "11px", color: "var(--text-muted)", marginLeft: "6px" }}>({p.departamento})</span>}
                        </td>
                        <td style={{ padding: "8px 4px", textAlign: "right", color: "var(--text-muted)" }}>{p.contratos}</td>
                        <td style={{ padding: "8px 4px", textAlign: "right", fontWeight: "700", color: "var(--primary)" }}>{formatMillones(p.monto_total)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </>
      )}

      <p style={{ fontSize: "11px", color: "var(--text-muted)", marginTop: "16px", lineHeight: "1.6" }}>
        Fuente: ARCE — Agencia Reguladora de Compras Estatales (catalogodatos.gub.uy). Formato OCDS.
        Los montos están en pesos uruguayos. Contratos originalmente en USD fueron convertidos
        usando la tasa de referencia del BCU vigente al momento del procesamiento.
      </p>
    </div>
  );
}

// ── Sección: Intendencias ─────────────────────────────────────────

function SeccionIntendencias() {
  const [anio, setAnio] = useState(null);
  const [datos, setDatos] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    getEgresosIntendencias(2022).then(d => {
      setDatos(d);
      setAnio(d.anio);
    }).catch(console.error).finally(() => setLoading(false));
  }, []);

  const cambiarAnio = (a) => {
    setAnio(a);
    setLoading(true);
    getEgresosIntendencias(a).then(setDatos).catch(console.error).finally(() => setLoading(false));
  };

  if (loading) return <div className="loading"><div className="loading-bar" />Cargando datos de intendencias...</div>;

  if (!datos || datos.departamentos.length === 0) {
    return (
      <div style={{ textAlign: "center", padding: "40px", color: "var(--text-muted)" }}>
        <span className="material-symbols-outlined" style={{ fontSize: "48px", display: "block", marginBottom: "12px" }}>
          hourglass_empty
        </span>
        <p style={{ fontWeight: "700", fontSize: "14px" }}>Datos no disponibles todavía.</p>
        <p style={{ fontSize: "12px", marginTop: "8px" }}>
          Correr manualmente: <code>python3 /app/src/scraping/intendencias_scraper.py</code>
        </p>
      </div>
    );
  }

  const deptos = datos.departamentos;
  const maxGasto = deptos[0]?.gasto_ejecutado || 1;

  const chartData = deptos.slice(0, 12).map(d => ({
    name: d.departamento,
    Ejecutado: Math.round(d.gasto_ejecutado / 1_000_000),
  }));

  return (
    <div>
      <div style={{ display: "flex", gap: "8px", flexWrap: "wrap", marginBottom: "20px" }}>
        {(datos.anios_disponibles || []).map(a => (
          <button key={a} onClick={() => cambiarAnio(a)}
            className={`filter-btn ${anio === a ? "active" : ""}`}>
            {a}
          </button>
        ))}
      </div>

      {/* Gráfico barras */}
      <div className="chart-container">
        <div className="chart-title">
          <span className="material-symbols-outlined" style={{ fontSize: "18px" }}>bar_chart</span>
          Gasto ejecutado por departamento — {anio} (millones $)
        </div>
        <div style={{ width: "100%", height: 320 }}>
          <ResponsiveContainer>
            <BarChart data={chartData} margin={{ top: 10, right: 10, left: 0, bottom: 60 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" />
              <XAxis dataKey="name" tick={{ fontSize: 10, fill: "var(--text-muted)" }} angle={-35} textAnchor="end" interval={0} />
              <YAxis tick={{ fontSize: 10, fill: "var(--text-muted)" }} tickFormatter={v => `$${v}M`} />
              <Tooltip content={<TooltipCustom formatter={v => `$${v}M`} />} />
              <Bar dataKey="Ejecutado" fill="#003366" radius={[2, 2, 0, 0]}>
                {chartData.map((_, i) => (
                  <Cell key={i} fill={COLORES_PRIMARIOS[i % COLORES_PRIMARIOS.length]} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Ranking completo */}
      <div className="chart-container">
        <div className="chart-title">
          <span className="material-symbols-outlined" style={{ fontSize: "18px" }}>format_list_numbered</span>
          Ranking completo — {anio}
        </div>
        {deptos.map((d, i) => (
          <div key={i} className="category-bar">
            <span className="category-bar-label">{d.departamento}</span>
            <div className="category-bar-track">
              <div className="category-bar-fill"
                style={{ width: `${(d.gasto_ejecutado / maxGasto) * 100}%`, background: COLORES_PRIMARIOS[i % COLORES_PRIMARIOS.length] }} />
            </div>
            <span className="category-bar-count">{formatMillones(d.gasto_ejecutado)}</span>
          </div>
        ))}
      </div>

      <p style={{ fontSize: "11px", color: "var(--text-muted)", marginTop: "16px", lineHeight: "1.6" }}>
        Fuente: OPP — Ingresos y Egresos de los Gobiernos Departamentales (catalogodatos.gub.uy). Datos hasta {Math.max(...(datos.anios_disponibles || [2022]))}.
      </p>
    </div>
  );
}

// ── Página principal ───────────────────────────────────────────────

export default function Estadisticas() {
  const [tabActiva, setTabActiva] = useState("portal");
  const [statsPortal, setStatsPortal] = useState(null);
  const [aniosGasto, setAniosGasto] = useState([]);
  const [anioPresupuesto, setAnioPresupuesto] = useState(null);
  const [anioCompras, setAnioCompras] = useState(null);

  useEffect(() => {
    // Cargar stats del portal
    import("../api").then(({ getEstadisticas, getAniosGasto }) => {
      getEstadisticas().then(setStatsPortal).catch(console.error);
      getAniosGasto().then(anios => {
        setAniosGasto(anios);
        if (anios.length > 0) {
          setAnioPresupuesto(anios[0]);
          setAnioCompras(anios[0]);
        }
      }).catch(() => {
        // Si no hay datos todavía, usar año actual como default
        const anioActual = new Date().getFullYear();
        setAnioPresupuesto(anioActual);
        setAnioCompras(anioActual);
      });
    });
  }, []);

  const Content = () => {
    switch (tabActiva) {
      case "portal":
        return <SeccionPortal stats={statsPortal} />;
      case "presupuesto":
        return <SeccionPresupuesto anio={anioPresupuesto} setAnio={setAnioPresupuesto} anios={aniosGasto.length ? aniosGasto : [new Date().getFullYear()]} />;
      case "compras":
        return <SeccionCompras anio={anioCompras} setAnio={setAnioCompras} anios={[2023, 2024, 2025]} />;
      case "intendencias":
        return <SeccionIntendencias />;
      default:
        return null;
    }
  };

  const TabBar = () => (
    <div className="filter-bar" style={{ marginBottom: "24px" }}>
      {TABS.map(tab => (
        <button key={tab.id}
          className={`filter-btn ${tabActiva === tab.id ? "active" : ""}`}
          onClick={() => setTabActiva(tab.id)}
          style={{ display: "flex", alignItems: "center", gap: "4px" }}>
          <span className="material-symbols-outlined" style={{ fontSize: "16px" }}>{tab.icon}</span>
          {tab.label}
        </button>
      ))}
    </div>
  );

  return (
    <>
      {/* Mobile */}
      <main className="main laws-mobile" style={{ paddingTop: "20px" }}>
        <h2 className="section-title" style={{ display: "flex" }}>
          <span className="material-symbols-outlined">monitoring</span>
          Estadísticas
        </h2>
        <TabBar />
        <Content />
      </main>

      {/* Desktop */}
      <div className="laws-desktop-layout">
        <div className="laws-sidebar">
          <div className="laws-sidebar-title">Secciones</div>
          <div className="laws-filter-vertical">
            {TABS.map(tab => (
              <button key={tab.id}
                className={`filter-btn ${tabActiva === tab.id ? "active" : ""}`}
                onClick={() => setTabActiva(tab.id)}
                style={{ display: "flex", alignItems: "center", gap: "6px", justifyContent: "flex-start" }}>
                <span className="material-symbols-outlined" style={{ fontSize: "16px" }}>{tab.icon}</span>
                {tab.label}
              </button>
            ))}
          </div>
        </div>

        <div style={{ paddingTop: "32px" }}>
          <h2 className="section-title">
            <span className="material-symbols-outlined">monitoring</span>
            Estadísticas
          </h2>
          <Content />
        </div>
      </div>

      <Footer />
    </>
  );
}
