import { ChevronDown } from "lucide-react";
import type { ChatEntry } from "../types/context";

type LastResponseProps = {
  lastResponse: ChatEntry | null;
  status: string;
  error: string | null;
};

export function LastResponse({ lastResponse, status, error }: LastResponseProps) {
  return (
    <section className="last-response response-card" aria-label="Ultima respuesta">
      <div className="response-meta">
        <span>Estado: {status}</span>
        <button type="button">Ver historial <ChevronDown aria-hidden="true" /></button>
      </div>
      <p>{error ?? lastResponse?.content ?? "Sin mensajes todavia."}</p>
    </section>
  );
}
