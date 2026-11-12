"use client";

import { useEffect, useRef, useState } from "react";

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

type AvailableTool = {
  id: string;
  name: string;
  description: string;
  category: string;
  permission_level: string;
  requires_human_approval: boolean;
  implementation_status: string;
  enabled: boolean;
};

type AgentExecution = {
  id: number;
  agent_specification_id: number;
  status: string;
  input_text: string;
  planned_actions: {
    id: string;
    type: string;
    description: string;
    requires_approval: boolean;
    will_execute: boolean;
    required_tool?: string;
    tool_authorized?: boolean;
    execution_status?: string;
  }[];
  result: {
    summary: string;
    external_actions_executed: number;
    approval_required_before_real_execution: boolean;
  };
  created_at: string;
};

type AgentDraft = Omit<AgentSpecification, "id" | "created_at"> & {
  draft_method: string;
  notice: string;
  clarifying_questions: string[];
  missing_information: string[];
};

const API_URL = "http://127.0.0.1:8000";

export default function Home() {
  const [businessNeed, setBusinessNeed] = useState("");
  const [draft, setDraft] = useState<AgentDraft | null>(null);
  const [analyzing, setAnalyzing] = useState(false);
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [goal, setGoal] = useState("");
  const [autonomy, setAutonomy] = useState("supervised");
  const [approval, setApproval] = useState(true);
  const [tools, setTools] = useState<string[]>([]);
  const [availableTools, setAvailableTools] = useState<AvailableTool[]>([]);
  const [inputs, setInputs] = useState("");
  const [criteria, setCriteria] = useState("");
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<AgentSpecification | null>(null);
  const [agents, setAgents] = useState<AgentSpecification[]>([]);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [runAgentId, setRunAgentId] = useState<number | null>(null);
  const [runInput, setRunInput] = useState("");
  const [runningExecution, setRunningExecution] = useState(false);
  const [executionHistory, setExecutionHistory] = useState<AgentExecution[]>([]);
  const [activeExecution, setActiveExecution] = useState<AgentExecution | null>(null);
  const [editingId, setEditingId] = useState<number | null>(null);
  const specificationFormRef = useRef<HTMLFormElement>(null);

  async function loadTools() {
    try {
      const response = await fetch(`${API_URL}/api/v1/tools`);
      if (!response.ok) throw new Error("No se pudo cargar el catálogo de herramientas.");
      const data = await response.json();
      setAvailableTools(data.items);
    } catch (err) {
      setError(err instanceof Error ? err.message : "No se pudo cargar el catálogo.");
    }
  }

  async function loadAgents() {
    try {
      const response = await fetch(`${API_URL}/api/v1/agent-specifications`);
      if (!response.ok) throw new Error("No se pudo cargar la lista de agentes.");
      const data = await response.json();
      setAgents(data.items);
    } catch (err) {
      setError(err instanceof Error ? err.message : "No se pudo conectar con la API.");
    }
  }

  useEffect(() => { void loadAgents(); void loadTools(); }, []);

  function editAgent(agent: AgentSpecification) {
    setEditingId(agent.id);
    setName(agent.name);
    setDescription(agent.description);
    setGoal(agent.goal);
    setInputs(agent.inputs.map((item) => `${item.name} | ${item.description}`).join("\n"));
    setTools(agent.tools);
    setAutonomy(agent.autonomy_level);
    setApproval(agent.approval_required);
    setCriteria(agent.success_criteria.join("\n"));
    setError("");
    setSuccess(`Editando el agente #${agent.id}. Guardá los cambios para actualizarlos.`);
    specificationFormRef.current?.scrollIntoView({ behavior: "smooth", block: "start" });
  }

  async function duplicateAgent(agentId: number) {
    setError("");
    setSuccess("");
    try {
      const response = await fetch(`${API_URL}/api/v1/agent-specifications/${agentId}/duplicate`, {
        method: "POST",
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "No se pudo duplicar el agente.");
      setSuccess(`Se creó la copia "${data.name}" (ID: ${data.id}).`);
      await loadAgents();
    } catch (err) {
      setError(err instanceof Error ? err.message : "No se pudo duplicar el agente.");
    }
  }

  async function simulateAgent(agentId: number) {
    setRunningExecution(true);
    setError("");
    setSuccess("");
    setActiveExecution(null);
    try {
      const response = await fetch(`${API_URL}/api/v1/agent-specifications/${agentId}/dry-runs`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ input_text: runInput }),
      });
      const data = await response.json();
      if (!response.ok) {
        const detail = Array.isArray(data.detail)
          ? data.detail.map((item: { msg: string }) => item.msg).join(" ")
          : data.detail;
        throw new Error(detail || "No se pudo simular la tarea.");
      }
      setActiveExecution(data);
      const historyResponse = await fetch(`${API_URL}/api/v1/agent-specifications/${agentId}/executions`);
      if (historyResponse.ok) {
        const historyData = await historyResponse.json();
        setExecutionHistory(historyData.items);
      }
      setSuccess(`Simulación #${data.id} guardada. No se ejecutaron acciones externas.`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "No se pudo conectar con la API.");
    } finally {
      setRunningExecution(false);
    }
  }

  async function analyzeNeed() {
    setAnalyzing(true);
    setError("");
    setSuccess("");
    setDraft(null);
    try {
      const response = await fetch(`${API_URL}/api/v1/intake/draft`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ business_need: businessNeed }),
      });
      const data = await response.json();
      if (!response.ok) {
        const detail = Array.isArray(data.detail)
          ? data.detail.map((item: { msg: string }) => item.msg).join(" ")
          : data.detail;
        throw new Error(detail || "No se pudo analizar la necesidad.");
      }
      setDraft(data);
      setName(data.name);
      setDescription(data.description);
      setGoal(data.goal);
      setInputs(data.inputs.map((item: { name: string; description: string }) => `${item.name} | ${item.description}`).join("\n"));
      setTools(data.tools);
      setAutonomy(data.autonomy_level);
      setApproval(data.approval_required);
      setCriteria(data.success_criteria.join("\n"));
    } catch (err) {
      setError(err instanceof Error ? err.message : "No se pudo conectar con la API.");
    } finally {
      setAnalyzing(false);
    }
  }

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
        return { name: inputName.trim(), description: parts.join("|").trim() };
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
      tools,
      autonomy_level: autonomy,
      approval_required: autonomy === "assisted" ? true : approval,
      success_criteria: criteria.split("\n").map((item) => item.trim()).filter(Boolean),
    };

    try {
      const endpoint = editingId === null
        ? `${API_URL}/api/v1/agent-specifications`
        : `${API_URL}/api/v1/agent-specifications/${editingId}`;
      const response = await fetch(endpoint, {
        method: editingId === null ? "POST" : "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      const data = await response.json();
      if (!response.ok) {
        const detail = Array.isArray(data.detail)
          ? data.detail.map((item: { msg: string }) => item.msg).join(" ")
          : data.detail;
        throw new Error(detail || "No se pudo validar la especificación.");
      }
      setResult(data);
      setSuccess(editingId === null
        ? `Agente guardado correctamente. ID: ${data.id}`
        : `Agente #${data.id} actualizado correctamente.`);
      setEditingId(null);
      await loadAgents();
    } catch (err) {
      setError(err instanceof Error ? err.message : "No se pudo conectar con el servidor.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="shell">
      <nav className="nav">
        <div className="brand"><span className="brand-mark">A</span> Agent Factory</div>
        <span className="status">MVP · Intake inicial</span>
      </nav>

      <section className="hero">
        <p className="eyebrow">AGENTES DE IA PARA EMPRESAS</p>
        <h1>Contanos qué necesita tu negocio. Diseñamos el agente.</h1>
        <p className="intro">
          Empezá describiendo una tarea o un problema. Revisá la propuesta,
          ajustá sus permisos y guardá la especificación.
        </p>
      </section>

      <section className="form-panel">
        <p className="eyebrow">PASO 1 · CONTANOS TU NECESIDAD</p>
        <h2>¿Qué tarea querés resolver?</h2>
        <p className="form-intro">
          Describí el proceso, quién lo realiza hoy y qué resultado esperás.
          Cuanto más contexto compartas, mejor podremos definir el agente.
        </p>
        <label htmlFor="business-need">Necesidad de tu empresa</label>
        <textarea
          id="business-need"
          value={businessNeed}
          onChange={(event) => setBusinessNeed(event.target.value)}
          placeholder="Ej.: Quiero un agente que reciba facturas por correo, extraiga proveedor, fecha e importe, las ordene por mes y me avise si falta algún dato. No debe pagar ni borrar documentos."
          rows={5}
          maxLength={3000}
        />
        <button type="button" disabled={analyzing || businessNeed.trim().length < 15} onClick={analyzeNeed}>
          {analyzing ? "Preparando borrador..." : "Analizar necesidad y proponer agente"}
        </button>
        {draft && (
          <div className="draft-notice">
            <strong>Borrador preparado para revisar</strong>
            <p>{draft.notice}</p>
            {draft.missing_information.length > 0 && (
              <div>
                <strong>Información pendiente</strong>
                <ul>{draft.missing_information.map((item, index) => <li key={index}>{item}</li>)}</ul>
              </div>
            )}
            {draft.clarifying_questions.length > 0 && (
              <div>
                <strong>Preguntas para mejorar el agente</strong>
                <ul>{draft.clarifying_questions.map((question, index) => <li key={index}>{question}</li>)}</ul>
              </div>
            )}
            <p>Revisá y corregí todos los campos antes de guardar. No se ejecuta ninguna acción.</p>
          </div>
        )}
      </section>

      <section className="form-panel">
        <p className="eyebrow">PASO 2 · REVISÁ Y AJUSTÁ</p>
        <h2>Especificación del agente</h2>
        <p className="form-intro">
          Estos campos se completan con el borrador. Podés modificarlos antes de guardar.
        </p>

        <form ref={specificationFormRef} onSubmit={createSpecification}>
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
            <p>Una por línea, con el formato nombre | descripción.</p>
          </div>
          <textarea value={inputs} onChange={(e) => setInputs(e.target.value)}
            placeholder={"consulta_cliente | Pregunta o solicitud del cliente\nemail | Correo electrónico de contacto"}
            rows={3} />

          <div className="field-divider">
            <h3>Herramientas autorizadas</h3>
            <p>Elegí capacidades del catálogo. La selección declara permisos, pero no activa integraciones.</p>
          </div>
          {availableTools.length === 0 ? (
            <p className="field-help">No hay herramientas disponibles en el catálogo.</p>
          ) : availableTools.map((tool) => (
            <label className="checkbox-label" key={tool.id}>
              <input type="checkbox" checked={tools.includes(tool.id)}
                onChange={(event) => setTools((current) =>
                  event.target.checked ? [...current, tool.id] : current.filter((item) => item !== tool.id)
                )}
              />
              <span>
                <strong>{tool.name}</strong> <code>{tool.id}</code>
                <br />
                <span className="field-help">{tool.description}</span>
                <br />
                <span className="field-help">
                  Permiso: {tool.permission_level} · Estado: {tool.implementation_status === "not_implemented" ? "Integración no implementada" : tool.implementation_status}
                </span>
              </span>
            </label>
          ))}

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
          <p className="field-help">Uno por línea.</p>
          <textarea id="agent-criteria" value={criteria} onChange={(e) => setCriteria(e.target.value)}
            placeholder={"Responde correctamente las consultas\nOrganiza la información sin omisiones"}
            rows={3} />

          <button type="submit" disabled={loading}>
            {loading ? "Guardando..." : editingId === null ? "Aprobar y guardar especificación" : "Guardar cambios del agente"}
          </button>
          {editingId !== null && (
            <button type="button" className="secondary-button" onClick={() => {
              setEditingId(null);
              setSuccess("Edición cancelada. Los cambios no se guardaron.");
            }}>Cancelar edición</button>
          )}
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
            <p className="result-note">Guardada en la base de datos. Todavía no ejecuta tareas.</p>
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
                <div className="agent-actions">
                  <button type="button" onClick={() => setResult(agent)}>Ver especificación</button>
                  <button type="button" className="secondary-button" onClick={() => editAgent(agent)}>Editar</button>
                  <button type="button" className="secondary-button" onClick={() => duplicateAgent(agent.id)}>Duplicar</button>
                </div>
                <div className="execution-controls">
                  <button type="button" onClick={() => {
                    setRunAgentId(runAgentId === agent.id ? null : agent.id);
                    setRunInput("");
                    setActiveExecution(null);
                    setExecutionHistory([]);
                    setError("");
                  }} className="secondary-button">
                    {runAgentId === agent.id ? "Cerrar simulador" : "Simular tarea"}
                  </button>
                  {runAgentId === agent.id && (
                    <div className="execution-panel">
                      <label htmlFor={`run-input-${agent.id}`}>Tarea para {agent.name}</label>
                      <textarea
                        id={`run-input-${agent.id}`}
                        value={runInput}
                        onChange={(event) => setRunInput(event.target.value)}
                        placeholder="Ej.: Revisá estos datos y decime qué pasos seguirías..."
                        rows={3}
                        maxLength={5000}
                      />
                      <button type="button" disabled={runningExecution || !runInput.trim()}
                        onClick={() => simulateAgent(agent.id)}>
                        {runningExecution ? "Simulando..." : "Ejecutar simulación segura"}
                      </button>
                      {activeExecution && activeExecution.agent_specification_id === agent.id && (
                        <div className="execution-result">
                          <p className="success-title">Simulación #{activeExecution.id} · {activeExecution.status}</p>
                          <p>{activeExecution.result.summary}</p>
                          <p><strong>Acciones externas ejecutadas:</strong> {activeExecution.result.external_actions_executed}</p>
                          <h4>Plan propuesto</h4>
                          {activeExecution.planned_actions.map((action) => (
                            <div className="planned-action" key={action.id}>
                              <strong>{action.id}</strong>
                              <p>{action.description}</p>
                              <span>{action.will_execute ? "Se ejecutaría" : "No se ejecuta"} · {action.requires_approval ? "Requiere aprobación" : "Sin aprobación externa"}</span>
                              {action.required_tool && (
                                <p className="field-help">
                                  Herramienta: {action.required_tool} · {action.tool_authorized ? "Permiso declarado" : "No autorizada"} · {action.execution_status === "authorized_but_not_implemented" ? "Integración aún no implementada" : action.execution_status}
                                </p>
                              )}
                            </div>
                          ))}
                        </div>
                      )}
                      {executionHistory.length > 0 && (
                        <div className="execution-history">
                          <h4>Historial reciente</h4>
                          {executionHistory.map((execution) => (
                            <p key={execution.id}>#{execution.id} · {execution.status} · {new Date(execution.created_at).toLocaleString()}</p>
                          ))}
                        </div>
                      )}
                    </div>
                  )}
                </div>
              </article>
            ))}
          </div>
        )}
      </section>

      <section className="grid">
        <article className="panel"><span className="number">01</span><h2>Entendemos tu necesidad</h2><p>Convertimos una descripción empresarial en requisitos claros.</p></article>
        <article className="panel"><span className="number">02</span><h2>Diseñamos el agente</h2><p>Definimos objetivo, entradas, herramientas y permisos.</p></article>
        <article className="panel"><span className="number">03</span><h2>Validamos su trabajo</h2><p>Revisamos la especificación antes de habilitar ejecuciones.</p></article>
      </section>
      <footer>Agent Factory · Versión inicial 0.3.0</footer>
    </main>
  );
}
