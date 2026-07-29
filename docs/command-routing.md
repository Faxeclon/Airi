# Command Routing

Airi procesa las solicitudes locales en una cadena controlada:

1. Normaliza minúsculas, tildes y puntuación externa.
2. Retira invocaciones (`Airi`, `oye Airi`) y cortesía (`por favor`, `porfa`) solo para routing.
3. Conserva negaciones y preguntas como conversación o bloqueo.
4. Normaliza variantes imperativas directas (`abra` -> `abre`, `reanude` -> `reanuda`).
5. Requiere verbo y objetivo compatibles para multimedia.
6. Intenta una coincidencia determinística; la coincidencia fuzzy usa umbral `0.85`.
7. Las decisiones de Ollama requieren confianza mínima `0.90` y un objetivo válido.
8. Solo se ejecutan `action_id` incluidos en la whitelist.
9. Abrir, cerrar, buscar o enfocar puede requerir confirmación; los controles multimedia no cambian el foco.

La limpieza se aplica al texto de routing. El mensaje original se conserva para conversación e historial.

## Ejemplos

Válidos:

- `por favor abre Spotify` -> `open_spotify`
- `Airi, por favor abre Spotify` -> `open_spotify`
- `reanude la música`, `ranude Spotify` -> `media_play`
- `dale play`, `pon play` -> `media_play`
- `dale pausa a la música` -> `media_pause`
- `sube el volumen`, `sube el volumen de Windows` -> volumen del sistema Windows
- `baja el volumen del sistema` -> volumen del sistema Windows

No ejecutables:

- `por favor no abras Spotify`
- `por favor explícame cómo abrir Spotify`
- `qué significa darle play`
- `no le des play`
- `por qué no funciona el play`

## Volumen

Los IDs internos `volume_up`, `volume_down` y `volume_mute` representan el volumen del sistema Windows y usan WM_APPCOMMAND.

Las frases que mencionan `Spotify`, una canción, reproducción o reproductor se consideran volumen específico del reproductor. Esa integración todavía no existe, por lo que Airi responde de forma controlada y no modifica Windows:

> Todavía no tengo conectado el volumen interno de Spotify. Puedo ajustar el volumen de Windows.

Los porcentajes tampoco están implementados. Airi informa la limitación sin enviar un comando.

Frases como `sube la música`, `baja la música`, `pon la música más fuerte` o `haz que suene más bajo` son ambiguas. Airi pide aclarar si se trata del volumen de Windows o del reproductor y no ejecuta ningún comando.

`pon Spotify` puede abrir Spotify, pero `pon Spotify al 50 por ciento` se interpreta primero como porcentaje de volumen interno de Spotify y devuelve una limitación controlada; nunca abre Spotify.

Los comandos de transporte pasan después del routing a GSMTC, donde la acción solo se marca como confirmada si el estado posterior se verifica. Sin esa evidencia, la respuesta es neutral y queda registrada como `sent_unconfirmed`.

## Respuestas controladas

Si una frase tiene intención explícita pero no produce una decisión válida, el router devuelve un warning controlado. No se envía al runtime conversacional para que afirme una ejecución inexistente.
