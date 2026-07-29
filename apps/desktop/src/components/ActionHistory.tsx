import type { ActionEvent } from "../types/context";

type ActionHistoryProps = {
  events: ActionEvent[];
};

function formatTime(timestamp: string): string {
  const date = new Date(timestamp);
  if (Number.isNaN(date.getTime())) return "";
  return date.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
}

export function ActionHistory({ events }: ActionHistoryProps) {
  return (
    <section className="action-history" aria-label="Actividad reciente">
      <div className="context-section-heading">
        <span>Actividad reciente</span>
        <small>Acciones de Airi</small>
      </div>
      {events.length === 0 ? <span className="empty-memory">Sin acciones recientes.</span> : null}
      {events.length > 0 ? (
        <div className="action-history-list">
          {events.map((event) => (
            <article className={`action-history-item action-status-${event.status}`} key={event.id}>
              <span className="action-status-dot" aria-hidden="true" />
              <div className="action-history-copy">
                <strong>{event.label}</strong>
                <p>{event.description}</p>
                {event.interpretation ? <small>Interpretación: {event.interpretation}{event.confidence != null ? ` · ${Math.round(event.confidence * 100)} %` : ""}</small> : null}
                {event.action_execution ? (
                  <small>
                    Resultado: {event.action_execution.status === "confirmed" ? "Confirmado" : event.action_execution.status === "sent_unconfirmed" ? "Enviado, sin confirmar" : "Falló"}
                    {event.action_execution.target ? ` · Destino: ${event.action_execution.target}` : ""}
                  </small>
                ) : null}
              </div>
              <time dateTime={event.timestamp}>{formatTime(event.timestamp)}</time>
            </article>
          ))}
        </div>
      ) : null}
    </section>
  );
}
