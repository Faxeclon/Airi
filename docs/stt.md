# STT local aislado

Airi ejecuta `faster-whisper` en un proceso hijo persistente creado con
`multiprocessing` y `spawn`. FastAPI no carga `WhisperModel`,
`faster_whisper` ni `ctranslate2` en su proceso principal. Si el runtime nativo
falla, el worker se marca como caído y `/stt/transcribe` devuelve `503` con un
error controlado; el API permanece vivo y el siguiente intento puede iniciar
un worker nuevo.

Configuración útil en `.env`:

```env
AIRI_STT_MODEL=base
AIRI_STT_DEVICE=auto
AIRI_STT_COMPUTE_TYPE=auto
AIRI_STT_PROCESS_ISOLATION=true
AIRI_STT_WORKER_TIMEOUT_SECONDS=90
AIRI_STT_PRELOAD=false
```

Para diagnosticar el runtime fuera de FastAPI:

```powershell
.\.venv\Scripts\python.exe services/api/scripts/diagnose_stt.py --device cpu --compute-type int8 --model tiny
```

El script imprime versiones, configuración, carga del modelo y tiempos sin
mostrar audio ni transcripciones completas. Para probar un archivo local se
puede añadir `--audio <ruta-controlada>`.

Estados relevantes para el cliente:

- `success`: transcripción disponible.
- `worker_crashed`: el proceso nativo terminó inesperadamente.
- `timeout`: el worker no respondió dentro del límite.
- `unavailable`: el modelo no pudo iniciar.
- `failed`: el formato fue aceptado, pero la transcripción falló.

Los audios solo se escriben temporalmente dentro del worker y se eliminan al
terminar cada solicitud.
