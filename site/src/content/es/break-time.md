## Por qué existe

Las sesiones largas con un agente de código no tienen pausas naturales. Siempre hay un prompt más, y se van dos horas sin levantarse de la silla.

Un modelo no puede arreglar esto por su cuenta, porque no puede medir el tiempo: entre una respuesta y la siguiente solo ve la conversación, nunca el reloj. Un hook sí puede. Se ejecuta en el harness con cada prompt, en milisegundos y con acceso al sistema de ficheros. Así que el hook lleva la cuenta y le pasa a Claude una línea de contexto cuando toca descansar.

Por eso mismo funciona el aviso. Llega dentro de la siguiente respuesta, en el sitio donde ya estás leyendo, y no en una notificación que vas a ignorar.

## Cómo se ve

Tras 90 minutos de trabajo activo, el hook añade una línea al contexto de tu siguiente prompt:

```
break-time: 90 minutes deep. Stand up. Walk for five. Your
brain needs the reset more than the next prompt.
```

Claude menciona el descanso en una frase al principio de su respuesta y después contesta lo que le has pedido. No lo repite, no acorta la respuesta y no vuelve a sacarlo hasta que el hook mande otro aviso.

## Cómo lleva la cuenta

- El hook anota el inicio de la sesión activa. Diez minutos sin ningún prompt abren una nueva.
- Con cada prompt calcula el tiempo trabajado en la sesión actual.
- Cuando se cruza un umbral (45, 90 y 120 minutos por defecto) imprime un aviso. Cada umbral salta una vez por sesión.
- Mientras está pospuesto, sigue contando y no imprime nada.

## Comandos

| Dices | Efecto |
|---|---|
| `/break-time` | El estado: tiempo trabajado en la sesión, siguiente umbral y si está pospuesto |
| `/break-time next`, «when's my next break» | Cuándo salta el siguiente aviso, y si una posposición lo va a silenciar |
| `/break-time snooze 60`, «snooze break-time» | Silencia los avisos durante esos minutos, 60 por defecto |
| `/break-time reset`, «I'm taking a break now» | Toma este momento como inicio de una sesión nueva |
| `/break-time configure` | Ayuda para editar el fichero de configuración |

## Instalación

Esta skill es un hook más los comandos para gestionarlo, así que necesita Claude Code, una instalación local y bash. En Windows basta con Git Bash.

1. Instala la skill: `./install.sh break-time`, o `.\install.ps1 -Skills break-time` en Windows.
2. Añade este bloque a `~/.claude/settings.json`. Añádelo; no sustituyas el fichero.
3. Reinicia Claude Code.

```
{
  "hooks": {
    "UserPromptSubmit": [
      {
        "matcher": "*",
        "hooks": [
          {
            "type": "command",
            "command": "bash ~/.claude/skills/break-time/scripts/check_break.sh"
          }
        ]
      }
    ]
  }
}
```

Para desactivarla, quita el bloque. Los ficheros pueden quedarse; sin el hook no hacen nada.

## Configuración

`~/.claude/break-time.conf` es opcional. Los valores por defecto:

```
THRESHOLDS="45 90 120"   # minutos trabajados a los que avisar
IDLE_GAP=10              # minutos sin prompts que abren una sesión nueva
STYLE=friendly           # friendly | aggressive | poetic
```

El estilo cambia la redacción. `aggressive` a las dos horas dice «TWO HOURS. THIS IS NOT A SUGGESTION. STAND UP.» y `poetic` manda un haiku:

```
ninety in the chair
the river outside is moving
so should you, briefly
```

## HOOKS-101

La skill incluye [`HOOKS-101.md`](https://github.com/aelena/claude-skills/blob/main/break-time/HOOKS-101.md), el documento que me habría gustado tener cuando intenté escribir mi primer hook. Explica qué es un hook, a qué eventos se puede enganchar, dónde viven los hooks, cómo guardar estado entre ejecuciones, cómo depurar un hook que falla en silencio, y recorre paso a paso la construcción de este. Merece la pena leerlo aunque nunca instales la skill. Está en inglés.

## Lo que no hace

- **Bloquear un prompt.** El hook siempre sale con código 0, así que un fallo solo te cuesta el aviso.
- **Salir de tu máquina.** Lee y escribe `~/.claude/break-time.state`, registra los errores en `~/.claude/break-time.log` y no accede a la red.
- **Fingir que lleva la cuenta sin el hook.** Cargada en cualquier otro sitio, la skill dice que necesita una instalación local de Claude Code en vez de estimar el tiempo transcurrido.
