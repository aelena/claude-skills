## Por qué existe

A un proyecto que se va a enseñar a alguien se le juzga por algo más que por funcionar. Quien lo lee quiere saber qué problema resuelve, si el resultado se puede reproducir, qué se midió y qué queda sin demostrar. La mayoría de los README no responden a nada de eso, y algunos responden con cifras que nadie midió.

Esta skill mide un proyecto con un listón de calidad y hace que cada afirmación se apoye en una prueba: un fichero, un comando con su resultado o un resultado fechado. La regla de fondo es corta. Una afirmación sin pruebas no se escribe.

## El rigor depende de la clase

Primero lee el repositorio y clasifica el trabajo, y dice qué clase ha elegido y por qué.

| Clase | Qué es | Qué se aplica |
|---|---|---|
| **Experiment** | Trabajo exploratorio y acotado | Documentar la pregunta, el montaje, los resultados, las limitaciones y cómo reproducirlo |
| **Portfolio-grade** | Un proyecto con sustancia, pensado para mostrarse profesionalmente | Todos los criterios básicos aplicables, más los de IA cuando un modelo dirige el comportamiento |
| **Production-candidate** | Software pensado para un uso operativo real | Todo lo anterior, más una lista de lo que aún haría falta para un despliegue real |

No convierte una herramienta pequeña en una plataforma empresarial para cumplir una lista.

## Tres modos

| Argumento | Qué ocurre |
|---|---|
| *(ninguno)* | `review` si el proyecto ya tiene código, y `spec` si no |
| `spec` | Escribe o actualiza `SPECS.md` antes de implementar: el problema, el alcance, criterios de aceptación con ids estables, alternativas, arquitectura y estrategia de evaluación |
| `review` | Comprueba los criterios contra el repositorio real y escribe `QUALITY.md` con un veredicto |
| `case-study` | Escribe el README para que cuente el problema, la línea base, los resultados medidos, un escenario de fallo y las limitaciones |

Una ruta como argumento limita el trabajo a un proyecto dentro de un monorepo.

## Los criterios

Doce criterios básicos: relevancia de negocio, arquitectura, calidad de ingeniería, reproducibilidad, corrección, seguridad y privacidad, fiabilidad, operabilidad, rendimiento y coste, entrega, documentación y relevancia ejecutiva.

Otros diez se aplican cuando un modelo o un agente influye de verdad en el comportamiento. Cubren el conjunto de evaluación, la línea base, el control de regresiones, la trazabilidad, el contenido no fiable y si la autoridad se queda fuera del modelo. Solo se cargan en los proyectos que los necesitan.

Cada criterio recibe uno de cuatro estados, y cada estado está definido:

| Estado | Significado |
|---|---|
| PASS | La prueba se inspeccionó o se produjo en esta revisión, o el repositorio tiene un resultado fechado que sigue correspondiendo al código |
| FAIL | Se comprobó, y el criterio no se cumple |
| NOT TESTED | No se pudo comprobar aquí, con el motivo: faltan credenciales, no hay entorno de ejecución, no hay acceso |
| NOT APPLICABLE | El criterio no se aplica a este proyecto o clase, con el motivo |

«No se pudo comprobar» y «no se aplica» no se mezclan. Una afirmación del README no es prueba de sí misma.

## Qué obtienes

```
Verdict: CONDITIONAL

The classifier beats the keyword baseline on the versioned
evaluation set and the run is reproducible from a clean clone.
The verdict is conditional because prompt-injection behavior
was not tested and cost was estimated, not measured.

Gate                 | Status     | Evidence or reason
---------------------|------------|------------------------------
Reproducibility      | PASS       | uv.lock, .env.example; the
                     |            | quickstart was followed from
                     |            | a clean clone
Security and privacy | FAIL       | No threat model
Performance and cost | NOT TESTED | Cost per invoice is an
                     |            | estimate, not a measurement
```

Es del [ejemplo resuelto](https://github.com/aelena/claude-skills/blob/main/portfolio-quality/examples/QUALITY.md) del repositorio, un proyecto ficticio que termina en CONDITIONAL. El registro lista además los comandos exactos que se ejecutaron con su resultado, y los huecos ordenados por gravedad con un siguiente paso para cada uno.

## Veredictos

| Veredicto | Cuándo |
|---|---|
| EXPERIMENT | Clasificado como experimento, y documentado como tal |
| PORTFOLIO-READY | Todos los criterios básicos aplicables pasan o tienen una exclusión justificada |
| CONDITIONAL | No falla ningún criterio importante, pero al menos uno está NOT TESTED o tiene un hueco menor |
| NOT READY | Falla un criterio importante |

Un criterio es importante cuando su fallo engañaría a quien se fía del veredicto. La reproducibilidad, la corrección y la seguridad y privacidad lo son siempre, y también cualquier criterio que respalde algo que el README afirma.

El veredicto puede ser CONDITIONAL, y muchas veces debería serlo. Si ya existe un `QUALITY.md`, es el registro anterior y no una prueba: cada criterio se vuelve a comprobar y ningún estado se hereda.

## Lo que no hace

- **Escribir un resultado que no ha observado.** Ni clientes, ni benchmarks, ni certificaciones, ni despliegues inventados. Cada cifra va etiquetada como medida, simulada, estimada u objetivo.
- **Mover la portería.** Nunca redefine en silencio un criterio de aceptación para que una comprobación pase.
- **Cambiar tu alcance, tu arquitectura o tus dependencias** para cumplir un criterio. Informa del hueco.
- **Escribir `SPECS.md`, `QUALITY.md` o el README** sin enseñar antes el cambio.
- **Ejecutar sin preguntar el código de un repositorio ajeno.** Una compilación o una batería de tests ejecuta lo que haya en el repositorio, así que en uno que no has escrito tú pregunta antes, y anota como NOT TESTED la comprobación que rechaces.
- **Llamar a nada «listo para producción».** PORTFOLIO-READY no es una certificación de producción.
