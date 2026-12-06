## Por qué existe

Con los badges de un README es fácil equivocarse de dos maneras. Una es el badge que afirma algo que el repositorio no tiene: un badge de cobertura sin servicio de cobertura detrás, o uno de build que apunta a un workflow que cambió de nombre. La otra es el muro, veinte badges en fila que nadie lee.

Esta skill trata un badge como una afirmación que necesita pruebas. Mira lo que el repositorio es de verdad, añade los badges que le corresponden, los agrupa para que sigan siendo legibles y comprueba que cada uno se muestra bien.

## Cómo funciona

1. **Lee el README** y anota los badges que ya haya.
2. **Establece `owner/repo`** a partir del remoto de git, después del manifiesto y después de los enlaces del README. La mayoría de los badges dinámicos lo necesitan, así que no continúa con una suposición.
3. **Detecta**, categoría por categoría, los ficheros que justifican un badge.
4. **Compone el bloque**, agrupado y ordenado, con un único estilo.
5. **Enseña el bloque y el diff** antes de escribir.
6. **Verifica** cada badge dinámico contra shields.io e informa de lo que dice cada uno en ese momento.

## Qué detecta

| Prioridad | Categoría | Busca |
|---|---|---|
| 1 | Estado | GitHub Actions, GitLab CI, CircleCI, Travis, Jenkins, Azure Pipelines |
| 1 | Paquete | npm, PyPI, crates.io, Maven, NuGet, RubyGems, Go, Packagist, Hex, pub.dev |
| 1 | Meta | Licencia, lenguaje principal, tamaño del repo, último commit |
| 2 | Calidad | Codecov, Coveralls, Codacy, Code Climate, SonarCloud, linters |
| 2 | Comunidad | Discord, Slack, discusiones, contribuidores |
| 2 | Documentación | Web de documentación, documentación de API, Storybook |
| 3 | Actividad | Estrellas, forks, issues, pull requests, actividad de commits, descargas |

Prefiere los badges dinámicos, que se actualizan solos desde el servicio, y usa uno estático solo donde no existe un endpoint en vivo.

## Qué obtienes

Los badges van entre dos marcadores, para que una ejecución posterior pueda refrescarlos sin tocar nada más:

```
<!-- badges-start -->
[![CI](https://img.shields.io/github/actions/workflow/status/acme/widget-toolkit/ci.yml?style=flat&logo=github)](...)
[![npm](https://img.shields.io/npm/v/widget-toolkit?style=flat&logo=npm)](...)
[![License](https://img.shields.io/github/license/acme/widget-toolkit?style=flat)](...)
<!-- badges-end -->
```

Junto con un resumen que nombra la prueba de cada uno:

```
Category | Badge       | Source
---------|-------------|--------------------------
Build    | CI          | .github/workflows/ci.yml
Package  | npm version | package.json
Meta     | License     | LICENSE (MIT)
```

Los badges que encabezan [el README de este repositorio](https://github.com/aelena/claude-skills#readme) se añadieron con ella.

## Modos

| Argumento | Qué ocurre |
|---|---|
| *(ninguno)* | Detecta e inserta los badges de prioridad 1 y 2 |
| `preview` | Muestra el Markdown de los badges; no cambia ningún fichero |
| `minimal` | Solo prioridad 1: estado del build, versión y licencia |
| `full` | Todos los badges aplicables, incluidas las métricas de actividad |
| `update` | Vuelve a detectar y refresca el bloque gestionado, sin tocar los badges manuales |
| `remove` | Borra el bloque gestionado |
| `--style <estilo>` | `flat` (por defecto), `flat-square`, `plastic`, `for-the-badge`, `social` |

Si el README ya tiene badges con un estilo y no indicas ninguno, usa el mismo.

## Lo que no hace

- **Añadir un badge sin pruebas.** Cada uno necesita un fichero de configuración, una entrada en el manifiesto o una petición explícita.
- **Adivinar un nombre.** El nombre del paquete sale del manifiesto y el del workflow de `.github/workflows/`.
- **Escribir un valor fijo**, como un número de versión, donde existe un endpoint dinámico.
- **Insertar un badge roto.** Lo que no puede resolver se omite y se lista en el resumen.
- **Tocar nada fuera de los marcadores.** Los badges y el contenido del resto del README son tuyos; solo los cambia tras un sí explícito.
