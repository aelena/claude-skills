## Por qué existe

BPMN es el formato estándar de los diagramas de proceso: los diagramas de flujo con lanes, gateways y eventos que exportan herramientas como Camunda, Bizagi o Signavio. El diagrama es preciso, y casi nadie fuera del equipo que lo dibujó lo lee. Lo que la gente lee es prosa, que se puede buscar, versionar y pasar a un modelo de lenguaje.

Al escribir esa prosa a mano es cuando los procesos se reescriben sin que nadie lo note. Un gateway paralelo narrado como una secuencia es el error clásico: el documento se lee bien y describe un proceso que no existe.

Esta skill hace que la traducción sea estructurada y repetible, con una regla por encima de las demás. El diagrama es la fuente de verdad y los documentos son derivados.

## Tres reglas

1. **No inventar nunca un flujo que el diagrama no muestra.** Si un gateway no tiene expresión de condición, la especificación dice que los criterios no están especificados.
2. **Sacar a la luz los huecos.** Los elementos sin nombre, los esquemas que faltan y las ramas ambiguas van a una sección de «Open questions».
3. **Conservar los ids de los elementos.** Cada paso lleva el id del elemento BPMN del que procede, como comentario HTML, para que una ejecución posterior sobre un diagrama actualizado pueda saber qué ha cambiado.

## Qué obtienes

A partir de un proceso de préstamos con dos pools, tres lanes, un gateway exclusivo y un temporizador de frontera:

```
# Loan Application Processing

## 4. Main flow (happy path)

1. **Applicant** submits the application via the bank's portal.
   <!-- bpmn:userTask id="Task_Submit" -->
2. **Intake Officer** pulls the credit report (system call).
3. **Underwriter** reviews credit and risk.

## 6. Exception flows

### 6.1 Underwriter review timeout (5 business days)

If the **Underwriter** has not completed *Review credit and risk*
within 5 business days, a boundary timer event fires...

## 11. Open questions

- What constitutes "acceptable risk"? The gateway condition is
  not formalized in the diagram.
```

El mismo diagrama puede dar un `specs.md` para ingeniería, un `prd.md` para negocio, o ambos. Se diferencian en la audiencia, el vocabulario y los elementos que destacan: un PRD suele dejar fuera los flujos de excepción, y una especificación no puede. En el repositorio hay [tres ejemplos resueltos](https://github.com/aelena/claude-skills/tree/main/bpmnemonic/examples).

## Cómo lee un diagrama

| En el diagrama | En el documento |
|---|---|
| Pools | Actores o sistemas externos |
| Lanes | Roles |
| Tareas de cualquier tipo | Pasos numerados, cada uno con quién actúa |
| Gateways | Puntos de bifurcación: la rama por defecto o de éxito es el camino feliz, y las demás pasan a flujos alternativos |
| Eventos de frontera (error, temporizador, escalado) | Flujos de excepción |
| Flujos de mensaje entre pools | Puntos de integración |

Si ninguna rama de un gateway se identifica como la de éxito, no elige una en silencio. Pregunta, o lo anota como pregunta abierta.

## Modos

| Argumento | Qué ocurre |
|---|---|
| *(ninguno)* | Hace inventario del fichero, recomienda un formato, confirma y genera |
| `spec [ruta]` | Genera `specs.md` |
| `prd [ruta]` | Genera `prd.md` |
| `both [ruta]` | Genera ambos, enlazados entre sí |
| `analyze [ruta]` | Informa del número de elementos y de una valoración de complejidad; no escribe nada |

Sin ruta usa el único fichero `.bpmn` del proyecto, o los lista y pregunta cuando hay varios.

## Lo que no hace

- **Modificar el fichero `.bpmn`.** Solo escribe Markdown.
- **Sobrescribir un documento sin enseñarlo.** Muestra primero una vista previa, y un diff cuando el fichero ya existe, porque puede contener añadidos hechos a mano.
- **Tapar un defecto del diagrama.** Una tarea sin nombre se escribe como `[unnamed task: needs label]`, con su id, y se lista entre las preguntas abiertas.
- **Incrustar una tabla de decisión grande.** La resume y recomienda un documento aparte.
