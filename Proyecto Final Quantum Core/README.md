# Quantum Core - Proyecto final

Billetera digital en Python. Núcleo Fundamentos de Software, CEIPA.
**Autor:** Juan Sebastián Leal Suárez · **Docente:** Simón Peláez Loaiza

## Qué resuelve
Mover dinero entre personas y empresas sin perderlo, duplicarlo ni dejar saldos negativos.

## Requisitos
Python 3.10 o superior (SQLite 3.35+ ya viene incluido), VS Code y Git.
Opcional: Docker Desktop.

## Interfaz web (recomendada para la demostración)
    pip install -r requirements.txt
    python web.py                       (SQLite)
    python web.py --motor postgres      (PostgreSQL en Docker)
Abrir http://127.0.0.1:5000. En Windows también sirven `iniciar_web.bat` e `iniciar_web_docker.bat`.

Incluye portada pública, inicio de sesión, vista de administrador (filtros y gráficas) y
vista de usuario con transferencias internas e interbancarias (**simuladas**: no hay
conexión con bancos reales). Quantum Core es una entidad ficticia con fines académicos.

## Consola con SQLite (sin instalar nada más)
    python main.py
La base queda en `datos/quantum_wallet.db` (ábrela con la extensión SQLite Viewer).

## Ejecutar con PostgreSQL en Docker
    docker compose up -d
    pip install -r requirements.txt
    python main.py --motor postgres
Visor web: http://localhost:8080 (Sistema: PostgreSQL, Servidor: db,
Usuario: quantum, Contraseña: quantum_demo, Base: quantum_core).

## Cuentas de demostración
| Rol | Correo | PIN |
|---|---|---|
| Administrador | admin@quantum.co | 1234 |
| Persona | ana@quantum.co | 1111 |
| Empresa | pagos@technova.co | 2222 |

## Carga masiva (opcional)
Administrador, opción 8. Deja la ruta vacía para generar 1000 clientes ficticios con
5 filas dañadas a propósito, o indica un CSV con las columnas
`nombre,email,nit,saldo_inicial` (ver `datos/ejemplo_clientes.csv`).
Los clientes cargados quedan con el PIN temporal 0000.

## Seguridad
PIN protegido con hash, bloqueo de un minuto tras 3 intentos fallidos, protección CSRF,
consultas parametrizadas y confirmación antes de operaciones sensibles.

## Pruebas
    python -m unittest -v

## Evolución del proyecto
| Semana | Tema | Dónde se ve |
|---|---|---|
| 1-2 | Programación estructurada, clases y objetos | `diseno_pilares_poo.py`, `lote.py` |
| 3 | Encapsulamiento, herencia, polimorfismo, SOLID | `diseno_pilares_poo.py`, `modelos.py`, `reportes.py` |
| 4 | try-except y serialización JSON | `serializacion_json.py`, `carga_masiva.py`, `semanas_anteriores/` |
| 5 | Git y GitHub | Historial del repositorio |
| 6 | UML y Singleton | `docs/`, `banco_central.py` |
| 7 | SQL y CRUD | `basedatos.py`, `repositorio.py` |
| Final | Integración, web, roles y Docker | `servicios.py`, `web.py`, `docker-compose.yml` |

## Diagramas
![UML](docs/diagrama_uml.png)
![Entidad-Relación](docs/diagrama_er.png)

## Estructura
| Archivo | Responsabilidad |
|---|---|
| `quantum_core/modelos.py` | Wallet, Usuario, UsuarioEmpresa |
| `quantum_core/banco_central.py` | Singleton |
| `quantum_core/basedatos.py` | SQLite y PostgreSQL |
| `quantum_core/repositorio.py` | CRUD |
| `quantum_core/servicios.py` | Reglas, permisos y transacciones |
| `quantum_core/vistas.py` | Menús de consola |
| `web.py`, `templates/` | Interfaz web (administrador y usuario) |
| `quantum_core/diseno_pilares_poo.py` | Clases de transacción (semana 3) |
| `quantum_core/serializacion_json.py` | Serialización JSON (semana 4) |
| `quantum_core/lote.py` | Procesa Transacciones.txt |
| `quantum_core/carga_masiva.py` | Importación CSV con try-except |
| `quantum_core/reportes.py` | Exportación JSON y CSV |

## Uso de inteligencia artificial
El proyecto se desarrolló con apoyo de Claude (Anthropic) para el diseño y la documentación.
