# Estación 3 - Quantum Core: consolidación UML y base de datos

**Autor:** Juan Sebastián Leal Suárez
**Núcleo:** Fundamentos de Software - CEIPA
**Docente:** Simón Peláez Loaiza

Integra el diseño de clases UML (semana 6) con la persistencia en SQLite (semana 7).

## Archivos

| Archivo | Contenido |
|---|---|
| `main.py` | Ejecuta el CRUD y las pruebas de integridad |
| `modelos.py` | `Wallet`, `Usuario`, `UsuarioEmpresa`, `Contacto` |
| `gestor_bd.py` | `GestorBD` (Singleton): esquema y CRUD |
| `banco_central.py` | `BancoCentral` (Singleton): emisor de moneda |
| `quantum_wallet.db` | Base de datos |
| `diagramas/` | Diagrama de clases UML y modelo de base de datos |

## Ejecución

Requiere Python 3 (no instala librerías).

```bash
python main.py              # flujo completo
python main.py crear        # reinicia la base y crea los datos
python main.py leer
python main.py actualizar
python main.py borrar
python main.py integridad
```

## De las clases a las tablas

| Clase | Tabla |
|---|---|
| `Usuario` / `UsuarioEmpresa` | `usuarios` (columna `tipo_usuario`) |
| `Wallet` | `wallets` (FK `usuario_id`, única: 1 a 1) |
| `Contacto` | `contactos` (FK `id_usuario`: 1 a muchos) |
| `BancoCentral` | `banco_central` (una sola fila) |

## ¿Por qué Singleton?

- **Gestor de base de datos:** sin él, cada módulo abriría su propia conexión; podrían
  bloquearse entre sí y alguna quedar sin las llaves foráneas activadas.
- **Emisor de moneda:** sin él, existirían varios bancos con reservas distintas y el
  total de dinero emitido dejaría de ser confiable.

## Diagramas

![Clases](diagramas/diagrama_clases_uml.png)
![Base de datos](diagramas/modelo_base_datos.png)
