"use client";

import { useEffect, useMemo, useState } from "react";
import type { FormEvent } from "react";

type Draft = {
  id: number;
  name: string;
  status: string;
  zones: string[];
  duration_days: number;
  budget_cop?: number;
  campaign_type?: string;
  created_at?: string;
};
type DashboardSummary = { total_campaigns: number; draft_campaigns: number; pending_review: number; approved_campaigns: number; changes_requested: number; planned_budget_cop: number };
type CampaignForm = {
  name: string; campaign_type: string; budget_cop: string; duration_days: string;
  whatsapp_number: string; zones: string[]; property_context: string;
  primary_text: string; headline: string;
};

const API = process.env.NEXT_PUBLIC_API_URL?.replace(/\/$/, "") || (process.env.NODE_ENV === "development" ? "http://localhost:8000" : "");
const STORAGE_KEY = "inmopilot.drafts.v1";
const ONBOARDING_KEY = "inmopilot.onboarding.done";
const areas = ["El Poblado", "Envigado", "Sabaneta", "Itagüí", "La Estrella", "San Antonio de Prado"];
const types = [
  ["property_sale", "Venta de propiedad"], ["property_rent", "Arriendo"],
  ["owner_acquisition", "Captar propietarios"], ["brand", "Reconocimiento de marca"],
];
const steps = [
  { eyebrow: "01 · TU ESPACIO", title: "Bienvenido a Sectora Studio", body: "Un centro de operaciones para planificar marketing inmobiliario, ordenar campañas y convertir conversaciones en oportunidades reales.", detail: "Este recorrido dura menos de dos minutos. Puedes saltarlo ahora y retomarlo cuando quieras.", icon: "✳" },
  { eyebrow: "02 · OBJETIVO", title: "Empieza por el resultado", body: "Elige qué quieres conseguir: vender, alquilar, captar propiedades o fortalecer tu marca.", detail: "No optimizamos solo por clics: el objetivo es conectar la inversión con consultas útiles, visitas y operaciones.", icon: "◎" },
  { eyebrow: "03 · INVERSIÓN", title: "Define un presupuesto consciente", body: "Cada campaña tiene su propio presupuesto y duración. Sectora Studio calcula una referencia diaria para ayudarte a planificar.", detail: "El presupuesto es una propuesta de planificación. Nunca se cobra ni se activa automáticamente.", icon: "↗" },
  { eyebrow: "04 · REVISIÓN", title: "La calidad va antes que el lanzamiento", body: "Revisa datos del inmueble, zonas, textos y políticas aplicables antes de enviar una campaña a revisión.", detail: "Los anuncios de vivienda pueden estar sujetos a reglas especiales de Meta. La aprobación humana es obligatoria.", icon: "✓" },
  { eyebrow: "05 · CONTROL", title: "Tú mantienes el control", body: "Prepara borradores, compártelos con tu equipo y registra qué sucede después de cada conversación.", detail: "La conexión y publicación en Meta están desactivadas en esta versión. No se publicará nada sin una integración segura y una aprobación explícita.", icon: "⌁" },
];
const money = (n: number) => new Intl.NumberFormat("es-CO", { style: "currency", currency: "COP", maximumFractionDigits: 0 }).format(n);
const readLocal = (): Draft[] => {
  try { return JSON.parse(localStorage.getItem(STORAGE_KEY) || "[]") as Draft[]; } catch { return []; }
};

export default function Home() {
  const [drafts, setDrafts] = useState<Draft[]>([]);
  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [searchTerm, setSearchTerm] = useState("");
  const [statusFilter, setStatusFilter] = useState("all");
  const [api, setApi] = useState<"loading" | "online" | "offline" | "demo">("loading");
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState("");
  const [onboardingOpen, setOnboardingOpen] = useState(false);
  const [step, setStep] = useState(0);
  const [f, setF] = useState<CampaignForm>({
    name: "Campaña inmobiliaria de la semana", campaign_type: "property_sale",
    budget_cop: "250000", duration_days: "7", whatsapp_number: "+57",
    zones: ["Envigado"], property_context: "",
    primary_text: "Conoce esta oportunidad inmobiliaria. Escríbenos por WhatsApp para recibir información y coordinar una visita.",
    headline: "Conoce tu próximo hogar",
  });

  const pending = summary?.pending_review ?? drafts.filter(d => d.status === "pending_review").length;
  const totalBudget = summary?.planned_budget_cop ?? drafts.reduce((sum, d) => sum + (d.budget_cop || 0), 0);
  const totalCampaigns = summary?.total_campaigns ?? drafts.length;
  const visibleDrafts = useMemo(() => drafts.filter(draft => {
    const matchesSearch = (draft.name + " " + draft.zones.join(" ")).toLowerCase().includes(searchTerm.toLowerCase());
    const matchesStatus = statusFilter === "all" || draft.status === statusFilter;
    return matchesSearch && matchesStatus;
  }), [drafts, searchTerm, statusFilter]);

  function persistLocal(items: Draft[]) {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(items));
    setDrafts(items);
  }
  async function load() {
    if (!API) { setDrafts(readLocal()); setSummary(null); setApi("demo"); return; }
    try {
      const [health, response, summaryResponse] = await Promise.all([fetch(API + "/health"), fetch(API + "/api/campaigns"), fetch(API + "/api/dashboard/summary")]);
      if (!health.ok || !response.ok || !summaryResponse.ok) throw new Error("API unavailable");
      const data = await response.json() as Draft[];
      const totals = await summaryResponse.json() as DashboardSummary;
      setDrafts(data);
      setSummary(totals);
      setApi("online");
    } catch {
      setDrafts(readLocal());
      setSummary(null);
      setApi("offline");
    }
  }
  useEffect(() => {
    void load();
    if (!localStorage.getItem(ONBOARDING_KEY)) setOnboardingOpen(true);
  }, []);

  function finishOnboarding() {
    localStorage.setItem(ONBOARDING_KEY, "yes");
    setOnboardingOpen(false);
    setStep(0);
  }
  function toggleZone(zone: string) {
    setF(current => ({ ...current, zones: current.zones.includes(zone) ? current.zones.filter(x => x !== zone) : [...current.zones, zone] }));
  }
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true); setNotice("");
    const payload = { ...f, budget_cop: Number(f.budget_cop), duration_days: Number(f.duration_days) };
    try {
      if (api === "online") {
        const response = await fetch(API + "/api/campaigns/drafts", {
          method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload),
        });
        const data = await response.json();
        if (!response.ok) throw new Error(data.detail?.[0]?.msg || data.detail || "No se pudo guardar el borrador.");
        setNotice("Borrador guardado en el espacio de trabajo. Todavía no se ha enviado ni publicado.");
        await load();
      } else {
        const items = readLocal();
        const draft: Draft = { ...payload, id: Date.now(), status: "draft" };
        persistLocal([draft, ...items]);
        setNotice(api === "demo" ? "Borrador guardado en este navegador. Configura NEXT_PUBLIC_API_URL para conectar un backend compartido." : "Borrador guardado en este navegador. Conecta el servidor para compartirlo con tu equipo.");
      }
      setF(current => ({ ...current, name: "Campaña inmobiliaria de la semana", property_context: "" }));
    } catch (error) {
      setNotice(error instanceof Error ? error.message : "No pudimos guardar el borrador.");
    } finally { setBusy(false); }
  }
  async function requestReview(draft: Draft) {
    setNotice("");
    if (api === "online") {
      try {
        const response = await fetch(API + "/api/campaigns/" + draft.id + "/request-review", { method: "POST" });
        const result = await response.json();
        if (!response.ok) throw new Error(result.detail || "No se pudo enviar a revisión.");
        setNotice("Borrador enviado a revisión. Esto no publica anuncios.");
        await load();
      } catch (error) { setNotice(error instanceof Error ? error.message : "Error al solicitar revisión."); }
    } else {
      persistLocal(readLocal().map(item => item.id === draft.id ? { ...item, status: "pending_review" } : item));
      setNotice("Marcado como pendiente de revisión en este navegador. No se ha publicado.");
    }
  }

  return (
    <main className="app-shell">
      <aside className="sidebar">
        <a className="brand" href="#" aria-label="Sectora Studio inicio"><span className="brand-mark">s</span><span>sectora<span className="brand-light">studio</span><small>MARKETING OPERATIONS</small></span></a>
        <div className="workspace-card"><span className="overline">ESPACIO DE TRABAJO</span><strong>Inmobiliaria Restrepo</strong><span>Colombia <i>·</i> COP</span></div>
        <nav className="side-nav" aria-label="Navegación principal">
          <a className="nav-link active" href="#inicio"><span>⌂</span> Resumen</a>
          <a className="nav-link" href="#crear"><span>＋</span> Nueva campaña</a>
          <a className="nav-link" href="#actividad"><span>▤</span> Borradores <em>{drafts.length}</em></a>
          <a className="nav-link" href="#control"><span>◷</span> Centro de control</a>
        </nav>
        <div className="sidebar-bottom"><div className="help-card"><span>¿Primera vez aquí?</span><p>Aprende a preparar tu primera campaña.</p><button onClick={() => { setStep(0); setOnboardingOpen(true); }}>Ver guía rápida ↗</button></div><div className="profile"><span className="avatar">IR</span><span><strong>Equipo Restrepo</strong><small>Espacio de trabajo</small></span><span className="profile-dots">···</span></div></div>
      </aside>

      <section className="main-area" id="inicio">
        <header className="topbar"><div className="breadcrumbs">ESPACIO DE TRABAJO <span>/</span> RESUMEN</div><div className="top-actions"><span className={"connection " + (api === "online" ? "connected" : "")}><i />{api === "loading" ? "Conectando…" : api === "online" ? "Servidor conectado" : api === "demo" ? "Demostración local" : "API no disponible"}</span><button className="icon-button" aria-label="Actualizar campañas" title="Actualizar campañas" onClick={() => void load()}>↻</button><button className="icon-button" aria-label="Abrir guía de inicio" onClick={() => { setStep(0); setOnboardingOpen(true); }}>?</button><span className="top-avatar">IR</span></div></header>
        <section className="welcome"><div><span className="eyebrow">MARTES · TU CENTRO DE CRECIMIENTO</span><h1>Las buenas campañas<br /><em>empiezan con claridad.</em></h1><p>Planifica con intención. Revisa con criterio. Convierte consultas en oportunidades.</p></div><div className="welcome-art" aria-hidden="true"><div className="orbit orbit-one" /><div className="orbit orbit-two" /><div className="art-core">i<span>+</span></div><div className="art-dot dot-one" /><div className="art-dot dot-two" /><div className="art-dot dot-three" /></div></section>

        <section className="stats-grid" aria-label="Resumen de actividad">
          <article className="stat-card"><span className="stat-icon green">↗</span><div><small>CAMPAÑAS CREADAS</small><strong>{totalCampaigns.toString().padStart(2, "0")}</strong><span>En tu espacio de trabajo</span></div><b className="stat-decoration">01</b></article>
          <article className="stat-card"><span className="stat-icon sand">◷</span><div><small>PENDIENTES DE REVISIÓN</small><strong>{pending.toString().padStart(2, "0")}</strong><span>Esperan una mirada del equipo</span></div><b className="stat-decoration">02</b></article>
          <article className="stat-card"><span className="stat-icon lilac">$</span><div><small>PRESUPUESTO PLANIFICADO</small><strong>{money(totalBudget)}</strong><span>Suma de borradores registrados</span></div><b className="stat-decoration">03</b></article>
        </section>

        <div className="content-grid">
          <section className="surface campaign-surface" id="crear">
            <div className="section-heading"><div><span className="eyebrow">CONSTRUYE CON INTENCIÓN <b>01 / 03</b></span><h2>Prepara tu próxima campaña</h2><p>Cuéntanos qué quieres conseguir. Nosotros te ayudamos a ordenar el plan.</p></div><span className="heading-symbol">✳</span></div>
            <form className="campaign-form" onSubmit={submit}>
              <label className="field">Nombre de la campaña<input required minLength={3} value={f.name} onChange={e => setF({ ...f, name: e.target.value })} placeholder="Ej. Apartamento en Envigado" /></label>
              <div className="field-row">
                <label className="field">¿Qué quieres lograr?<select value={f.campaign_type} onChange={e => setF({ ...f, campaign_type: e.target.value })}>{types.map(type => <option key={type[0]} value={type[0]}>{type[1]}</option>)}</select></label>
                <label className="field">Duración<select value={f.duration_days} onChange={e => setF({ ...f, duration_days: e.target.value })}>{[3, 5, 7, 10, 14, 21, 30].map(n => <option key={n} value={n}>{n} días</option>)}</select></label>
              </div>
              <label className="field">Presupuesto total <span className="field-hint">Define la inversión máxima para esta campaña.</span><div className="currency-input"><span>$</span><input type="number" min="10000" step="5000" value={f.budget_cop} onChange={e => setF({ ...f, budget_cop: e.target.value })} /><b>COP</b></div><small className="calculation">≈ {money((Number(f.budget_cop) || 0) / Math.max(1, Number(f.duration_days)))} por día</small></label>
              <fieldset className="field"><legend>¿En qué zonas quieres enfocarte?</legend><span className="field-hint">Puedes seleccionar más de una zona.</span><div className="zone-list">{areas.map(zone => <button type="button" key={zone} className={"zone-chip " + (f.zones.includes(zone) ? "chosen" : "")} onClick={() => toggleZone(zone)} aria-pressed={f.zones.includes(zone)}><span>{f.zones.includes(zone) ? "✓" : "+"}</span>{zone}</button>)}</div></fieldset>
              <div className="form-divider" />
              <div className="section-mini"><span>DETALLES DEL ANUNCIO</span><small>02 / 03</small></div>
              <label className="field">WhatsApp de contacto<input required value={f.whatsapp_number} onChange={e => setF({ ...f, whatsapp_number: e.target.value })} placeholder="+57 300 000 0000" /></label>
              <label className="field">Información del inmueble o servicio <span className="field-hint">Incluye solo datos comprobados: ubicación, área, habitaciones, precio y condiciones.</span><textarea rows={3} value={f.property_context} onChange={e => setF({ ...f, property_context: e.target.value })} placeholder="Apartamento de 82 m², 3 habitaciones, cerca de…"/></label>
              <label className="field">Texto principal<textarea rows={4} minLength={20} required value={f.primary_text} onChange={e => setF({ ...f, primary_text: e.target.value })} /></label>
              <label className="field">Título del anuncio<input required minLength={5} maxLength={80} value={f.headline} onChange={e => setF({ ...f, headline: e.target.value })} /></label>
              {notice && <div className="notice" role="status">{notice}</div>}
              <div className="form-footer"><span><i>●</i> Tu campaña se guardará como borrador.</span><button className="button-primary" disabled={busy || !f.zones.length}>{busy ? "Guardando…" : "Guardar borrador"} <span>→</span></button></div>
              <p className="legal-note">No se realiza ningún cobro ni publicación. La activación requiere revisión y aprobación humana.</p>
            </form>
          </section>

          <aside className="right-column">
            <section className="surface control-card" id="control"><div className="section-heading compact"><div><span className="eyebrow">ANTES DE PUBLICAR</span><h2>Tu centro de control</h2></div><span className="control-lock">⌑</span></div><p className="support-copy">Cada campaña pasa por controles antes de convertirse en una inversión activa.</p><div className="control-list"><div className="control-item done"><span>✓</span><div><strong>Brief de campaña</strong><small>Objetivo, inversión y zonas definidas.</small></div><b>LISTO</b></div><div className="control-item"><span>2</span><div><strong>Validación del anuncio</strong><small>Datos, textos y políticas de vivienda.</small></div><b>PENDIENTE</b></div><div className="control-item"><span>3</span><div><strong>Revisión del equipo</strong><small>Una persona debe aprobar la propuesta.</small></div><b>PENDIENTE</b></div><div className="control-item"><span>4</span><div><strong>Conexión con Meta</strong><small>Se habilitará con permisos seguros.</small></div><b>NO CONECTADO</b></div></div><div className="control-foot"><span className="shield">◇</span><span><strong>Control humano siempre.</strong><small>La publicación automática está desactivada.</small></span></div></section>
            <section className="insight-card"><span className="eyebrow">UNA IDEA PARA CRECER <b>✳</b></span><h3>No cuentes solo conversaciones.<br/><em>Cuenta oportunidades.</em></h3><p>Registra cuántas consultas califican, cuántas visitas se agendan y cuáles avanzan a una oferta. Ahí aparece el verdadero retorno.</p><span className="insight-signature">SECTORA STUDIO <i>·</i> VISIÓN COMERCIAL</span></section>
            <section className="surface activity-card" id="actividad"><div className="activity-title"><div><span className="eyebrow">TU TRABAJO RECIENTE</span><h2>Campañas y borradores</h2></div><span className="count-pill">{totalCampaigns}</span></div><div className="draft-tools"><input aria-label="Buscar campañas" placeholder="Buscar por nombre o zona…" value={searchTerm} onChange={event => setSearchTerm(event.target.value)} /><select aria-label="Filtrar por estado" value={statusFilter} onChange={event => setStatusFilter(event.target.value)}><option value="all">Todos los estados</option><option value="draft">Borradores</option><option value="pending_review">En revisión</option><option value="approved">Aprobadas</option><option value="changes_requested">Con cambios</option></select></div>{drafts.length === 0 ? <div className="empty-state"><span>＋</span><strong>Tu primera campaña empieza aquí.</strong><p>Completa el formulario y guarda un borrador para comenzar.</p></div> : <div className="draft-list">{visibleDrafts.slice(0, 8).map(draft => <article className="draft-row" key={draft.id}><span className="draft-icon">▤</span><div className="draft-info"><strong>{draft.name}</strong><small>{draft.zones.join(" · ")} · {draft.duration_days} días</small></div><span className={"status-pill " + (draft.status === "pending_review" || draft.status === "approved" ? "review" : draft.status === "changes_requested" ? "changes" : "")}>{draft.status === "pending_review" ? "En revisión" : draft.status === "approved" ? "Aprobada" : draft.status === "changes_requested" ? "Cambios solicitados" : "Borrador"}</span>{draft.status === "draft" && <button className="review-button" onClick={() => void requestReview(draft)} title="Enviar a revisión" aria-label={"Enviar " + draft.name + " a revisión"}>→</button>}</article>)}</div>}{drafts.length > 0 && visibleDrafts.length === 0 && <p className="filter-empty">No encontramos campañas con esos filtros.</p>}</section>
          </aside>
        </div>
        <footer className="app-footer"><a className="footer-brand" href="#">sectora<span>studio</span></a><span>Marketing inmobiliario, con criterio comercial.</span><span>Vista previa · v0.2</span></footer>
      </section>

      {onboardingOpen && <div className="onboarding-backdrop" role="presentation"><section className="onboarding-modal" role="dialog" aria-modal="true" aria-labelledby="onboarding-title"><div className="onboarding-top"><span className="brand-mini"><span className="brand-mark">s</span> sectora<span>studio</span></span><button className="skip-button" onClick={finishOnboarding}>Saltar guía <span>×</span></button></div><div className="onboarding-progress" aria-label={"Paso " + (step + 1) + " de " + steps.length}>{steps.map((item, index) => <span key={item.eyebrow} className={index <= step ? "progress-active" : ""} />)}</div><div className="onboarding-content"><div className="onboarding-illustration"><span>{steps[step].icon}</span><i /><i /><i /></div><span className="eyebrow">{steps[step].eyebrow}</span><h2 id="onboarding-title">{steps[step].title}</h2><p>{steps[step].body}</p><div className="onboarding-detail"><span>✦</span>{steps[step].detail}</div></div><div className="onboarding-bottom"><span>{step + 1} <i>/</i> {steps.length}</span><div>{step > 0 && <button className="back-button" onClick={() => setStep(value => value - 1)}>Volver</button>}<button className="button-primary" onClick={() => step === steps.length - 1 ? finishOnboarding() : setStep(value => value + 1)}>{step === steps.length - 1 ? "Empezar a trabajar" : "Continuar"} <span>→</span></button></div></div></section></div>}
    </main>
  );
}
