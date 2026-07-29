# Windows Media Control

Airi usa GSMTC (`winrt.windows.media.control`) como vía principal para play, pause, next, previous y stop.

En Windows, las proyecciones PyWinRT se distribuyen por namespace. La instalación runtime requiere:

- `winrt-Windows.Media.Control`
- `winrt-Windows.Foundation`
- `winrt-Windows.Foundation.Collections`

Instálalas desde la raíz con:

```powershell
.\\.venv\\Scripts\\python.exe -m pip install -r requirements-dev.txt
```

- La sesión se selecciona por `target` cuando el usuario menciona Spotify o YouTube Music.
- Sin target, se prefiere la sesión actual reproduciendo, luego una única sesión reproduciendo.
- Varias sesiones activas sin una selección segura producen `ambiguous_session`.
- El volumen de Windows continúa usando WM_APPCOMMAND.
- El volumen interno de Spotify no está implementado.

Cada ejecución devuelve `ActionExecutionResult` con estado `confirmed`, `sent_unconfirmed`, `failed`, `unsupported` o `rejected`. Una orden solo se describe como realizada cuando el estado posterior fue comprobado.

Si GSMTC no está disponible o no encuentra una sesión genérica, Airi puede enviar una única orden WM_APPCOMMAND como fallback. Ese fallback siempre queda como `sent_unconfirmed`; nunca se presenta como confirmado. Para un target explícito sin sesión compatible no se usa fallback genérico.

La actividad reciente registra también el destino, ejecutor y resultado. No muestra HWND, stack traces ni excepciones internas.

## Diagnóstico

Desde la raíz del repositorio:

```powershell
.\\.venv\\Scripts\\python.exe services/api/scripts/list_media_sessions.py
```

La utilidad solo enumera source id, estado, título y artista. No ejecuta controles.

Limitaciones actuales:

- No todos los reproductores exponen GSMTC.
- Next/previous solo se confirma si cambian título o artista.
- No existe Spotify OAuth/Web API ni volumen interno de Spotify.
- El router determinístico es el fast path; Ollama solo traduce lenguaje ambiguo a una intención validada y nunca controla GSMTC directamente.
## Diagnóstico directo

Para separar problemas de routing de problemas del executor GSMTC, usa el
script que reutiliza exactamente el mismo adaptador del endpoint `/chat`:

```powershell
.\.venv\Scripts\python.exe services/api/scripts/execute_media_action.py --action media_pause --target spotify
.\.venv\Scripts\python.exe services/api/scripts/execute_media_action.py --action media_play --target spotify
.\.venv\Scripts\python.exe services/api/scripts/execute_media_action.py --action media_next --target spotify
```

Acciones permitidas: `media_pause`, `media_play`, `media_next`,
`media_previous`, `media_stop`. Targets: `spotify`, `youtube_music` y
`active_media`. El script imprime un único JSON con `status`, `executor`,
`before_state`, `after_state` y `confirmed`; no acepta rutas ni ejecutables.
