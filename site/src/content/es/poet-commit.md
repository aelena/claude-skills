## Por qué existe

No hace falta que exista. Es la única skill de aquí que no defendería por su utilidad.

Tiene, eso sí, una restricción seria: un mensaje de commit le debe información a quien lo lee, y un poema solo no la da. Por eso el poema se añade por defecto a una línea de asunto convencional, y `git log --oneline` sigue siendo tan útil como antes.

```
fix(api): clamp retry backoff to 30s ceiling

---

exponential dusk
the server, patient at last
counts to thirty, sleeps
```

Los poemas se escriben en inglés, con sílabas inglesas.

## La forma depende del diff

El número de ficheros en el stage decide la forma.

| Ficheros | Forma |
|---|---|
| 1 | Haiku (5-7-5), o senryū cuando el cambio es un arreglo o trata de un error humano |
| 2 a 4 | Tanka (5-7-5-7-7) |
| 5 o más | Renga: una estrofa 5-7-5 por cada asunto del cambio, y un cierre 7-7 |

## Una pequeña galería

Un senryū, para un arreglo que da vergüenza:

```
the off-by-one bug
hiding for two release cycles
waves as it leaves
```

Un tanka, para una refactorización de tres ficheros en una capa de caché:

```
refactor(cache): move eviction to LRU, drop TTL coupling

---

the cache, evicted
keys we promised to remember
gone with the morning
we rewrite the contract twice
hoping the readers forgive
```

Un renga, para una migración que toca varios subsistemas:

```
chore(db): migrate sessions table to uuid pks

---

migrations advance
the old column waves once more
then disappears

new tests bloom in rows
patient as the morning sun
green from end to end

we close the branch, exhale
the river finds its new bed
```

## Qué hace que un poema valga

- **El número de sílabas es exacto**, en sílabas naturales del inglés. Si sobra o falta una, se reescribe; rellenar un verso con un «the» es la muerte de un haiku.
- **Una imagen concreta por estrofa**, sacada del diff: una caché, un reintento, un límite, una migración. «Código» y «sistema» son abstracciones.
- **Un giro.** Una raya, dos puntos o un salto de línea sobre el que pivota el poema.
- **Nada que el diff no muestre.** Un poema anclado al diff no afirma nada técnico más allá del cambio.
- **El tono encaja con el cambio.** Ni un poema de amor para un parche de seguridad, ni una celebración para un rollback.

Los [ejemplos](https://github.com/aelena/claude-skills/blob/main/poet-commit/examples.md) del repositorio incluyen poemas que fallan, y por qué.

## Modos

Los argumentos se combinan: `/poet-commit tanka free`.

| Argumento | Qué ocurre |
|---|---|
| *(ninguno)* | Forma según el tamaño del diff, poema tras una línea de asunto convencional y vista previa antes del commit |
| `haiku` · `senryu` · `tanka` · `renga` | Fuerza esa forma |
| `pure` | Solo el poema: su primer verso es el asunto |
| `free` | Escrito desde el ánimo del cambio y no desde su contenido |
| `--no-commit` | Imprime el mensaje sin hacer el commit |
| `--yolo` | Forma y modo al azar, y commit sin vista previa |

Decir «stop poet» o «normal commits» la desactiva durante el resto de la sesión.

## Lo que no hace

- **Añadir ficheros al stage.** El índice es tuyo.
- **Hacer amend, push o saltarse hooks**, en ningún modo. `--yolo` es temerario con la forma, no con git.
- **Escribir un poema sobre un secreto.** Si el diff en stage toca un fichero como `.env` o contiene algo con pinta de clave o contraseña, te avisa y ofrece un mensaje normal. Esto vale también con `--yolo`.
- **Hacer el commit sin enseñarte el mensaje**, salvo que pases `--yolo`.
- **Esquivar un hook de pre-commit que falla.** Informa de la salida y se detiene.
