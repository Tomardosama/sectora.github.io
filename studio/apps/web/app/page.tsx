"use client";

import { useEffect, useMemo, useState } from "react";
import type { FormEvent } from "react";

type Role = "owner" | "admin" | "editor" | "reviewer";
type AgentOutput = { missing_information?: string[]; compliance_notes?: string[] };
type AgentResult = { agent_name?: string; method?: string; output?: AgentOutput };
type Draft = {
  id: number;
  name: string;
  status: string;
  zones: string[];
  duration_days: number;
  budget_cop?: number;
  campaign_type?: string;
  created_at?: string;
  headline?: string;
  primary_text?: string;
  source?: string;
  agent_output?: AgentResult | null;
};
type DashboardSummary = { total_campaigns: number; draft_campaigns: number; pending_review: number; approved_campaigns: number; changes_requested: number; planned_budget_cop: number };
type CampaignForm = {
  agent: string; name: string; campaign_type: string; budget_cop: string; duration_days: string;
  whatsapp_number: string; zones: string[]; property_context: string;
  primary_text: string; headline: string;
};
type Organization = { id: number; name: string; country: string; currency: string; role: Role };
type UserInfo = { id: number; name: string; email: string };
type Session = { csrf: string; user: UserInfo; organization: Organization; organizations: Organization[] };
type SessionPayload = { csrf_token: string; user: UserInfo; organization: Organization; organizations: Organization[] };
type AuthConfig = { signup_open: boolean; bootstrap_required: boolean };
type Member = { user_id: number; name: string; email: string; role: Role; created_at: string };
type Suggestion = { reply: string; needs_human: boolean; reason?: string; missing_information?: string[] };

// NEXT_PUBLIC_API_URL="/" significa que la API sirve esta misma web (producción): mismo origen, sin CORS.
const API_SETTING = process.env.NEXT_PUBLIC_API_URL || (process.env.NODE_ENV === "development" ? "http://localhost:8000" : "");
const HAS_API = API_SETTING !== "";
const API = API_SETTING === "/" ? "" : API_SETTING.replace(/\/$/, "");
const STORAGE_KEY = "inmopilot.drafts.v1";
const ONBOARDING_KEY = "inmopilot.onboarding.done";
// Solo se recuerda qué organización estaba abierta. La sesión vive en una cookie HttpOnly.
const ORG_KEY = "sectora.organization.v1";
const areas = ["El Poblado", "Envigado", "Sabaneta", "Itagüí", "La Estrella", "San Antonio de Prado"];
const types = [
  ["property_sale", "Venta de propiedad"], ["property_rent", "Arriendo"],
  ["owner_acquisition", "Captar propietarios"], ["brand", "Reconocimiento de marca"],
];
const agents = [
  ["manual", "Lo escribo yo"],
  ["ficha_propiedad", "Ficha de propiedad (IA)"],
  ["guion_video", "Guion de video de 30 s (IA)"],
];
const roleLabels: Record<Role, string> = { owner: "Dueño/a", admin: "Administración", editor: "Edición", reviewer: "Revisión" };
const EDIT_ROLES: Role[] = ["owner", "admin", "editor"];
const REVIEW_ROLES: Role[] = ["owner", "admin", "reviewer"];
const MANAGE_ROLES: Role[] = ["owner", "admin"];
const steps = [
  { eyebrow: "01 · TU ESPACIO", title: "Bienvenido a Sectora Studio", body: "Un centro de operaciones para planificar marketing inmobiliario, ordenar campañas y convertir conversaciones en oportunidades reales.", detail: "Este recorrido dura menos de dos minutos. Puedes saltarlo ahora y retomarlo cuando quieras.", icon: "✳" },
  { eyebrow: "02 · OBJETIVO", title: "Empieza por el resultado", body: "Elige qué quieres conseguir: vender, alquilar, captar propiedades o fortalecer tu marca.", detail: "No optimizamos solo por clics: el objetivo es conectar la inversión con consultas útiles, visitas y operaciones.", icon: "◎" },
  { eyebrow: "03 · AGENTES", title: "La IA escribe, tu equipo decide", body: "Los agentes de Sectora redactan fichas de propiedad y guiones de video a partir de los datos que cargas.", detail: "Nunca inventan precios ni medidas: si falta un dato, te lo marcan. Todo borrador generado pasa por revisión humana.", icon: "↗" },
  { eyebrow: "04 · REVISIÓN", title: "La calidad va antes que el lanzamiento", body: "Quien tiene rol de revisión aprueba o devuelve cada campaña, con nota y registro de quién lo hizo.", detail: "Los anuncios de vivienda pueden estar sujetos a reglas especiales de Meta. La aprobación humana es obligatoria.", icon: "✓" },
  { eyebrow: "05 · CONTROL", title: "Tú mantienes el control", body: "Cada organización ve solo sus campañas. Suma a tu equipo con el rol que corresponde a cada persona.", detail: "La conexión y publicación en Meta están desactivadas en esta versión. No se publicará nada sin una integración segura y una aprobación explícita.", icon: "⌁" },
];
const money = (n: number) => new Intl.NumberFormat("es-CO", { style: "currency", currency: "COP", maximumFractionDigits: 0 }).format(n);
const initials = (name: string) => name.split(/\s+/).filter(Boolean).slice(0, 2).map(part => part[0]?.toUpperCase()).join("") || "S";
const readLocal = (): Draft[] => {
  try { return JSON.parse(localStorage.getItem(STORAGE_KEY) || "[]") as Draft[]; } catch { return []; }
};
const readOrgId = (): number | null => {
  const value = Number(localStorage.getItem(ORG_KEY));
  return Number.isInteger(value) && value > 0 ? value : null;
};
const statusLabel = (status: string) => status === "pending_review" ? "En revisión" : status === "approved" ? "Aprobada" : status === "changes_requested" ? "Cambios solicitados" : "Borrador";
const agentLabel = (source?: string) => source === "agent:ficha_propiedad" ? "Ficha IA" : source === "agent:guion_video" ? "Guion IA" : "";

function errorMessage(data: unknown, fallback: string): string {
  const detail = (data as { detail?: unknown } | null)?.detail;
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) {
    const first = detail[0] as { msg?: string; loc?: string[] } | undefined;
    if (first?.msg) return first.msg.replace(/^Value error, /, "");
  }
  return fallback;
}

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
  const [session, setSession] = useState<Session | null>(null);
  const [authConfig, setAuthConfig] = useState<AuthConfig | null>(null);
  const [authMode, setAuthMode] = useState<"login" | "register" | "forgot" | "reset">("login");
  const [authInfo, setAuthInfo] = useState("");
  const [resetToken, setResetToken] = useState<string | null>(null);
  const [resetLink, setResetLink] = useState<{ name: string; url: string } | null>(null);
  const [passwordForm, setPasswordForm] = useState({ current: "", next: "", open: false });
  const [authForm, setAuthForm] = useState({ organization_name: "", name: "", email: "", password: "" });
  const [authError, setAuthError] = useState("");
  const [expanded, setExpanded] = useState<number | null>(null);
  const [reviewNote, setReviewNote] = useState("");
  const [members, setMembers] = useState<Member[]>([]);
  const [memberForm, setMemberForm] = useState({ name: "", email: "", role: "editor", password: "" });
  const [teamNotice, setTeamNotice] = useState("");
  const [inquiry, setInquiry] = useState({ text: "", campaign_id: "" });
  const [suggestion, setSuggestion] = useState<Suggestion | null>(null);
  const [replyNotice, setReplyNotice] = useState("");
  const [f, setF] = useState<CampaignForm>({
    agent: "manual",
    name: "Campaña inmobiliaria de la semana", campaign_type: "property_sale",
    budget_cop: "250000", duration_days: "7", whatsapp_number: "+57",
    zones: ["Envigado"], property_context: "",
    primary_text: "Conoce esta oportunidad inmobiliaria. Escríbenos por WhatsApp para recibir información y coordinar una visita.",
    headline: "Conoce tu próximo hogar",
  });

  const role = session?.organization.role;
  const needsAuth = api === "online" && (!session || resetToken !== null);
  const canEdit = !session || (role !== undefined && EDIT_ROLES.includes(role));
  const canReview = !!session && role !== undefined && REVIEW_ROLES.includes(role);
  const canManage = !!session && role !== undefined && MANAGE_ROLES.includes(role);
  const useAgent = api === "online" && f.agent !== "manual";
  const pending = summary?.pending_review ?? drafts.filter(d => d.status === "pending_review").length;
  const totalBudget = summary?.planned_budget_cop ?? drafts.reduce((sum, d) => sum + (d.budget_cop || 0), 0);
  const totalCampaigns = summary?.total_campaigns ?? drafts.length;
  const visibleDrafts = useMemo(() => drafts.filter(draft => {
    const matchesSearch = (draft.name + " " + draft.zones.join(" ")).toLowerCase().includes(searchTerm.toLowerCase());
    const matchesStatus = statusFilter === "all" || draft.status === statusFilter;
    return matchesSearch && matchesStatus;
  }), [drafts, searchTerm, statusFilter]);

  async function loadAuthConfig() {
    try {
      const response = await fetch(API + "/api/auth/config", { credentials: "include" });
      const config = await response.json() as AuthConfig;
      setAuthConfig(config);
      setAuthMode(mode => mode === "reset" || mode === "forgot" ? mode : config.bootstrap_required ? "register" : "login");
    } catch { setAuthConfig(null); }
  }

  function signOutLocal(message = "") {
    setSession(null);
    setDrafts([]); setSummary(null); setMembers([]); setSuggestion(null); setExpanded(null); setResetLink(null);
    setAuthError(message);
    void loadAuthConfig();
  }

  async function request<T>(path: string, init: RequestInit = {}, current: Session | null = session): Promise<T> {
    const headers: Record<string, string> = { "Content-Type": "application/json" };
    if (current) {
      headers["X-Organization-Id"] = String(current.organization.id);
      headers["X-CSRF-Token"] = current.csrf;
    }
    const response = await fetch(API + path, { ...init, headers, credentials: "include" });
    const data: unknown = await response.json().catch(() => null);
    if (response.status === 401 && current) {
      signOutLocal("Tu sesión expiró. Vuelve a iniciar sesión.");
      throw new Error("Tu sesión expiró. Vuelve a iniciar sesión.");
    }
    if (!response.ok) throw new Error(errorMessage(data, "No pudimos completar la acción."));
    return data as T;
  }

  function persistLocal(items: Draft[]) {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(items));
    setDrafts(items);
  }

  async function load(orgId: number | null = session?.organization.id ?? null): Promise<void> {
    if (!HAS_API) { setDrafts(readLocal()); setSummary(null); setApi("demo"); return; }
    try {
      const health = await fetch(API + "/health");
      if (!health.ok) throw new Error("API unavailable");
    } catch {
      setDrafts(readLocal()); setSummary(null); setApi("offline"); return;
    }
    setApi("online");
    let me: SessionPayload;
    try {
      const response = await fetch(API + "/api/auth/me", {
        credentials: "include",
        headers: orgId ? { "X-Organization-Id": String(orgId) } : {},
      });
      if (response.status === 401) { signOutLocal(); return; }
      if (response.status === 403 && orgId) { localStorage.removeItem(ORG_KEY); return load(null); }
      if (!response.ok) throw new Error("No pudimos cargar tu sesión.");
      me = await response.json() as SessionPayload;
    } catch (error) {
      setNotice(error instanceof Error ? error.message : "No pudimos cargar tu sesión."); return;
    }
    const fresh: Session = { csrf: me.csrf_token, user: me.user, organization: me.organization, organizations: me.organizations };
    setSession(fresh);
    localStorage.setItem(ORG_KEY, String(fresh.organization.id));
    try {
      const [items, totals, team] = await Promise.all([
        request<Draft[]>("/api/campaigns", {}, fresh),
        request<DashboardSummary>("/api/dashboard/summary", {}, fresh),
        request<Member[]>("/api/organization/members", {}, fresh),
      ]);
      setDrafts(items); setSummary(totals); setMembers(team);
    } catch (error) {
      setNotice(error instanceof Error ? error.message : "No pudimos cargar tu espacio de trabajo.");
    }
  }

  useEffect(() => {
    // Enlace de recuperación: el token llega en el fragmento (#reset=...), que el navegador no envía a ningún servidor.
    const match = window.location.hash.match(/^#reset=([\w-]{20,200})$/);
    if (match) { setResetToken(match[1]); setAuthMode("reset"); }
    void load(readOrgId());
    if (!localStorage.getItem(ONBOARDING_KEY)) setOnboardingOpen(true);
    // Solo al montar.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  function changeAuthMode(mode: "login" | "register" | "forgot") {
    setAuthMode(mode); setAuthError(""); setAuthInfo("");
  }

  async function submitAuth(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true); setAuthError(""); setAuthInfo("");
    try {
      if (authMode === "forgot") {
        const result = await request<{ message: string }>("/api/auth/password-reset/request", { method: "POST", body: JSON.stringify({ email: authForm.email }) }, null);
        setAuthInfo(result.message);
        return;
      }
      if (authMode === "reset") {
        const result = await request<{ message: string }>("/api/auth/password-reset/confirm", { method: "POST", body: JSON.stringify({ token: resetToken, password: authForm.password }) }, null);
        window.history.replaceState(null, "", window.location.pathname + window.location.search);
        setResetToken(null); setSession(null);
        setAuthForm(current => ({ ...current, password: "" }));
        setAuthMode("login"); setAuthInfo(result.message);
        return;
      }
      const body = authMode === "register"
        ? { organization_name: authForm.organization_name, name: authForm.name, email: authForm.email, password: authForm.password, country: "Colombia", currency: "COP" }
        : { email: authForm.email, password: authForm.password };
      const data = await request<SessionPayload>(authMode === "register" ? "/api/auth/register" : "/api/auth/login", { method: "POST", body: JSON.stringify(body) }, null);
      setAuthForm(current => ({ ...current, password: "" }));
      setNotice(authMode === "register" ? "Tu espacio de trabajo está listo. Suma a tu equipo desde la tarjeta Equipo." : "");
      await load(data.organization.id);
    } catch (error) {
      setAuthError(error instanceof Error ? error.message : "No pudimos completar la acción.");
    } finally { setBusy(false); }
  }

  async function logout() {
    if (session) { try { await request("/api/auth/logout", { method: "POST" }); } catch { /* la sesión se cierra igual en este navegador */ } }
    setNotice("");
    signOutLocal();
  }

  async function switchOrganization(id: number) {
    if (!session) return;
    setExpanded(null); setSuggestion(null); setResetLink(null);
    await load(id);
  }

  async function createResetLink(member: Member) {
    setTeamNotice(""); setResetLink(null);
    try {
      const result = await request<{ url: string }>(`/api/organization/members/${member.user_id}/reset-link`, { method: "POST" });
      setResetLink({ name: member.name, url: result.url });
    } catch (error) { setTeamNotice(error instanceof Error ? error.message : "No pudimos generar el enlace."); }
  }

  async function copyResetLink() {
    if (!resetLink) return;
    try { await navigator.clipboard.writeText(resetLink.url); setTeamNotice("Enlace copiado. Compártelo por un canal privado: vence en 60 minutos y sirve una sola vez."); }
    catch { setTeamNotice("No pudimos copiar automáticamente. Selecciona el enlace y cópialo."); }
  }

  async function changePassword(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setTeamNotice("");
    try {
      const result = await request<{ message: string }>("/api/auth/change-password", { method: "POST", body: JSON.stringify({ current_password: passwordForm.current, new_password: passwordForm.next }) });
      setTeamNotice(result.message);
      setPasswordForm({ current: "", next: "", open: false });
    } catch (error) { setTeamNotice(error instanceof Error ? error.message : "No pudimos cambiar la contraseña."); }
  }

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
    const { agent, primary_text, headline, ...base } = f;
    const brief = { ...base, budget_cop: Number(f.budget_cop), duration_days: Number(f.duration_days) };
    try {
      if (api === "online") {
        if (useAgent) {
          const draft = await request<Draft>("/api/campaigns/generate", { method: "POST", body: JSON.stringify({ ...brief, agent }) });
          const missing = draft.agent_output?.output?.missing_information ?? [];
          setNotice(`Borrador generado: «${draft.headline}». ` + (missing.length ? `Faltan datos: ${missing.join(", ")}. ` : "") + "Revísalo antes de enviarlo a revisión. No se publicó nada.");
          setExpanded(draft.id);
        } else {
          await request<Draft>("/api/campaigns/drafts", { method: "POST", body: JSON.stringify({ ...brief, primary_text, headline }) });
          setNotice("Borrador guardado en el espacio de trabajo. Todavía no se ha enviado ni publicado.");
        }
        await load();
      } else {
        const items = readLocal();
        const draft: Draft = { ...brief, primary_text, headline, id: Date.now(), status: "draft", source: "manual" };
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
        await request("/api/campaigns/" + draft.id + "/request-review", { method: "POST" });
        setNotice("Borrador enviado a revisión. Esto no publica anuncios.");
        await load();
      } catch (error) { setNotice(error instanceof Error ? error.message : "Error al solicitar revisión."); }
    } else {
      persistLocal(readLocal().map(item => item.id === draft.id ? { ...item, status: "pending_review" } : item));
      setNotice("Marcado como pendiente de revisión en este navegador. No se ha publicado.");
    }
  }
  async function decide(draft: Draft, decision: "approve" | "request_changes") {
    setNotice("");
    try {
      const result = await request<{ message: string }>("/api/campaigns/" + draft.id + "/review", { method: "POST", body: JSON.stringify({ decision, note: reviewNote }) });
      setNotice(result.message);
      setReviewNote("");
      await load();
    } catch (error) { setNotice(error instanceof Error ? error.message : "No pudimos registrar la decisión."); }
  }
  async function addMember(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setTeamNotice("");
    try {
      const member = await request<Member>("/api/organization/members", { method: "POST", body: JSON.stringify(memberForm) });
      setTeamNotice(`${member.name} ya es parte del equipo (${roleLabels[member.role]}). Comparte su contraseña temporal por un canal privado.`);
      setMemberForm({ name: "", email: "", role: "editor", password: "" });
      setMembers(await request<Member[]>("/api/organization/members"));
    } catch (error) { setTeamNotice(error instanceof Error ? error.message : "No pudimos sumar a esa persona."); }
  }
  async function suggestReply(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true); setReplyNotice(""); setSuggestion(null);
    try {
      const result = await request<{ suggestion: Suggestion }>("/api/inquiries/suggest-reply", {
        method: "POST",
        body: JSON.stringify({ inquiry: inquiry.text, campaign_id: inquiry.campaign_id ? Number(inquiry.campaign_id) : null }),
      });
      setSuggestion(result.suggestion);
    } catch (error) { setReplyNotice(error instanceof Error ? error.message : "No pudimos sugerir una respuesta."); }
    finally { setBusy(false); }
  }
  async function copySuggestion() {
    if (!suggestion) return;
    try { await navigator.clipboard.writeText(suggestion.reply); setReplyNotice("Respuesta copiada. Revísala y envíala tú desde WhatsApp."); }
    catch { setReplyNotice("No pudimos copiar automáticamente. Selecciona el texto y cópialo."); }
  }

  const orgName = session?.organization.name ?? "Inmobiliaria Restrepo";
  const orgMeta = session ? `${session.organization.country || "Colombia"}` : "Colombia";
  const orgCurrency = session?.organization.currency ?? "COP";
  const profileName = session?.user.name ?? "Equipo Restrepo";
  const profileRole = session && role ? roleLabels[role] : "Espacio de trabajo";

  return (
    <main className="app-shell">
      <aside className="sidebar">
        <a className="brand" href="#" aria-label="Sectora Studio inicio"><span className="brand-mark">s</span><span>sectora<span className="brand-light">studio</span><small>MARKETING OPERATIONS</small></span></a>
        <div className="workspace-card"><span className="overline">ESPACIO DE TRABAJO</span>{session && session.organizations.length > 1 ? <select className="org-switch" aria-label="Cambiar de organización" value={session.organization.id} onChange={event => void switchOrganization(Number(event.target.value))}>{session.organizations.map(org => <option key={org.id} value={org.id}>{org.name}</option>)}</select> : <strong>{orgName}</strong>}<span>{orgMeta} <i>·</i> {orgCurrency}</span></div>
        <nav className="side-nav" aria-label="Navegación principal">
          <a className="nav-link active" href="#inicio"><span>⌂</span> Resumen</a>
          <a className="nav-link" href="#crear"><span>＋</span> Nueva campaña</a>
          <a className="nav-link" href="#actividad"><span>▤</span> Borradores <em>{drafts.length}</em></a>
          {session && canEdit && <a className="nav-link" href="#consultas"><span>✉</span> Responder consultas</a>}
          {session && <a className="nav-link" href="#equipo"><span>◎</span> Equipo <em>{members.length}</em></a>}
          <a className="nav-link" href="#control"><span>◷</span> Centro de control</a>
        </nav>
        <div className="sidebar-bottom"><div className="help-card"><span>¿Primera vez aquí?</span><p>Aprende a preparar tu primera campaña.</p><button onClick={() => { setStep(0); setOnboardingOpen(true); }}>Ver guía rápida ↗</button></div><div className="profile"><span className="avatar">{initials(profileName)}</span><span><strong>{profileName}</strong><small>{profileRole}</small></span>{session ? <button className="logout-button" onClick={() => void logout()} title="Cerrar sesión">Salir</button> : <span className="profile-dots">···</span>}</div></div>
      </aside>

      <section className="main-area" id="inicio">
        <header className="topbar"><div className="breadcrumbs">{orgName.toUpperCase()} <span>/</span> RESUMEN</div><div className="top-actions"><span className={"connection " + (api === "online" ? "connected" : "")}><i />{api === "loading" ? "Conectando…" : api === "online" ? (session ? "Servidor conectado" : "Inicia sesión") : api === "demo" ? "Demostración local" : "API no disponible"}</span><button className="icon-button" aria-label="Actualizar campañas" title="Actualizar campañas" onClick={() => void load()}>↻</button><button className="icon-button" aria-label="Abrir guía de inicio" onClick={() => { setStep(0); setOnboardingOpen(true); }}>?</button>{session && <button className="icon-button" title="Cerrar sesión" onClick={() => void logout()}>Salir</button>}<span className="top-avatar">{initials(profileName)}</span></div></header>
        <section className="welcome"><div><span className="eyebrow">{session ? `HOLA, ${session.user.name.split(" ")[0].toUpperCase()} · TU CENTRO DE CRECIMIENTO` : "TU CENTRO DE CRECIMIENTO"}</span><h1>Las buenas campañas<br /><em>empiezan con claridad.</em></h1><p>Planifica con intención. Deja que los agentes redacten. Revisa con criterio.</p></div><div className="welcome-art" aria-hidden="true"><div className="orbit orbit-one" /><div className="orbit orbit-two" /><div className="art-core">s<span>+</span></div><div className="art-dot dot-one" /><div className="art-dot dot-two" /><div className="art-dot dot-three" /></div></section>

        <section className="stats-grid" aria-label="Resumen de actividad">
          <article className="stat-card"><span className="stat-icon green">↗</span><div><small>CAMPAÑAS CREADAS</small><strong>{totalCampaigns.toString().padStart(2, "0")}</strong><span>En tu espacio de trabajo</span></div><b className="stat-decoration">01</b></article>
          <article className="stat-card"><span className="stat-icon sand">◷</span><div><small>PENDIENTES DE REVISIÓN</small><strong>{pending.toString().padStart(2, "0")}</strong><span>Esperan una mirada del equipo</span></div><b className="stat-decoration">02</b></article>
          <article className="stat-card"><span className="stat-icon lilac">$</span><div><small>PRESUPUESTO PLANIFICADO</small><strong>{money(totalBudget)}</strong><span>Suma de borradores registrados</span></div><b className="stat-decoration">03</b></article>
        </section>

        <div className="content-grid">
          <section className="surface campaign-surface" id="crear">
            <div className="section-heading"><div><span className="eyebrow">CONSTRUYE CON INTENCIÓN <b>01 / 03</b></span><h2>Prepara tu próxima campaña</h2><p>Cuéntanos qué quieres conseguir. Un agente puede redactar el anuncio por ti.</p></div><span className="heading-symbol">✳</span></div>
            {!canEdit && <div className="notice" role="note">Tu rol es de revisión: puedes aprobar o devolver campañas, pero no crearlas.</div>}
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
              <label className="field">Información del inmueble o servicio <span className="field-hint">Incluye solo datos comprobados: ubicación, área, habitaciones, precio y condiciones. Los agentes no inventan lo que falta.</span><textarea rows={3} value={f.property_context} onChange={e => setF({ ...f, property_context: e.target.value })} placeholder="Apartamento de 82 m², 3 habitaciones, balcón. Precio COP 480.000.000"/></label>
              <label className="field">¿Quién redacta el anuncio?
                <select value={api === "online" ? f.agent : "manual"} disabled={api !== "online"} onChange={e => setF({ ...f, agent: e.target.value })}>{agents.map(agent => <option key={agent[0]} value={agent[0]}>{agent[1]}</option>)}</select>
                {api !== "online" && <span className="field-hint">La redacción con agentes necesita el servidor conectado.</span>}
              </label>
              {useAgent
                ? <div className="agent-hint"><span>✦</span><p>El agente redactará {f.agent === "guion_video" ? "un guion de video vertical de unos 30 segundos" : "el título y el texto del anuncio"} con los datos de arriba. Quedará como borrador para que lo revises.</p></div>
                : <>
                  <label className="field">Texto principal<textarea rows={4} minLength={20} required value={f.primary_text} onChange={e => setF({ ...f, primary_text: e.target.value })} /></label>
                  <label className="field">Título del anuncio<input required minLength={5} maxLength={80} value={f.headline} onChange={e => setF({ ...f, headline: e.target.value })} /></label>
                </>}
              {notice && <div className="notice" role="status">{notice}</div>}
              <div className="form-footer"><span><i>●</i> Tu campaña se guardará como borrador.</span><button className="button-primary" disabled={busy || !f.zones.length || !canEdit}>{busy ? (useAgent ? "Generando…" : "Guardando…") : useAgent ? "Generar borrador" : "Guardar borrador"} <span>→</span></button></div>
              <p className="legal-note">No se realiza ningún cobro ni publicación. La activación requiere revisión y aprobación humana.</p>
            </form>
          </section>

          <aside className="right-column">
            <section className="surface activity-card" id="actividad"><div className="activity-title"><div><span className="eyebrow">TU TRABAJO RECIENTE</span><h2>Campañas y borradores</h2></div><span className="count-pill">{totalCampaigns}</span></div><div className="draft-tools"><input aria-label="Buscar campañas" placeholder="Buscar por nombre o zona…" value={searchTerm} onChange={event => setSearchTerm(event.target.value)} /><select aria-label="Filtrar por estado" value={statusFilter} onChange={event => setStatusFilter(event.target.value)}><option value="all">Todos los estados</option><option value="draft">Borradores</option><option value="pending_review">En revisión</option><option value="approved">Aprobadas</option><option value="changes_requested">Con cambios</option></select></div>
              {drafts.length === 0 ? <div className="empty-state"><span>＋</span><strong>Tu primera campaña empieza aquí.</strong><p>Completa el formulario o pide a un agente que redacte el anuncio.</p></div> : <div className="draft-list">{visibleDrafts.slice(0, 10).map(draft => {
                const isOpen = expanded === draft.id;
                const output = draft.agent_output?.output;
                return <article className={"draft-row " + (isOpen ? "open" : "")} key={draft.id}>
                  <div className="draft-line">
                    <span className="draft-icon">{draft.source?.startsWith("agent:") ? "✦" : "▤"}</span>
                    <button className="draft-info" onClick={() => { setExpanded(isOpen ? null : draft.id); setReviewNote(""); }} aria-expanded={isOpen}><strong>{draft.name}</strong><small>{agentLabel(draft.source) && <b className="ai-badge">{agentLabel(draft.source)}</b>}{draft.zones.join(" · ")} · {draft.duration_days} días</small></button>
                    <span className={"status-pill " + (draft.status === "pending_review" || draft.status === "approved" ? "review" : draft.status === "changes_requested" ? "changes" : "")}>{statusLabel(draft.status)}</span>
                    {canEdit && (draft.status === "draft" || draft.status === "changes_requested") && <button className="review-button" onClick={() => void requestReview(draft)} title="Enviar a revisión" aria-label={"Enviar " + draft.name + " a revisión"}>→</button>}
                  </div>
                  {isOpen && <div className="draft-detail">
                    {draft.headline && <strong>{draft.headline}</strong>}
                    {draft.primary_text && <p>{draft.primary_text}</p>}
                    {!!output?.missing_information?.length && <div className="detail-warning"><b>Datos a completar:</b> {output.missing_information.join(", ")}</div>}
                    {output?.compliance_notes?.filter(note => note.includes("discriminatoria")).map(note => <div className="detail-warning" key={note}>{note}</div>)}
                    {draft.agent_output?.method && <small>Generado por {draft.agent_output.agent_name} · {draft.agent_output.method === "openai_structured_output" ? "IA" : "plantillas locales"}</small>}
                    {canReview && draft.status === "pending_review" && <div className="review-actions">
                      <input aria-label="Nota de revisión" placeholder="Nota para el equipo (opcional)" maxLength={500} value={reviewNote} onChange={event => setReviewNote(event.target.value)} />
                      <div><button className="secondary-button" onClick={() => void decide(draft, "request_changes")}>Pedir cambios</button><button className="button-primary" onClick={() => void decide(draft, "approve")}>Aprobar</button></div>
                      <small>Aprobar no publica: solo deja constancia de tu revisión.</small>
                    </div>}
                  </div>}
                </article>;
              })}</div>}
              {drafts.length > 0 && visibleDrafts.length === 0 && <p className="filter-empty">No encontramos campañas con esos filtros.</p>}</section>

            {session && canEdit && <section className="surface tool-card" id="consultas"><span className="eyebrow">AGENTE DE ATENCIÓN</span><h2>Responder una consulta</h2><p className="support-copy">Pega el mensaje de un interesado. El agente propone una respuesta con los datos de la campaña; tú la revisas y la envías.</p>
              <form className="tool-form" onSubmit={suggestReply}>
                <label className="field">Mensaje recibido<textarea rows={3} required minLength={3} maxLength={1500} value={inquiry.text} onChange={event => setInquiry({ ...inquiry, text: event.target.value })} placeholder="Hola, ¿cuánto cuesta? ¿Aceptan mascotas?" /></label>
                <label className="field">Campaña relacionada<select value={inquiry.campaign_id} onChange={event => setInquiry({ ...inquiry, campaign_id: event.target.value })}><option value="">Sin campaña</option>{drafts.map(draft => <option key={draft.id} value={draft.id}>{draft.name}</option>)}</select></label>
                <button className="button-primary" disabled={busy}>{busy ? "Pensando…" : "Sugerir respuesta"} <span>→</span></button>
              </form>
              {suggestion && <div className="suggestion"><p>{suggestion.reply}</p>{suggestion.needs_human && <div className="detail-warning">{suggestion.reason || "Una persona debe completar datos antes de responder."}</div>}<button className="secondary-button" onClick={() => void copySuggestion()}>Copiar respuesta</button></div>}
              {replyNotice && <div className="notice" role="status">{replyNotice}</div>}
              <small className="tool-foot">Sectora Studio no envía mensajes ni guarda la consulta.</small>
            </section>}

            {session && <section className="surface tool-card" id="equipo"><span className="eyebrow">EQUIPO · {orgName.toUpperCase()}</span><h2>Personas y roles</h2>
              <ul className="member-list">{members.map(member => <li key={member.user_id}><span className="avatar">{initials(member.name)}</span><span><strong>{member.name}</strong><small>{member.email}</small></span><b>{roleLabels[member.role]}</b>{canManage && session && member.user_id !== session.user.id && (role === "owner" || !MANAGE_ROLES.includes(member.role)) && <button className="link-chip" onClick={() => void createResetLink(member)} title={"Generar un enlace para que " + member.name + " elija una contraseña nueva"}>Enlace clave</button>}</li>)}</ul>
              {resetLink && <div className="suggestion"><p>Enlace para que <strong>{resetLink.name}</strong> elija una contraseña nueva. Vence en 60 minutos y sirve una sola vez.</p><code className="reset-url">{resetLink.url}</code><button className="secondary-button" onClick={() => void copyResetLink()}>Copiar enlace</button></div>}
              {canManage && <form className="tool-form" onSubmit={addMember}>
                <div className="field-row"><label className="field">Nombre<input required minLength={2} value={memberForm.name} onChange={event => setMemberForm({ ...memberForm, name: event.target.value })} /></label><label className="field">Rol<select value={memberForm.role} onChange={event => setMemberForm({ ...memberForm, role: event.target.value })}><option value="editor">Edición</option><option value="reviewer">Revisión</option><option value="admin">Administración</option></select></label></div>
                <label className="field">Correo<input type="email" required value={memberForm.email} onChange={event => setMemberForm({ ...memberForm, email: event.target.value })} /></label>
                <label className="field">Contraseña temporal <span className="field-hint">Mínimo 10 caracteres. Compártela por un canal privado.</span><input type="password" required minLength={10} autoComplete="new-password" value={memberForm.password} onChange={event => setMemberForm({ ...memberForm, password: event.target.value })} /></label>
                <button className="button-primary">Sumar al equipo <span>→</span></button>
              </form>}
              <button type="button" className="back-button password-toggle" aria-expanded={passwordForm.open} onClick={() => setPasswordForm({ ...passwordForm, open: !passwordForm.open })}>{passwordForm.open ? "Cancelar cambio de contraseña" : "Cambiar mi contraseña"}</button>
              {passwordForm.open && <form className="tool-form" onSubmit={changePassword}>
                <label className="field">Contraseña actual<input type="password" required autoComplete="current-password" value={passwordForm.current} onChange={event => setPasswordForm({ ...passwordForm, current: event.target.value })} /></label>
                <label className="field">Contraseña nueva <span className="field-hint">Mínimo 10 caracteres. Se cerrarán tus otras sesiones.</span><input type="password" required minLength={10} autoComplete="new-password" value={passwordForm.next} onChange={event => setPasswordForm({ ...passwordForm, next: event.target.value })} /></label>
                <button className="button-primary">Guardar contraseña <span>→</span></button>
              </form>}
              {teamNotice && <div className="notice" role="status">{teamNotice}</div>}
            </section>}

            <section className="surface control-card" id="control"><div className="section-heading compact"><div><span className="eyebrow">ANTES DE PUBLICAR</span><h2>Tu centro de control</h2></div><span className="control-lock">⌑</span></div><p className="support-copy">Cada campaña pasa por controles antes de convertirse en una inversión activa.</p><div className="control-list"><div className="control-item done"><span>✓</span><div><strong>Brief de campaña</strong><small>Objetivo, inversión y zonas definidas.</small></div><b>LISTO</b></div><div className="control-item done"><span>✓</span><div><strong>Redacción asistida</strong><small>Agentes que no inventan datos.</small></div><b>ACTIVO</b></div><div className="control-item done"><span>✓</span><div><strong>Revisión por roles</strong><small>Una persona con rol de revisión aprueba.</small></div><b>ACTIVO</b></div><div className="control-item"><span>4</span><div><strong>Conexión con Meta</strong><small>Se habilitará con permisos seguros.</small></div><b>NO CONECTADO</b></div></div><div className="control-foot"><span className="shield">◇</span><span><strong>Control humano siempre.</strong><small>La publicación automática está desactivada.</small></span></div></section>
            <section className="insight-card"><span className="eyebrow">UNA IDEA PARA CRECER <b>✳</b></span><h3>No cuentes solo conversaciones.<br/><em>Cuenta oportunidades.</em></h3><p>Registra cuántas consultas califican, cuántas visitas se agendan y cuáles avanzan a una oferta. Ahí aparece el verdadero retorno.</p><span className="insight-signature">SECTORA STUDIO <i>·</i> VISIÓN COMERCIAL</span></section>
          </aside>
        </div>
        <footer className="app-footer"><a className="footer-brand" href="#">sectora<span>studio</span></a><span>Marketing inmobiliario, con criterio comercial.</span><span>Vista previa · v0.4</span></footer>
      </section>

      {needsAuth && <div className="onboarding-backdrop" role="presentation"><section className="onboarding-modal auth-modal" role="dialog" aria-modal="true" aria-labelledby="auth-title">
        <div className="onboarding-top"><span className="brand-mini"><span className="brand-mark">s</span> sectora<span>studio</span></span></div>
        <form className="auth-form" onSubmit={submitAuth}>
          <span className="eyebrow">{authMode === "register" ? (authConfig?.bootstrap_required ? "PRIMER ACCESO" : "NUEVA ORGANIZACIÓN") : authMode === "login" ? "ACCESO AL EQUIPO" : "RECUPERAR ACCESO"}</span>
          <h2 id="auth-title">{authMode === "register" ? "Crea tu espacio de trabajo" : authMode === "forgot" ? "¿Olvidaste tu contraseña?" : authMode === "reset" ? "Elige una contraseña nueva" : "Inicia sesión"}</h2>
          <p>{authMode === "register" ? "Vas a ser la persona dueña de la organización. Después podrás sumar a tu equipo con su rol." : authMode === "forgot" ? "Escribe tu correo. Si el envío de correos está activo, te mandamos un enlace; si no, te decimos a quién pedírselo." : authMode === "reset" ? "El enlace sirve una sola vez. Al guardar, se cierran tus sesiones abiertas." : "Entra con el correo y la contraseña que te dio tu equipo."}</p>
          {authMode === "register" && <>
            <label className="field">Nombre de la inmobiliaria<input required minLength={2} maxLength={120} value={authForm.organization_name} onChange={event => setAuthForm({ ...authForm, organization_name: event.target.value })} placeholder="Inmobiliaria Restrepo" /></label>
            <label className="field">Tu nombre<input required minLength={2} maxLength={120} autoComplete="name" value={authForm.name} onChange={event => setAuthForm({ ...authForm, name: event.target.value })} /></label>
          </>}
          {authMode !== "reset" && <label className="field">Correo<input type="email" required autoComplete="email" value={authForm.email} onChange={event => setAuthForm({ ...authForm, email: event.target.value })} /></label>}
          {authMode !== "forgot" && <label className="field">{authMode === "reset" ? "Contraseña nueva" : "Contraseña"}{authMode !== "login" && <span className="field-hint">Mínimo 10 caracteres.</span>}<input type="password" required minLength={authMode === "login" ? 1 : 10} autoComplete={authMode === "login" ? "current-password" : "new-password"} value={authForm.password} onChange={event => setAuthForm({ ...authForm, password: event.target.value })} /></label>}
          {authError && <div className="notice notice-error" role="alert">{authError}</div>}
          {authInfo && <div className="notice" role="status">{authInfo}</div>}
          <button className="button-primary" disabled={busy}>{busy ? "Un momento…" : authMode === "register" ? "Crear espacio" : authMode === "forgot" ? "Pedir enlace" : authMode === "reset" ? "Guardar contraseña" : "Entrar"} <span>→</span></button>
          <div className="auth-links">
            {authMode === "login" && <button type="button" className="back-button" onClick={() => changeAuthMode("forgot")}>¿Olvidaste tu contraseña?</button>}
            {authMode === "forgot" && <button type="button" className="back-button" onClick={() => changeAuthMode("login")}>Volver a iniciar sesión</button>}
            {authConfig?.signup_open && !authConfig.bootstrap_required && (authMode === "login" || authMode === "register") && <button type="button" className="back-button" onClick={() => changeAuthMode(authMode === "login" ? "register" : "login")}>{authMode === "login" ? "Crear una organización nueva" : "Ya tengo cuenta"}</button>}
          </div>
        </form>
      </section></div>}

      {onboardingOpen && !needsAuth && <div className="onboarding-backdrop" role="presentation"><section className="onboarding-modal" role="dialog" aria-modal="true" aria-labelledby="onboarding-title"><div className="onboarding-top"><span className="brand-mini"><span className="brand-mark">s</span> sectora<span>studio</span></span><button className="skip-button" onClick={finishOnboarding}>Saltar guía <span>×</span></button></div><div className="onboarding-progress" aria-label={"Paso " + (step + 1) + " de " + steps.length}>{steps.map((item, index) => <span key={item.eyebrow} className={index <= step ? "progress-active" : ""} />)}</div><div className="onboarding-content"><div className="onboarding-illustration"><span>{steps[step].icon}</span><i /><i /><i /></div><span className="eyebrow">{steps[step].eyebrow}</span><h2 id="onboarding-title">{steps[step].title}</h2><p>{steps[step].body}</p><div className="onboarding-detail"><span>✦</span>{steps[step].detail}</div></div><div className="onboarding-bottom"><span>{step + 1} <i>/</i> {steps.length}</span><div>{step > 0 && <button className="back-button" onClick={() => setStep(value => value - 1)}>Volver</button>}<button className="button-primary" onClick={() => step === steps.length - 1 ? finishOnboarding() : setStep(value => value + 1)}>{step === steps.length - 1 ? "Empezar a trabajar" : "Continuar"} <span>→</span></button></div></div></section></div>}
    </main>
  );
}
