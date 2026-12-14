# Trampas del entorno y piezas retiradas
`¤tareas-glamping`

> Lo que cualquier sesión de rol tiene que saber antes de trabajar en este repositorio: los fallos del entorno que ya costaron tiempo y lo que se retiró y no se vuelve a crear. Cada rol añade aquí las suyas. Lo retirado cita su ADR o el sha de `main` que lo decidió. Árbitro de forma: `tests/test_archivo_tareas.py` (A9). Origen: T-564, que adapta una práctica de Evydentia.

## Trampas del entorno

| Trampa | Síntoma | Qué hacer | Aporta | Fecha |
| :--- | :--- | :--- | :--- | :--- |
| Heredocs de Bash (`python - <<'EOF'`) con barras invertidas | `\n`, `\U` o `\d` llegan cambiados al archivo o rompen la cadena en Windows | Para textos con barras invertidas, usa las herramientas Write o Edit, no un heredoc | Tech Lead | 2026-12-07 |
| Rutas `/tmp/...` de Git Bash dentro de código Python | El script no encuentra el archivo: Git Bash solo traduce `/tmp` en los argumentos, no dentro del código | Dentro del código, usa una ruta relativa o de unidad (`C:/...`), o pasa la ruta como argumento | Tech Lead | 2026-12-13 |
| `sed -i` sobre archivos con CRLF | El archivo pasa a LF y el diff marca todas las líneas como cambiadas | Edita con Edit o con un script que conserve el salto de línea; compara con `git diff --ignore-cr-at-eol` | Tech Lead | 2026-12-13 |
| Comando de pruebas compuesto (con `;`, `&&`, `pipe` o `cd`) | `mcp_close_session` rechaza el cierre con `COMANDO_DE_TESTS_COMPUESTO` y la sesión entera queda sin certificar; `python -m pytest` tampoco cuenta como comando de pruebas | Lanza el arnés con una llamada sola (`ejecutar_arnes_glamping.bat`) o `pytest` sin encadenar, desde el principio de la sesión; si ya hubo uno compuesto, cierra como `fallo_honesto` | Tech Lead | 2026-12-13 |
| Ids con sufijo (`T-438-b`) | La ficha se queda sin prompt: `generar_prompts.py` y `test_especificacion.py` solo reconocen `T-<número>` | Las fichas hijas llevan id numérico (`T-<n>`) | Arquitecto | 2026-12-07 |

## Retirado (no recrear)

| Qué | Fecha | Decisión | En su lugar |
| :--- | :--- | :--- | :--- |
| Sala `operaciones` | 2026-10-31 | ADR-0007 | El PMS definitivo, a través de `pms_conector` |
| Librerías no oficiales de WhatsApp (`baileys`, `whatsapp-web.js`, `whatsmeow`) | 2026-10-30 | ADR-0003 | La API oficial de WhatsApp Cloud (`canal_whatsapp`); lo hace valer `tests/test_canal_oficial.py` |

---

© 2026 Juan Carlos Proaño. Todos los derechos reservados.
