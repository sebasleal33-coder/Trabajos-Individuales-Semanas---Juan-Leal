# Actividad 7-2: Operaciones CRUD en Quantum Core

**Núcleo:** Fundamentos de Software · **Semana 7**
**Autor:** Juan Sebastián Leal Suárez · Ingeniería de Sistemas, Fundación Universitaria CEIPA

## Descripción

Esta actividad agrega una tercera tabla, `contactos`, a la base de datos SQLite
`quantum_wallet.db` de Quantum Core y realiza sobre ella las cuatro operaciones
CRUD (Create, Read, Update, Delete) sin modificar la estructura de las tablas
`usuarios` y `wallets` creadas en la actividad anterior.

| Tabla | Datos de ejemplo |
|-------|------------------|
| usuarios | `(1, 'Mateo Aguilar', 'mateo@quantum.com', '900-1')` |
| wallets | `(1, 1500.50, 1)` |
| contactos | `(1, 'Mama', '3001112233', 1)`, `(2, 'Casa', '6041234567', 1)`, ... |

## Estructura de la carpeta

```
Actividad 7-2 Operaciones CRUD/
├── practica_crud.py      # Código fuente con las 4 funciones CRUD comentadas
├── configurar_db.py      # Script de la actividad 7-1 (crea usuarios y wallets)
├── quantum_wallet.db     # Base de datos SQLite de Quantum Core
├── README.md             # Este archivo
└── evidencias/           # Capturas de pantalla y log de consola
```

## Requisitos

- Python 3.8 o superior (el módulo `sqlite3` ya viene incluido; no hay que instalar nada).
- `quantum_wallet.db` en la misma carpeta que `practica_crud.py`. Si no existe,
  se genera con `python configurar_db.py`.
- Opcional: la extensión **SQLite Viewer** de VS Code para tomar las capturas.

## Cómo ejecutarlo

Desde una terminal dentro de esta carpeta:

```bash
python practica_crud.py            # flujo completo: C, R, U, D, R final y pruebas
```

Para tomar las capturas "antes y después" se puede ejecutar paso a paso:

| Comando | Qué hace |
|---------|----------|
| `python practica_crud.py preparar` | Deja la tabla `contactos` vacía (estado **antes**) |
| `python practica_crud.py create` | **C**: inserta 5 contactos del usuario 1 (más 1 del usuario 2 si ese usuario existe) |
| `python practica_crud.py read` | **R**: muestra en consola los contactos del usuario 1 |
| `python practica_crud.py update` | **U**: cambia el apodo del contacto 1 a "Mamita" |
| `python practica_crud.py delete` | **D**: elimina el contacto con id 2 |
| `python practica_crud.py validar` | Pruebas de seguridad y validación |

## Funciones principales

| Operación | Función | Descripción |
|-----------|---------|-------------|
| Create | `crear_contactos(contactos)` | Inserta varios contactos en una sola transacción (todo o nada) |
| Read | `leer_contactos(id_usuario)` | Muestra los contactos de un usuario |
| Update | `actualizar_apodo(id_contacto, nuevo_apodo)` | Cambia el apodo de un solo contacto |
| Delete | `borrar_contacto(id_contacto)` | Elimina un solo contacto por su id |

Funciones de apoyo: `conexion()`, `verificar_quantum_core()`, `crear_tabla_contactos()`,
`validar_apodo()`, `validar_numero()`, `usuario_existe()`, `buscar_contactos()`.

## Seguridad y validación

- **Claves foráneas activadas** (`PRAGMA foreign_keys = ON`): en SQLite vienen desactivadas
  por defecto en cada conexión. Con ellas activas, no se puede crear un contacto para un
  usuario que no existe.
- **Consultas parametrizadas** (`?`): ningún dato del usuario se pega dentro del SQL, lo que
  evita la inyección SQL.
- **Validación de datos**: el apodo no puede estar vacío ni superar 30 caracteres; el número
  debe tener entre 3 y 15 dígitos.
- **Integridad**: no se permiten apodos repetidos para un mismo usuario (`UNIQUE`).
- **Transacciones**: si algo falla se hace `rollback` y la base queda como estaba.
- **Update y Delete seguros**: siempre llevan `WHERE` por id y se revisa `rowcount` para
  avisar cuando el contacto no existe.

## Integración con Quantum Core

- La tabla `contactos` se vincula con `usuarios(id_usuario)` mediante una clave foránea.
- Antes de operar se verifica que existan las tablas `usuarios` y `wallets`.
- La ruta de la base de datos se calcula desde la ubicación del script, por lo que
  funciona sin importar desde qué carpeta se ejecute.
- `preparar` y el flujo completo solo eliminan y recrean la tabla `contactos`; las tablas
  `usuarios` y `wallets` no se tocan.

## Evidencias

Las capturas y el log de consola se encuentran en el informe
en Word (normas APA) entregado en Canvas.