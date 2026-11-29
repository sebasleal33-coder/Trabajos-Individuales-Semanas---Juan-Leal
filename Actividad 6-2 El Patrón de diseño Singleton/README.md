# Actividad 2 – Patrón de diseño Singleton (Quantum Core)

**Autor:** Juan Sebastián Leal Suárez
**Programa:** Ingeniería de Sistemas – Fundación Universitaria CEIPA
**Núcleo:** Fundamentos de Software

## Descripción

En la Fintech **Quantum Core** el Banco Central coordina las transacciones y controla las reservas de moneda. Si cada módulo creara su propio banco, cada copia tendría sus propias reservas y el sistema perdería la integridad de sus datos (además de gastar memoria de más).

Este proyecto aplica el patrón **Singleton** a la clase `BancoCentral` para garantizar:

- **Una única instancia** en todo el sistema.
- **Un punto de acceso global** a ella (`BancoCentral.obtener_instancia()`).
- **Datos globales íntegros**: las reservas se comparten y solo cambian por `emitir_moneda()`.

## Contenido del repositorio

| Archivo | Descripción |
|---|---|
| `banco_central.py` | Clase `BancoCentral` implementada como Singleton + demostración |
| `demo_sin_singleton.py` | Demostración del problema que ocurre **sin** Singleton |
| `uml_singleton.png` | Diagrama de clases UML (Lucidchart) ajustado de la Actividad 1 |
| `Informe_Actividad_2_Singleton.docx` | Informe en normas APA |

## Cómo ejecutar

Requiere Python 3.

```bash
python banco_central.py
python demo_sin_singleton.py
```

## Diagrama UML

![Diagrama UML con el Singleton BancoCentral](uml_singleton.png)

Cambios respecto al UML de la Actividad 1 (`Usuario`, `Wallet`, `UsuarioEmpresa`):

- Nueva clase **`BancoCentral`** con el estereotipo «Singleton».
- Atributos: `- instancia: BancoCentral` (estático, subrayado) y `- reservas: float`.
- Métodos: `+ __new__()`, `+ obtener_instancia()` (estático, subrayado), `+ emitir_moneda(cantidad)` y `+ consultar_reservas()`.
- Dependencia (flecha punteada) de `Usuario` hacia `BancoCentral`: el usuario usa el banco a través de su punto de acceso.

## Decisiones de diseño

- **Encapsulamiento:** `_instancia` y `_reservas` son privados por convención; las reservas solo se modifican con `emitir_moneda()`, que valida la cantidad, y se leen con `consultar_reservas()`.
- **Responsabilidad única:** `BancoCentral` solo controla las reservas y la emisión; no conoce usuarios ni wallets.
- **Acoplamiento débil:** los demás módulos dependen del banco únicamente por `obtener_instancia()`; el banco no depende de ellos.
- **Sin `__init__`:** se evita a propósito, porque se ejecutaría en cada `BancoCentral()` y reiniciaría las reservas a cero.

## Resultado esperado

`banco_central.py` imprime "Creando el Banco Central por unica vez..." **una sola vez**, muestra que los tres objetos tienen el mismo `id`, que el objeto #100 sigue siendo el mismo, y que las reservas compartidas suman `1500`. Al intentar emitir una cantidad negativa se muestra un error controlado.

`demo_sin_singleton.py` muestra lo contrario: dos bancos distintos con reservas de `1000` y `500` (cuando debería haber `1500`) y 100 objetos diferentes en memoria.

## Posibles mejoras

- Hacer la creación segura con hilos (`threading.Lock`).
- Guardar las reservas en un archivo JSON para que no se pierdan al cerrar el programa.
- Registrar un historial de emisiones para auditoría.

## Uso de inteligencia artificial

Se utilizó Claude (Anthropic, 2026) como apoyo para revisar la propuesta de ajustes al UML y la redacción de la documentación. El código fue ejecutado y verificado por el autor.