## Por qué existe

Un modelo de lenguaje que aterriza en un repositorio tiene que averiguar qué importa leyendo aquí y allá. `llms.txt` se lo dice directamente. El fichero es una propuesta de [llmstxt.org](https://llmstxt.org/): el nombre del proyecto, un resumen de una frase y la documentación canónica en orden de prioridad, todo lo bastante pequeño para caber en el contexto de un modelo. Es un índice escrito para un lector con la atención limitada.

El formato es sencillo y es fácil equivocarse en los detalles: un segundo H1, un encabezado demasiado profundo, un enlace a un fichero que se movió. Lo difícil es la parte editorial. Un índice generado que lista todos los Markdown del repo es válido y no sirve para nada.

Por eso esta skill selecciona. La gracia del fichero está en lo que deja fuera.

## Qué produce

```
# acme-cli

> Command-line client for the Acme API, with offline mode and
> shell completions.

## Docs
- [Getting started](docs/getting-started.md): install, auth,
  first request
- [Configuration](docs/config.md): config file format and
  environment variables

## Optional
- [Changelog](CHANGELOG.md): release history
```

`## Optional` tiene un significado definido en el formato: un modelo con poco contexto puede saltárselo. Ahí va todo lo que no es esencial, y nada que lo sea.

El [`llms.txt`](https://github.com/aelena/claude-skills/blob/main/llms.txt) de este repositorio se mantiene con ella.

## Cómo funciona

1. **Descubre candidatos**: el manifiesto, los documentos de la raíz como el README y el changelog, todo lo que hay bajo `docs/` y otros Markdown a pocos niveles de profundidad.
2. **Lee y sintetiza** el nombre y el resumen de una frase a partir del manifiesto y del README.
3. **Clasifica los candidatos** en secciones: Docs, Examples, API Reference y Optional.
4. **Escribe el borrador** con la forma exacta que exige el formato.
5. **Lo valida** y corrige lo que falle.
6. **Te enseña el fichero**, o un diff respecto al existente, y lo escribe tras un sí.

## Modos

| Argumento | Qué ocurre |
|---|---|
| *(ninguno)* | Genera `llms.txt` en la raíz del repo |
| `full` | Genera además `llms-full.txt`, con el texto completo de cada documento local enlazado |
| `validate` | Revisa un `llms.txt` existente e informa de cada problema con su número de línea; no cambia nada |
| `update` | Refresca un fichero existente a partir del repo actual |

`update` trata el fichero existente como algo ya curado. Conserva los nombres de tus secciones, su orden y las descripciones que hayas escrito a mano; añade enlaces a los documentos nuevos y quita los que apuntan a algo que ya no existe.

## Qué comprueba la validación

- Exactamente un H1, y es la primera línea.
- Un resumen en blockquote justo después.
- Ningún encabezado más profundo que H2.
- Cada elemento de lista es `- [Título](url)` o `- [Título](url): descripción`.
- Cada enlace relativo lleva a un fichero que existe.
- No hay enlaces duplicados.

## Cómo se escribe el fichero

- El resumen es una frase factual en presente, sin lenguaje de marketing.
- Cada descripción es una línea de unas doce palabras que dice por qué importa el fichero, no lo que contiene literalmente.
- Dentro de una sección el orden es por importancia, porque un modelo puede dejar de leer a mitad.

## Lo que no hace

- **Inventar una URL.** Solo enlaza a ficheros que existen en el repo y a URLs que ya aparecen en el README o en el manifiesto.
- **Indexar un secreto.** Los ficheros con pinta de secreto (`.env*`, `*.pem`, `credentials*`) se omiten y te lo dice, igual que todo lo que esté en `.gitignore` o sea salida de compilación.
- **Sustituir un `llms.txt` existente** sin enseñar el diff y recibir un sí.
