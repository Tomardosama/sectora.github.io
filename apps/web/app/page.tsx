"use client";

import { useState } from "react";

type ApiResult = {
  valid: boolean;
  message: string;
  specification?: {
    name: string;
    description: string;
    goal: string;
  };
};

export default function Home() {
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [goal, setGoal] = useState("");
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<ApiResult | null>(null);
  const [error, setError] = useState("");

  async function createSpecification(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setLoading(true);
    setResult(null);
    setError("");

    try {
      const response = await fetch(
        "http://127.0.0.1:8000/api/v1/agent-specifications/validate",
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            name,
            description,
            goal,
            inputs: [],
            tools: [],
            autonomy_level: "supervised",
            approval_required: true,
            success_criteria: [],
          }),
        }
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(
          data.detail?.[0]?.msg || "No se pudo validar la especificación."
        );
      }

      setResult(data);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "No se pudo conectar con el servidor."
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
        <p className="eyebrow">PRIMER PASO</p>
        <h2>¿Qué necesitás resolver en tu empresa?</h2>
        <p className="form-intro">
          Contanos qué tarea querés mejorar o automatizar. Vamos a convertir
          tu descripción en la estructura inicial de un agente.
        </p>

        <form onSubmit={createSpecification}>
          <label htmlFor="agent-name">Nombre del agente</label>
          <input
            id="agent-name"
            value={name}
            onChange={(event) => setName(event.target.value)}
            placeholder="Ej.: Asistente de ventas"
            required
            maxLength={80}
          />

          <label htmlFor="agent-description">¿Qué función tendrá?</label>
          <textarea
            id="agent-description"
            value={description}
            onChange={(event) => setDescription(event.target.value)}
            placeholder="Ej.: Ayudar al equipo comercial a gestionar consultas de clientes."
            required
            maxLength={500}
            rows={3}
          />

          <label htmlFor="agent-goal">¿Qué resultado querés conseguir?</label>
          <textarea
            id="agent-goal"
            value={goal}
            onChange={(event) => setGoal(event.target.value)}
            placeholder="Ej.: Responder consultas frecuentes y organizar oportunidades comerciales."
            required
            maxLength={1000}
            rows={4}
          />

          <button type="submit" disabled={loading}>
            {loading ? "Validando..." : "Enviar y validar agente"}
          </button>
        </form>

        {error && <p className="error-message">Error: {error}</p>}

        {result && (
          <div className="result-panel">
            <p className="success-title">✓ Especificación validada</p>
            <p>{result.message}</p>
            <p><strong>Agente:</strong> {result.specification?.name}</p>
            <p><strong>Objetivo:</strong> {result.specification?.goal}</p>
            <p className="result-note">
              Nivel de autonomía: supervisado. Las acciones requieren
              aprobación según la configuración actual.
            </p>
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

      <footer>Agent Factory · Versión inicial 0.1.0</footer>
    </main>
  );
}