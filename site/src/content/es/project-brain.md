## Por qué existe

Hacerse cargo de un código ajeno para un cliente genera mucho conocimiento en las dos primeras semanas: de qué respondes, quién sabe qué, qué se decidió y por qué, qué estás esperando, qué hace el código de verdad frente a lo que dice el traspaso. Claude no recuerda nada de eso de una sesión a otra, y un único fichero de notas deja de servir hacia la tercera semana, cuando leerlo cuesta un contexto entero.

Un cerebro de proyecto es una carpeta de nodos Markdown pequeños con un índice. Claude lee el índice y después solo los nodos que la tarea necesita.

| Solución habitual | Qué falla | Con un cerebro |
|---|---|---|
| Un fichero de notas largo | A la tercera semana leerlo cuesta un contexto entero | Un índice y un nodo por tema |
| Notas dentro del repositorio del producto | Los documentos del cliente y las evaluaciones acaban en el historial del producto | Un repositorio privado aparte, con un `.gitignore` de lista blanca |
| Preguntas dispersas por el chat | Nadie sabe qué se preguntó, a quién ni qué se respondió | Cada pregunta dirigida a una persona, con estado y prioridad |
| «Estamos esperando al cliente» | El trabajo se para hasta que llega | Un registro de dependencias en el que cada una tiene alternativa |
| Una revisión de código llena de arreglos | Se discuten los arreglos antes de acordar el problema | Primero la evaluación: síntomas y diagnóstico, sin remedios |
| Un plan en horas | El miércoles ya no vale | Actividades, su orden y de qué depende cada una |

## Dónde encaja

Se hizo para hacerse cargo de un código existente, y ahí se aplica entero. Para un desarrollo nuevo, un proyecto de investigación o un trabajo interno, `init --no-assessment` deja fuera la evaluación y las revisiones de código, y «cliente» pasa a ser quien te tiene que dar algo: un equipo de plataforma, un proveedor, un patrocinador.

Para un trabajo de pocos días, o en el que no hay que esperar a nadie, es demasiado. Basta con [`memoria`](../memoria/), y la skill lo dice en lugar de montar la estructura.

## Qué hay en un cerebro

```
<carpeta de trabajo>/    su propio repositorio git privado
  CLAUDE.md              reglas permanentes, entre marcas project-brain
  .gitignore             lista blanca: brain/, app/, CLAUDE.md, README.md
  brain/
    00_INDEX.md          una línea por nodo; se lee primero
    mandate.md           de qué respondes, paquetes de trabajo, qué queda fuera
    people.md            roles, equipos, quién debe qué
    decisions.md         fechadas, solo se añade, con su motivo
    questions.md         elementos Q: for, status, priority, affects, answer
    dependencies.md      elementos D: team, needed, blocks, status, fallback
    calendar.md          etapas, actividades numeradas, "Waits for: ..."
    assessment/          hallazgos por área: severidad, confianza, pruebas
    codebase/            revisiones de solo lectura, tal como se escribieron
    log/                 un fichero por día trabajado (o bitacora/)
    sources/             extractos en texto de los documentos del plan
```

En la carpeta de trabajo suelen estar también los documentos del cliente, y por eso el `.gitignore` es una lista blanca: no se versiona nada que no esté nombrado.

## Los elementos tienen una forma fija

Las preguntas, las dependencias y los hallazgos se escriben siempre igual, de modo que una persona, Claude, un script y la aplicación los leen de la misma manera.

```
### Q5 · Which CI plan does the organisation pay for?
- for: Sponsor
- status: ready
- priority: high
- affects: 4, D2
- raised: 2027-03-01
- asked: —
- answer: —

La pregunta completa, tal como se le haría a la persona, con
la prueba que la motivó.
```

Los identificadores no se reutilizan ni se renumeran. Un elemento cerrado se queda donde está y cambia de estado. Cada dato dice de dónde salió, cuándo, y si está `verified` (leído o ejecutado), `inferred` o solo `reported` por un documento o una persona. Una nota de traspaso que dice «todos los tests pasan» es `reported` hasta que alguien los ejecuta.

Los nombres de los campos, los estados y las palabras clave del calendario (`Stage`, `Waits for:`, `Done`) van en inglés, porque son lo que leen los scripts y la aplicación. El contenido puede ir en cualquier idioma.

## Comandos

| Di | Qué ocurre |
|---|---|
| `/project-brain init` | Pregunta una sola vez por el proyecto, tu papel, el cliente, el repositorio del producto y las personas; monta el cerebro y ejecuta `git init` |
| `/project-brain day` | Crea el fichero de bitácora de hoy y anota literalmente tu indicación de rumbo |
| `/project-brain ask <persona>` | Redacta un mensaje con las preguntas abiertas para esa persona, para que lo envíes tú |
| `/project-brain status` | Preguntas por persona, dependencias en riesgo, hallazgos por severidad, la etapa actual del calendario y el último día de bitácora |
| `/project-brain assess <área>` | Una revisión de solo lectura escrita como hallazgos: síntoma, diagnóstico, por qué importa |
| `/project-brain check` | Valida cada elemento contra el formato e informa; no corrige |
| `/project-brain app` | Instala o arranca la aplicación |

Los scripts que hay detrás (`init.py`, `new_day.py`, `status.py`, `check.py`) solo necesitan Python 3.9 o posterior y funcionan sin Claude.

## Evaluar antes de remediar

Un hallazgo describe lo que se observa y por qué, con pruebas, y ahí se detiene.

```
### REPO-01 · The CI workflow has never passed on main
- severity: high
- confidence: verified
- evidence: `gh run list --branch main` (88 runs, 0 success)

**Symptom.** Lo que se observa, con cifras.
**Diagnosis.** Por qué ocurre, hasta donde llegan las pruebas.
**Why it matters.** La consecuencia para la entrega o el cliente.
```

Un hallazgo con el arreglo incluido abre la discusión sobre el arreglo antes de que nadie haya acordado el problema. Los remedios se escriben después, en ficheros aparte, cuando los pides. Los hallazgos se redactan de forma que el responsable anterior pueda leerlos sin sentirse culpado, y la evaluación también dice lo que está bien.

## La aplicación

`python app/server.py --open` sirve una vista de solo lectura del cerebro en 127.0.0.1: una página de hoy, el calendario con cada dependencia resuelta, las preguntas agrupadas por persona con «copiar como mensaje», las dependencias, los hallazgos con filtros y un informe imprimible, las decisiones, la bitácora y búsqueda de texto. Biblioteca estándar de Python en el servidor, HTML y JavaScript sin más en el navegador, sin compilación y sin red. El Markdown sigue siendo la única fuente de verdad; la aplicación nunca escribe. Su interfaz está en inglés.

## Con memoria

[`memoria`](../memoria/) es la nota de relevo: qué está en curso, qué viene después, cómo retomar. El cerebro es la base de conocimiento a la que apunta esa nota. Los datos, las decisiones y las preguntas viven solo en el cerebro; `_memoria.md` guarda punteros de una línea, como «ver brain/questions.md Q4».

## Lo que no hace

- **Enviar nada a nadie.** Redacta el mensaje; lo envías tú. Una pregunta pasa a `asked` solo cuando dices que ha salido.
- **Tocar el repositorio del producto.** Es de solo lectura hasta que digas otra cosa, y sus revisiones las hacen agentes de solo lectura que escriben un fichero cada uno en el cerebro.
- **Montarse dentro de un repositorio de producto.** `init` rechaza una carpeta que ya versiona otros ficheros, porque el `.gitignore` de lista blanca ocultaría allí cada fichero nuevo.
- **Hacer commit o push por su cuenta**, ni escribir el valor de un secreto en el cerebro. Nombra la variable y dónde está.
- **Corregir lo que señala `check`** si no se lo pides.
