## Por qué existe

Los analizadores de SEO clásico existen desde hace años. Un analizador puede decirte que hay una meta descripción. No puede decirte si es buena, ni si un párrafo se podría citar en un motor de respuestas sin la página que lo rodea.

Esa segunda pregunta importa ya tanto como la primera. ChatGPT, Perplexity y los AI Overviews de Google muestran contenido web porque lo leen, así que una web tiene que ser legible para un modelo de lenguaje además de para un rastreador. Eso es GEO, Generative Engine Optimization, y es la mitad interesante de esta skill: la mayoría de sus comprobaciones son de criterio, no de buscar patrones.

## ¿Y el AEO?

AEO, answer engine optimization, es el nombre más reciente para preparar las páginas de forma que un buscador pueda extraer una respuesta directa: fragmentos destacados, «Otras preguntas de los usuarios», asistentes de voz. La división habitual es que el AEO trata de ser extraído como respuesta y el GEO de ser citado cuando un modelo redacta una a partir de varias fuentes, pero no hay acuerdo sobre la frontera y las tácticas son las mismas.

Por eso el AEO queda cubierto por las comprobaciones de GEO y no puntúa dos veces. Las que sirven a las respuestas directas aparecen marcadas con `· AEO` en el informe: esquemas FAQ y HowTo, encabezados autónomos y en forma de pregunta seguidos de una respuesta directa, aperturas con definición, y listas y tablas de verdad. Pedir una «auditoría AEO» ejecuta la misma auditoría y empieza por esos hallazgos.

## Qué comprueba

- **30 comprobaciones de SEO clásico**: títulos, descripciones, canonicals, viewport, landmarks semánticos, texto alternativo, robots, sitemaps, etiquetas Open Graph y Twitter, y los antipatrones habituales.
- **37 comprobaciones de GEO**: `llms.txt`, cobertura de JSON-LD, esquemas FAQ, HowTo y Article, lo fácil que es recorrer el contenido, densidad de citas, código mostrado como captura de pantalla, renderizado en servidor.
- **Citabilidad**: de tres a cinco bloques de contenido representativos por ruta, cada uno puntuado con una rúbrica de cinco dimensiones. El informe da la mediana y la nota de cada bloque.
- **Rastreadores de IA**: el `robots.txt` evaluado frente a los rastreadores conocidos, por niveles, para ver a quién se deja entrar y a quién no.

El framework se detecta a partir de `package.json`, porque el mismo nombre de carpeta significa cosas distintas según el framework: Next.js (App Router y Pages Router), Astro, Nuxt, SvelteKit, Remix, Gatsby, Vue y HTML plano.

## El informe

Una nota y una puntuación por categoría, y después los hallazgos ordenados por gravedad, cada uno con su id, su deducción, todos los `fichero:línea` donde aparece y una corrección concreta.

```
Audit report: greenfield-startup.io

  SEO   F   23/100   4 high · 3 medium · 2 low
  GEO   F    1/100   6 high · 4 medium · 1 low

SEO  100 - 16 - 16 - 16 - 8 - 6 - 6 - 5 - 2 - 2 = 23

1. SEO-024  noindex left in production    high   -8
   app/dashboard/page.tsx:3
   A robots noindex tag survived from staging. That page is
   absent from Google, not ranked poorly.
```

La puntuación tiene que poder reproducirse a partir de los hallazgos listados, y la cuenta aparece impresa. En el repositorio hay dos ejemplos completos: [una web bien optimizada](https://github.com/aelena/claude-skills/blob/main/seo-geo-audit/examples/good-site-report.md) y [una web nueva típica](https://github.com/aelena/claude-skills/blob/main/seo-geo-audit/examples/bad-site-report.md).

## Modos

El argumento es un modo, no un destino. La skill lee el código del disco y audita el directorio actual salvo que le des una ruta.

| Argumento | Qué ocurre |
|---|---|
| *(ninguno)* | SEO y GEO sobre los ficheros de la raíz y las rutas principales, unos 30 ficheros |
| `deep` | Todas las rutas y páginas que encuentre en el repo |
| `seo` · `geo` | Solo esa mitad |
| `fix` | Tras la auditoría, propone un cambio por cada hallazgo grave y pregunta antes de cada uno |
| `<ruta>` | Audita ese directorio |
| `<nombre>.md` | Escribe el informe en ese fichero |
| `json` · `csv` · `sarif` | Escribe además el resultado en ese formato |
| `live <dominio>` | Añade la comprobación en vivo que se describe más abajo |

Los argumentos se combinan: `/seo-geo-audit deep geo report.md`.

## Salida para máquinas

El JSON es el único formato que se escribe directamente. El CSV y el SARIF se derivan de él con un script, así que los tres ficheros no pueden contradecirse. SARIF es el formato que lee el code scanning de GitHub, con lo que los hallazgos aparecen en la pestaña Security y en los pull requests.

El script valida la puntuación antes de escribir nada, y se niega cuando las cuentas no salen:

```
render-formats: audit.json failed validation (2 problems):
  - SEO-007: deduction -3 does not match the ladder
  - seo score is 71 but its findings sum to -40, giving 60

Nothing was written.
```

## La comprobación en vivo

La auditoría del código predice cómo tratarán la web los motores de respuestas. `live <dominio>` comprueba qué hacen hoy, siempre que el entorno ofrezca herramientas que devuelvan respuestas de ChatGPT o Perplexity, o AI Overviews de Google. Acordáis de tres a cinco preguntas de cliente; la skill anota si se cita tu dominio y quién más aparece, y relaciona cada hueco con el hallazgo de la auditoría que lo cerraría. Los resultados se presentan como evidencia y no puntúan.

## Lo que no hace

- **Editar nada sin `fix`**, y entonces solo un cambio confirmado cada vez.
- **Auditar la web en producción.** El renderizado, el rendimiento y los Core Web Vitals son cosa de Lighthouse. Solo `live` sale a la red, y únicamente mediante herramientas que proporciona el entorno.
- **Cambiar ficheros de política.** `robots.txt`, las directivas `noai` y `llms.txt` recogen decisiones que pertenecen a los dueños de la web. Informa sobre ellos.
- **Desbocarse en un repo grande.** Las auditorías `deep` paran en unos 500 ficheros y preguntan antes de seguir.
