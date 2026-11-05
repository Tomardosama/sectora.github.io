export default function Home() {
  return (
    <main className="shell">
      <nav className="nav">
        <div className="brand"><span className="brand-mark">A</span> Agent Factory</div>
        <span className="status">MVP · Fundación técnica</span>
      </nav>

      <section className="hero">
        <p className="eyebrow">AGENTES DE IA PARA EMPRESAS</p>
        <h1>Convertí tareas de tu negocio en agentes especializados.</h1>
        <p className="intro">
          Describí un proceso, definí qué puede hacer la IA y construí un agente
          con herramientas y permisos controlados.
        </p>
        <div className="actions">
          <button type="button" disabled>Crear mi primer agente · Próximamente</button>
          <span>La plataforma está en construcción.</span>
        </div>
      </section>

      <section className="grid">
        <article className="panel">
          <span className="number">01</span>
          <h2>Entendemos tu necesidad</h2>
          <p>El sistema convierte una descripción empresarial en requisitos claros.</p>
        </article>
        <article className="panel">
          <span className="number">02</span>
          <h2>Diseñamos el agente</h2>
          <p>Definimos objetivo, entradas, herramientas, permisos y criterios de éxito.</p>
        </article>
        <article className="panel">
          <span className="number">03</span>
          <h2>Validamos su trabajo</h2>
          <p>Probamos el comportamiento antes de habilitar ejecuciones reales.</p>
        </article>
      </section>
      <footer>Agent Factory · Versión inicial 0.1.0</footer>
    </main>
  );
}
