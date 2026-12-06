# Quantum Wallet – Introducción a las bases de datos (Semana 7)

**Autor:** Juan Sebastián Leal Suárez
**Programa:** Ingeniería de Sistemas – Fundación Universitaria CEIPA
**Núcleo:** Fundamentos de Software
**Actividad 1:** Introducción a las bases de datos

## Descripción

Esta actividad transforma las clases de `usuarios.py` (`Usuario`, `UsuarioEmpresa` y `Wallet`) en un esquema de base de datos relacional con **SQLite**, de modo que la información de la Quantum Wallet pueda persistir entre ejecuciones.

## Modelo de datos

```mermaid
erDiagram
    usuarios ||--o| wallets : "tiene (1 a 1)"
    usuarios {
        INTEGER id_usuario PK "autoincremental"
        TEXT nombre "NOT NULL"
        TEXT email "UNIQUE, NOT NULL"
        TEXT nit "solo empresas"
        TEXT tipo_usuario "persona | empresa"
    }
    wallets {
        INTEGER id_wallet PK "autoincremental"
        REAL saldo "NOT NULL, >= 0"
        INTEGER usuario_id FK "UNIQUE, NOT NULL"
    }
```

## De las clases a las tablas

| Clase / atributo (Python) | Tabla.columna (SQLite) | Tipo | Nota |
|---|---|---|---|
| `Usuario` | `usuarios` | – | Entidad de identidad |
| `UsuarioEmpresa` | `usuarios` (`tipo_usuario = 'empresa'`) | – | Herencia aplanada en una sola tabla |
| `Usuario.nombre` | `usuarios.nombre` | TEXT | NOT NULL |
| (identificador de contacto) | `usuarios.email` | TEXT | UNIQUE, NOT NULL |
| `UsuarioEmpresa.__nit` | `usuarios.nit` | TEXT | Solo obligatorio para empresas |
| (nuevo) | `usuarios.id_usuario` | INTEGER | Llave primaria |
| `Wallet` | `wallets` | – | Entidad del dinero |
| `Wallet.__saldo` | `wallets.saldo` | REAL | Permite centavos; CHECK `>= 0` |
| (nuevo) | `wallets.id_wallet` | INTEGER | Llave primaria |
| `Usuario.__wallet` (composición) | `wallets.usuario_id` | INTEGER | Llave foránea a `usuarios.id_usuario` |

## Decisiones de diseño

- **Dos tablas, no tres.** `UsuarioEmpresa` solo agrega el NIT a `Usuario`; crear una tercera tabla duplicaría datos y obligaría a hacer JOIN para algo trivial. Se guardan juntos y `tipo_usuario` indica el tipo.
- **Integridad del tipo de usuario.** Un `CHECK` exige NIT para empresas y lo prohíbe para personas.
- **Composición → 1 a 1 con borrado en cascada.** `usuario_id` es `UNIQUE` (una wallet por usuario) y la llave foránea usa `ON DELETE CASCADE`: si se borra el usuario, su wallet deja de existir, igual que en el diagrama UML.
- **Regla de negocio en la base.** `CHECK (saldo >= 0)` replica el `ValueError("saldo insuficiente")` de `realizar_pago`.
- **Llaves foráneas activas.** SQLite no las verifica por defecto, por eso cada conexión ejecuta `PRAGMA foreign_keys = ON`.

## Estructura de la carpeta

```
semana_7/
├── README.md                  # Este archivo
├── usuarios.py                # Clases de origen (semana 6)
├── esquema.sql                # Script SQL de creación de tablas
├── configurar_db.py           # Crea quantum_wallet.db y las tablas
├── insertar_datos.py          # Inserciones de prueba (usuarios y wallets)
├── probar_restricciones.py    # Demuestra PK, FK, UNIQUE y CHECK
├── consultar_datos.py         # Consultas y JOIN entre las tablas
└── quantum_wallet.db          # Base de datos generada al ejecutar
```

## Cómo ejecutarlo

Requiere Python 3 (SQLite viene incluido en la librería estándar).

```bash
# 1. Verificar SQLite
python -c "import sqlite3; print('SQLite está listo para usarse')"

# 2. Crear la base de datos y las tablas
python configurar_db.py

# 3. Insertar datos de prueba
python insertar_datos.py

# 4. (Opcional) Probar las restricciones de integridad
python probar_restricciones.py

# 5. (Opcional) Consultar los datos
python consultar_datos.py
```

Para visualizar las tablas: extensión **SQLite DB Viewer** en VS Code (clic derecho sobre `quantum_wallet.db`) o <https://inloop.github.io/sqlite-viewer/>.

## Uso de inteligencia artificial

Se usó Claude (Anthropic) como apoyo para estructurar y revisar las restricciones de integridad y redactar la documentación. El análisis, la ejecución y la verificación de resultados fueron realizados por el autor.