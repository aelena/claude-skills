## Por qué existe

Claude empieza cada sesión en blanco. Lo que sobrevive hoy es demasiado duradero o demasiado crudo:

- **CLAUDE.md y la memoria automática** guardan hechos que siguen siendo ciertos durante meses. No son el sitio para «la migración está a medias en `feat/queue`, con los tests en rojo a propósito».
- **`claude --resume`** guarda la transcripción entera, detrás de un id que hay que localizar entre decenas de sesiones.
- **Los mensajes de commit** dicen qué cambió. No dicen qué se descartó, qué está esperando a quién ni qué viene después.

Así que acababa escribiendo la misma instrucción en un proyecto tras otro:

> Mantén un `_memoria.md` sin versionar, con el comando para retomar y un registro de por dónde vamos.

Esta skill convierte eso en algo que ocurre sin pedirlo, y arregla lo que fallaba cuando lo hacía a mano.

## A mano, y con la skill

| A mano | Con la skill |
|---|---|
| El id para retomar era el que alguien se acordó de pegar, casi siempre antiguo | El hook de `SessionStart` escribe el id actual y la carpeta donde empezó la sesión, y conserva hasta cinco anteriores que aún se puedan retomar |
| Claude solo leía el fichero si se lo decías | El hook lo carga en el contexto al arrancar, al retomar, tras un `/clear` y tras una compactación |
| Una sesión que terminaba de golpe no dejaba rastro | El hook de `SessionEnd` añade sus commits en «Unlogged sessions» para que la siguiente los incorpore |
| Una decisión que cambiaba se sobrescribía y se perdía su motivo | Cada decisión lleva su fecha y su sesión; la que se sustituye se queda, marcada y con su motivo |
| Claude decía «eso nunca lo hablamos» de memoria | Antes mira el fichero, git y las sesiones anteriores, y dice dónde ha buscado |
| Lo que se dijo, más allá del resumen, quedaba enterrado en las transcripciones | `/memoria recall <texto>` busca en las sesiones anteriores del proyecto |
| Al compactar una sesión larga se perdían decisiones sin guardar | El hook de `PreCompact` pide que el resumen las conserve, y se guardan justo después |
| Una clave pegada podía quedarse en el fichero sin que nadie la viera | El hook de `SessionStart` avisa con el número de línea, sin repetir el valor |
| En cada repo había que añadir a mano la línea de `.git/info/exclude` | Se añade sola, y avisa si el fichero llega a estar versionado |
| El fichero crecía sin límite | A partir de unos 9 KB el hook carga un extracto, con las secciones más útiles primero, e indica lo que ha dejado fuera; `/memoria prune` recorta el fichero |

## Cómo es una sesión

Casi siempre no haces nada. Abres una sesión en un repo que tiene `_memoria.md` y la primera respuesta empieza por dónde lo dejaste:

```
> seguimos

Dónde lo dejamos: el triaje con IA está publicado (c4098d2).
Lo siguiente es el planificador y las alertas. Queda una
pregunta abierta: el posicionamiento, pendiente de dos
llamadas con clientes potenciales.
```

En un repo que no lo tiene, Claude se ofrece una vez a crearlo. Nunca lo crea sin preguntar, porque no todos los repos lo merecen.

| Dices | Efecto |
|---|---|
| `/memoria init` | Crea `_memoria.md` desde la plantilla y rellena lo que se puede comprobar |
| `/memoria save`, «update memoria», «save where we are» | Actualiza Now, Done, Decisions, Open questions, Next y Running it |
| `/memoria`, «where did we leave off» | Un resumen de cinco líneas |
| `/memoria recall <texto>`, «why did we decide X» | Busca en las sesiones anteriores del proyecto y muestra pasajes con fecha |
| `/memoria prune` | Condensa las entradas antiguas de Done y quita las preguntas ya resueltas |

## El fichero

Siete secciones, cada una con una función. El bloque de arriba es del hook; el resto es tuyo y de Claude.

```
# _memoria — <proyecto>

## Resume           id de sesión y comando para retomar (lo escribe el hook)
## Now              lo que está en curso
## Repo             remoto, rama, rarezas del historial, avisos
## Running it       comandos, puertos, nombres de variables (nunca valores)
## Done             con fecha y hash de commit
## Decisions        fecha, sesión y motivo; las sustituidas se quedan
## Open questions
## Next             numerado, cada punto abarcable de una sentada
```

En el repositorio hay un [ejemplo completo](https://github.com/aelena/claude-skills/blob/main/memoria/examples/_memoria.md), anonimizado a partir de un proyecto real.

## Instalación

1. Instala la skill desde la raíz del repo: `./install.sh memoria`, o `.\install.ps1 -Skills memoria` en Windows.
2. Añade el bloque de hooks de [`example-settings.json`](https://github.com/aelena/claude-skills/blob/main/memoria/example-settings.json) a `~/.claude/settings.json`. Añádelo sin sobrescribir; puede convivir con otros hooks.
3. Reinicia Claude Code.

Necesita `bash` y `git`, y en Windows basta con Git Bash. No usa `jq` ni accede a la red. `/memoria recall` necesita además Node, y llega hasta donde Claude Code conserve las transcripciones: 30 días por defecto.

Los hooks son opcionales. Sin ellos la skill sigue funcionando en cualquier agente: leer el fichero al empezar la sesión y guardarlo al terminar están descritos como pasos normales. Lo que se pierde es la parte automática.

## Configuración

Variables de entorno, todas opcionales:

| Variable | Por defecto | Significado |
|---|---|---|
| `MEMORIA_FILE` | `_memoria.md` | Nombre del fichero en la raíz del proyecto |
| `MEMORIA_MAX_CHARS` | `9700` | Tamaño de lo que se carga al iniciar la sesión, en bytes. Mantenlo por debajo de 10.000, donde Claude Code recorta la salida del hook a una vista previa |
| `MEMORIA_HISTORY` | `5` | Ids de sesiones anteriores que se conservan en el bloque Resume; se quitan las que ya no tienen transcripción |
| `MEMORIA_STATE_DIR` | `~/.claude/memoria` | Estado por sesión y `memoria.log` |

## Lo que no hace

- **Subir el fichero al repositorio.** Se excluye mediante `.git/info/exclude`, así que ni siquiera toca tu `.gitignore`.
- **Guardar secretos.** El fichero anota los nombres de las variables de entorno y dónde están, nunca sus valores.
- **Bloquear una sesión.** Los hooks siempre salen con código 0 y escriben en `~/.claude/memoria/memoria.log`. Un hook roto te cuesta el resumen y nada más.
- **Reescribir un fichero que no ha creado.** Un `_memoria.md` escrito a mano, sin los marcadores de Resume, se deja como está; el hook le pide a Claude que lo convierta contigo.
