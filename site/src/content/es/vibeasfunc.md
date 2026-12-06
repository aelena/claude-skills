## Por qué existe

Se escribió para esa desgracia tan concreta de heredar una hoja de cálculo que sostiene un departamento.

Una transliteración línea a línea de VBA a C# arrastra las dos cosas que hacen que VBA sea difícil de mantener: el estado compartido mutable y los fallos escondidos tras `On Error Resume Next` y los retornos `Variant`. El resultado compila y no es más fácil de cambiar que la macro.

Por eso la skill no traduce código. Traduce la intención. Un `Sub` de 200 líneas rara vez contiene 200 líneas de intención; suelen ser tres o cuatro ideas pequeñas amontonadas, y la reescritura es la ocasión de separarlas.

## Tres reglas

1. **El núcleo puro no hace E/S.** Se lee una vez, se transforma sin efectos y se escribe una vez.
2. **Los fallos son valores, no control de flujo.** `Result<T, Error>`, no `On Error`.
3. **El estado se pasa, no se comparte.** Ni variables de módulo, ni `ActiveSheet`, ni globales.

## Antes y después

Una macro que suma los pedidos grandes de una hoja y muestra un cuadro de mensaje:

```
Public Sub BuildSummary()
    Dim i As Long, lastRow As Long
    Dim total As Currency
    lastRow = Sheets("Orders").Cells(Rows.Count, 1).End(xlUp).Row
    For i = 2 To lastRow
        If Sheets("Orders").Cells(i, 2).Value > 1000 Then
            total = total + Sheets("Orders").Cells(i, 2).Value
        End If
    Next i
    MsgBox "Total: " & total
End Sub
```

se convierte en un record, una función pura y una frontera fina:

```
record Order(string Customer, decimal Amount, DateOnly Date);

static class OrderAnalysis
{
    public static decimal SumLargeOrders(
        IEnumerable<Order> orders, decimal threshold) =>
        orders.Where(o => o.Amount > threshold).Sum(o => o.Amount);
}

// frontera
var orders = OrdersReader.Load("input.xlsx");
var total = OrderAnalysis.SumLargeOrders(orders, 1000m);
Console.WriteLine($"Total: {total:C}");
```

`SumLargeOrders` se puede probar en milisegundos sin tener Excel instalado. En el repositorio hay [cuatro ejemplos resueltos](https://github.com/aelena/claude-skills/tree/main/vibeasfunc/examples), entre ellos un pipeline de Excel completo de principio a fin.

## Cómo va una traducción

1. **Encontrar la frontera.** Qué lee la macro y qué escribe. Todo lo que queda en medio es el núcleo funcional.
2. **Tipar las entradas y las salidas** como records, antes de escribir lógica.
3. **Escribir el núcleo** como funciones estáticas puras: sin COM, sin E/S de ficheros, sin mutar las entradas.
4. **Escribir la frontera**, el código fino que lee, llama al núcleo y escribe. Puede ser imperativo; para eso está.
5. **Convertir el manejo de errores en valores.** Cada `On Error` pasa a ser un `Result`, y la skill explica qué hace ahora cada error que antes se tragaba.

Antes de escribir C#, propone la arquitectura y espera un sí: el framework de destino, la librería de E/S (interoperabilidad COM, ClosedXML o EPPlus) y todo lo que no se pueda traducir directamente.

## Modos

| Argumento | Qué ocurre |
|---|---|
| *(ninguno)* | Pide un fichero o código pegado, lo analiza, propone una arquitectura y traduce |
| `analyze [ruta]` | Informa de las construcciones encontradas, una valoración de complejidad y una arquitectura sugerida; no traduce nada |
| `translate <ruta>` | Traduce un `.bas`, `.cls`, `.frm` o un bloque pegado |
| `map <construcción>` | Busca una construcción, como `On Error Resume Next`, y muestra su forma en C# |
| `scaffold <nombre>` | Crea una solución con consola, núcleo y tests. Añade `--framework net8.0` para .NET 8 |

## .NET 10 o .NET 8

El destino es .NET 10 salvo que el despliegue esté fijado en .NET 8. La skill lee `<TargetFramework>` o `global.json` cuando existen y pregunta una vez cuando no. Ambos comparten casi todo; .NET 10 añade algunos modismos más cortos (`CountBy`, `AggregateBy`, `LeftJoin`, propiedades de extensión), y el playbook empareja cada uno con su forma en .NET 8 para que una traducción a .NET 8 nunca reciba una API que no compila.

## Lo que no hace

- **Tocar el original.** Los ficheros `.xlsm` y `.bas` son de solo lectura; solo genera C#.
- **Perder la semántica de números y fechas.** `Currency` pasa a `decimal`, nunca a `double`. VBA redondea al par más cercano; eso se conserva o se avisa.
- **Adivinar el comportamiento de COM.** Si la macro depende de algo que Excel hace implícitamente, como la hoja activa o el recálculo, se señala en vez de sustituirlo por una llamada de librería que se comporta distinto.
- **Meterlo todo en una aplicación de consola.** `Application.OnTime`, los manejadores de eventos y los UserForms son dirigidos por eventos; lo dice y propone ese patrón aparte.
