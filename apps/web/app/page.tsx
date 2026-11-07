"use client";

import { useEffect, useState } from "react";

type AgentSpecification = {
  id: number;
  name: string;
  description: string;
  goal: string;
  inputs: { name: string; description: string }[];
  tools: string[];
  autonomy_level: string;
  approval_required: boolean;
  success_criteria: string[];
  created_at: string;
};

export default function Home() {
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [goal, setGoal] = useState("");
  const [autonomy, setAutonomy] = useState("supervised");
  const [approval, setApproval] = useState(true);
  const [tools, setTools] = useState("");
  const [inputs, setInputs] = useState("");
  const [criteria, setCriteria] = useState("");
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<AgentSpecification | null>(null);
  const [agents, setAgents] = useState<AgentSpecification[]>([]);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  async function loadAgents() {
    try {
      const response = await fetch("http://127.0.0.1:8000/api/v1/agent-specifications");
      if (!response.ok) throw new Error("No se pudo cargar la lista de agentes.");
      const data = await response.json();
      setAgents(data.items);
    } catch (err) {
      setError(err instanceof Error ? err.message : "No se pudo conectar con la API.");
    }
  }

  useEffect(() => { void loadAgents(); }, []);

  async function createSpecification(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setLoading(true);
    setResult(null);
    setError("");
    setSuccess("");

    const parsedInputs = inputs
      .split("\n")
      .map((line) => line.trim())
      .filter(Boolean)
      .map((line) => {
        const [inputName, ...parts] = line.split("|");
        return {
          name: inputName.trim(),
          description: parts.join("|").trim(),
        };
      });

    if (parsedInputs.some((item) => !item.name || !item.description)) {
      setError("Cada entrada debe tener el formato: nombre | descripción.");
      setLoading(false);
      return;
    }

    const payload = {
      name,
      description,
      goal,
      inputs: parsedInputs,
      tools: tools.split("\n").map((item) => item.trim()).filter(Boolean),
      autonomy_level: autonomy,
      approval_required: autonomy === "assisted" ? true : approval,
      success_criteria: criteria.split("\n").map((item) => item.trim()).filter(Boolean),
    };

    try {
      const response = await fetch(
        "http://127.0.0.1:8000/api/v1/agent-specifications",
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload),
        }
      );

      const data = await response.json();

      if (!response.ok) {
        const detail = Array.isArray(data.detail)
          ? data.detail.map((item: { msg: string }) => item.msg).join(" ")
          : data.detail;
        throw new Error(detail || "No se pudo validar la especificación.");
      }

      setResult(data);
      setSuccess(`Agente guardado correctamente. ID: ${data.id}`);
      await loadAgents();
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "No se pudo conectar con el servidor."
      );
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="shell">
      <nav className="nav">
        <div className="brand">
          <span className="brand-mark">A</span> Agent Factory
        </div>
        <span className="status">MVP · Fundación técnica</span>
      </nav>

      <section className="hero">
        <p className="eyebrow">AGENTES DE IA PARA EMPRESAS</p>
        <h1>Convertí tareas de tu negocio en agentes especializados.</h1>
        <p className="intro">
          Describí un proceso, definí qué puede hacer la IA y construí un
          agente con herramientas y permisos controlados.
        </p>
      </section>

      <section className="form-panel">
        <p className="eyebrow">DISEÑO DEL AGENTE</p>
        <h2>Definí qué necesitás</h2>
        <p className="form-intro">
          Completá la información para crear una especificación estructurada.
        </p>

        <form onSubmit={createSpecification}>
          <label htmlFor="agent-name">Nombre del agente</label>
          <input id="agent-name" value={name} onChange={(e) => setName(e.target.value)}
            placeholder="Ej.: Asistente de ventas" required maxLength={80} />

          <label htmlFor="agent-description">¿Qué función tendrá?</label>
          <textarea id="agent-description" value={description}
            onChange={(e) => setDescription(e.target.value)}
            placeholder="Describí su función principal..." required maxLength={500} rows={3} />

          <label htmlFor="agent-goal">¿Qué resultado querés conseguir?</label>
          <textarea id="agent-goal" value={goal} onChange={(e) => setGoal(e.target.value)}
            placeholder="Describí el resultado esperado..." required maxLength={1000} rows={3} />

          <div className="field-divider">
            <h3>Entradas de información</h3>
            <p>¿Qué datos recibirá el agente? Una por línea, con el formato nombre | descripción.</p>
          </div>
          <textarea value={inputs} onChange={(e) => setInputs(e.target.value)}
            placeholder={"consulta_cliente | Pregunta o solicitud del cliente\nemail | Correo electrónico de contacto"}
            rows={3} />

          <label htmlFor="agent-tools">Herramientas autorizadas</label>
          <p className="field-help">Escribí una herramienta por línea. Por ahora son permisos declarados, no conexiones activas.</p>
          <textarea id="agent-tools" value={tools} onChange={(e) => setTools(e.target.value)}
            placeholder={"search_documents\ncreate_report"} rows={3} />

          <label htmlFor="agent-autonomy">Nivel de autonomía</label>
          <select id="agent-autonomy" value={autonomy}
            onChange={(e) => {
              setAutonomy(e.target.value);
              if (e.target.value === "assisted") setApproval(true);
            }}>
            <option value="assisted">Asistido — solo propone</option>
            <option value="supervised">Supervisado — requiere aprobación</option>
            <option value="bounded_autonomous">Autónomo limitado — permisos definidos</option>
          </select>

          {autonomy !== "assisted" && (
            <label className="checkbox-label">
              <input type="checkbox" checked={approval}
                onChange={(e) => setApproval(e.target.checked)} />
              Requerir aprobación humana antes de ejecutar acciones
            </label>
          )}

          <label htmlFor="agent-criteria">Criterios de éxito</label>
          <p className="field-help">¿Cómo sabremos que el agente hizo bien su trabajo? Uno por línea.</p>
          <textarea id="agent-criteria" value={criteria}
            onChange={(e) => setCriteria(e.target.value)}
            placeholder={"Responde correctamente las consultas\nOrganiza la información sin omisiones"}
            rows={3} />

          <button type="submit" disabled={loading}>
            {loading ? "Guardando..." : "Crear y guardar agente"}
          </button>
        </form>

        {error && <p className="error-message">Error: {error}</p>}

        {success && <p className="success-title">✓ {success}</p>}

        {result && (
          <div className="result-panel">
            <p className="success-title">✓ Especificación guardada</p>
            <p><strong>ID:</strong> {result.id}</p>
            <p><strong>Agente:</strong> {result.name}</p>
            <p><strong>Objetivo:</strong> {result.goal}</p>
            <p><strong>Autonomía:</strong> {result.autonomy_level}</p>
            <p><strong>Aprobación requerida:</strong> {result.approval_required ? "Sí" : "No"}</p>
            <p className="result-note">Está guardada en la base de datos local. Todavía no ejecuta tareas.</p>
            <pre className="json-result">{JSON.stringify(result, null, 2)}</pre>
          </div>
        )}
      </section>

      <section className="form-panel">
        <p className="eyebrow">BIBLIOTECA</p>
        <h2>Agentes registrados</h2>
        <p className="form-intro">Especificaciones guardadas en esta instalación de Agent Factory.</p>
        {agents.length === 0 ? <p>Todavía no hay agentes registrados.</p> : (
          <div className="agent-list">
            {agents.map((agent) => (
              <article className="panel" key={agent.id}>
                <p className="number">ID #{agent.id}</p>
                <h3>{agent.name}</h3>
                <p>{agent.description}</p>
                <p className="field-help">Autonomía: {agent.autonomy_level}</p>
                <button type="button" onClick={() => setResult(agent)}>Ver especificación</button>
              </article>
            ))}
          </div>
        )}
      </section>

      <section className="grid">
        <article className="panel">
          <span className="number">01</span>
          <h2>Entendemos tu necesidad</h2>
          <p>Convertimos una descripción empresarial en requisitos claros.</p>
        </article>
        <article className="panel">
          <span className="number">02</span>
          <h2>Diseñamos el agente</h2>
          <p>Definimos objetivo, entradas, herramientas y permisos.</p>
        </article>
        <article className="panel">
          <span className="number">03</span>
          <h2>Validamos su trabajo</h2>
          <p>Probamos su estructura antes de habilitar ejecuciones reales.</p>
        </article>
      </section>

      <footer>Agent Factory · Versión inicial 0.2.0</footer>
    </main>
  );
}