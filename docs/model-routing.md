# Routing de modelos y acciones

Airi usa un routing híbrido:

1. Las reglas determinísticas son el fast path para comandos conocidos.
2. Si el texto parece una acción local pero no coincide exactamente, el modelo
   básico de Ollama traduce el lenguaje a un JSON cerrado de intención.
3. El backend valida ruta, intención, target, confianza y whitelist antes de
   crear un `ActionDecision`.
4. Solo el `ActionRouter` ejecuta acciones. Ollama nunca ejecuta comandos ni
   controla Windows directamente.
5. Las acciones multimedia pasan por GSMTC y se verifican antes de afirmar
   éxito.

El semantic router acepta `action`, `chat`, `clarify`, `plan` y `fresh_info`.
En esta fase `action` se ejecuta después de validación, `clarify` pregunta,
`plan` devuelve una respuesta controlada y `fresh_info` conserva la ruta cloud
existente. El planner thinking es una fase posterior.

La confianza mínima para ejecutar es `AIRI_SEMANTIC_ACTION_MIN_CONFIDENCE`
(0.90 por defecto). Entre ese valor y
`AIRI_SEMANTIC_ACTION_CLARIFY_CONFIDENCE` se solicita aclaración. La
validación de confianza nunca sustituye whitelist, target permitido,
confirmación ni policy engine.

Una respuesta solo afirma que una acción ocurrió cuando existe
`action_execution.confirmed == true`. Los estados fallidos o no confirmados
usan copy controlado. Esto evita que Gemini, Ollama o una respuesta
conversacional inventen acciones ejecutadas.

Las órdenes locales no resueltas no se envían primero a Gemini. Gemini queda
para conversación, información reciente y tareas cloud permitidas. Un `429`
de Gemini no activa reintentos agresivos; se registra como error de proveedor y
se usa el fallback local conversacional configurado cuando corresponde.

`active_media` es un target simbólico: en la frontera del executor se convierte
en selección genérica de la sesión multimedia activa. Solo `spotify` y
`youtube_music` se consideran targets explícitos.

Las solicitudes compuestas se detectan antes del router determinístico y nunca
se ejecutan parcialmente. Mientras el planner thinking no esté implementado,
responden con una aclaración controlada. Para inspeccionar la clasificación de
Ollama sin ejecutar acciones:

```powershell
.\.venv\Scripts\python.exe services/api/scripts/diagnose_semantic_route.py "haz que deje de sonar"
```
