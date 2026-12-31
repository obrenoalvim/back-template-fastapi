<div align="center">

<img src=".github/logo.svg" alt="Logo de back-template-fastapi" width="120" height="120">

# back-template-fastapi

**Un starter de FastAPI listo para producción con auth JWT, SQLAlchemy asíncrono y Postgres.**<br>
Refresh tokens rotativos, rate limiting, logging estructurado, Docker y pruebas contra una base de datos real, todo ya integrado.

[![CI](https://github.com/obrenoalvim/back-template-fastapi/actions/workflows/ci.yml/badge.svg)](https://github.com/obrenoalvim/back-template-fastapi/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![GitHub stars](https://img.shields.io/github/stars/obrenoalvim/back-template-fastapi?style=flat&logo=github&color=14d8b4)](https://github.com/obrenoalvim/back-template-fastapi/stargazers)
[![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)](#stack)
[![Python 3.13](https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white)](#stack)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-4169E1?logo=postgresql&logoColor=white)](#base-de-datos)

[English](README.md) · [Português](README.pt.md) · **Español**

[Stack](#stack) · [Primeros pasos](#primeros-pasos-docker-recomendado) · [Auth](#auth) · [Pruebas](#pruebas) · [Familia de templates](#la-familia-de-templates) · [Preguntas frecuentes](#preguntas-frecuentes)

<img src=".github/social-preview.png" alt="back-template-fastapi: FastAPI starter, ready to build on." width="860">

</div>

---

Template base de backend listo para producción: FastAPI, Python 3.13, SQLAlchemy 2.0 asíncrono + Alembic + Postgres, auth JWT (access token + refresh token rotativo y revocable), rate limiting, logging estructurado y Docker, todo ya integrado y probado de punta a punta. Mismo contrato de endpoints y mismo formato de error que los otros templates de backend, con otro stack.

## Contenido

- [Stack](#stack)
- [Estructura del proyecto](#estructura-del-proyecto)
- [Primeros pasos (Docker)](#primeros-pasos-docker-recomendado)
- [Primeros pasos (sin Docker)](#primeros-pasos-sin-docker)
- [Variables de entorno](#variables-de-entorno)
- [Auth](#auth)
- [Roles](#roles)
- [Formato de error](#formato-de-error)
- [Base de datos](#base-de-datos)
- [Ejemplo de recurso CRUD](#ejemplo-de-recurso-crud)
- [Documentación de la API](#documentación-de-la-api)
- [Pruebas](#pruebas)
- [CI/CD](#cicd)
- [Docker](#docker)
- [Scripts](#scripts)
- [Usar esto como template](#usar-esto-como-template)
- [Notas de diseño y trampas](#notas-de-diseño-y-trampas)

## Stack

- [FastAPI](https://fastapi.tiangolo.com): asíncrono, validación de request/response con Pydantic v2, docs OpenAPI automáticas
- [uv](https://docs.astral.sh/uv): gestión de dependencias y de la versión de Python (no hace falta pyenv ni pip)
- [SQLAlchemy](https://www.sqlalchemy.org) 2.0 (asíncrono, `asyncpg`) + [Alembic](https://alembic.sqlalchemy.org): esquema versionado en código, migraciones commiteadas en el repo
- [Postgres](https://www.postgresql.org)
- Auth JWT ([PyJWT](https://pyjwt.readthedocs.io)): access token de vida corta + refresh token de vida más larga, rotado y persistido en el servidor para poder revocarlo (`app/models/refresh_token.py`)
- [bcrypt](https://pypi.org/project/bcrypt): hash de contraseñas
- [slowapi](https://github.com/laurentS/slowapi): rate limiting (5 req/min/IP en login/register)
- Correo por SMTP, con un fallback a consola en desarrollo (`app/core/mail.py`); no hace falta configurar nada para probar el flujo de auth en local
- [structlog](https://www.structlog.org): logging estructurado, legible en desarrollo y JSON en producción
- Un formato consistente `{"error": {"code", "message", "details"}}` en todos los endpoints (`app/core/exceptions.py`)
- [pytest](https://pytest.org) + [pytest-asyncio](https://pytest-asyncio.readthedocs.io) + [httpx](https://www.python-httpx.org): pruebas unitarias y de integración contra un Postgres real, sin base de datos simulada
- [ruff](https://docs.astral.sh/ruff): lint y formato; [mypy](https://mypy-lang.org): verificación de tipos
- [pre-commit](https://pre-commit.com): ruff en cada commit
- Docker + docker-compose: la app y Postgres en contenedores, las migraciones corren solas al iniciar el contenedor
- CI con GitHub Actions: lint, type-check y pruebas contra un contenedor de servicio de Postgres, y build de la imagen Docker
- `/health` para el healthcheck de Docker

## Estructura del proyecto

```
app/
  main.py                 # FastAPI app, middleware, exception handlers, router includes
  core/
    config.py              # pydantic-settings Settings (env-validated)
    security.py             # password hashing, JWT encode/decode
    exceptions.py            # ApiException + handlers → {"error": {...}} shape
    logging.py                # structlog config
    mail.py                    # SMTP send, console fallback in dev
    rate_limit.py               # slowapi limiter
  db/
    session.py                   # async engine + session factory
    base.py                       # declarative Base
  models/                          # User, RefreshToken, Note (SQLAlchemy)
  schemas/                          # Pydantic request/response models
  api/
    deps.py                          # get_current_user, require_admin
    routes/
      auth.py, account.py, admin.py, notes.py, health.py
alembic/
  versions/                          # generated SQL migrations: commit these
tests/
  test_security.py                    # unit: password hash, JWT roundtrip
  test_auth_integration.py             # integration: full auth + notes flow, real Postgres
  test_admin_query_count.py            # N+1 guard: joinedload stays at 1 query
  query_counter.py                     # SQL statement counter used by the guard above
```

## Primeros pasos (Docker: recomendado)

```bash
cp .env.example .env
# generate a real secret and drop it into .env as JWT_SECRET
python -c "import secrets; print(secrets.token_urlsafe(32))"

docker compose up -d --build
```

App: [http://localhost:8082](http://localhost:8082). Postgres se expone en el puerto `5459` del host por defecto (no en el `5432`, para no chocar con una instalación local de Postgres). Las migraciones corren solas al iniciar el contenedor (`entrypoint.sh`).

## Primeros pasos (sin Docker)

Requiere una instancia de Postgres y [uv](https://docs.astral.sh/uv/getting-started/installation/).

```bash
cp .env.example .env   # point DATABASE_URL at your own Postgres
uv sync
uv run alembic upgrade head
uv run uvicorn app.main:app --reload --port 8082
```

## Variables de entorno

Consulta `.env.example` para la lista completa y comentada.

| Variable                          | Requerida   | Propósito                                                        |
| ---------------------------------- | ----------- | ------------------------------------------------------------------ |
| `DATABASE_URL`                     | sí          | Cadena de conexión de Postgres (driver asyncpg)                     |
| `JWT_SECRET`                       | sí          | ≥32 caracteres; firma de access/refresh tokens                      |
| `DB_HOST_PORT/NAME/USER/PASSWORD`  | solo Docker | defaults de `docker-compose.yml`, usados para armar `DATABASE_URL`  |
| `ENVIRONMENT`                      | no          | `dev` (logs legibles) o cualquier otro valor (logs JSON); por defecto `dev` |
| `LOG_LEVEL`                        | no          | nivel de structlog; por defecto `info`                              |
| `CORS_ORIGINS`                     | no          | Orígenes separados por coma que pueden llamar a esta API desde el navegador (este backend, a diferencia de `back-template-spring`, no tiene BFF; `front-template-react` lo llama directo); por defecto `http://localhost:5173` |
| `MAIL_HOST`/`MAIL_PORT`/`MAIL_USERNAME`/`MAIL_PASSWORD` | no | Envía correo real por SMTP; sin `MAIL_HOST`, los correos se registran en la consola |

`app/core/config.py` valida estas variables con `pydantic-settings` al importar.

## Auth

`app/api/routes/auth.py` (todo `/auth/*`, público):

- `POST /auth/register`: 201, cuerpo vacío. 409 si el correo ya está en uso.
- `GET /auth/verify-email?token=...`: 200 vacío. 404 token inválido, 409 expirado.
- `POST /auth/login`: 200, `{accessToken, refreshToken}`. 401 credenciales inválidas o correo sin verificar.
- `POST /auth/refresh`: rota el refresh token (se borra el anterior y se emite uno nuevo). 401 si es inválido, expiró o fue revocado.
- `POST /auth/logout`: 200, idempotente.
- `POST /auth/forgot-password`: siempre 200 (sin filtrar si el usuario existe).
- `POST /auth/reset-password`: 200. 404/409 igual que verify-email.
- `PATCH /account/password`, `DELETE /account` (`app/api/routes/account.py`): autenticados, `Authorization: Bearer <accessToken>`.
- Con rate limit: 5 intentos de register/login cada 60 s por IP (`slowapi`, ver `app/core/rate_limit.py`).
- El `get_current_user` de `app/api/deps.py` es la única dependencia que usa toda ruta protegida. Decodifica y valida el bearer token, sin duplicar lógica por ruta.

**Los refresh tokens se persisten**: a diferencia de un esquema JWT puramente stateless, el `jti` de cada refresh token se guarda en la tabla `refresh_tokens` (`app/models/refresh_token.py`) para poder revocarlo o rotarlo en el servidor. Hacer logout o refresh borra la fila anterior, así que un refresh token robado no se puede reutilizar tras la rotación.

## Roles

Enum `Role` (`USER` | `ADMIN`, por defecto `USER`) en `User.role`. Nunca confíes en un rol que venga en el cuerpo de un request. `GET /admin/users` (`app/api/routes/admin.py`) es el endpoint de referencia solo para admins, protegido por la dependencia `require_admin` (construida sobre `get_current_user`, así que es la misma verificación JWT más una aserción de rol). No hay autopromoción. Cámbialo directo en la base para probar en local: `UPDATE users SET role = 'ADMIN' WHERE email = '...';`.

## Formato de error

Toda respuesta de error (validación, auth, no encontrado, no controlado) tiene el mismo envoltorio, producido por los exception handlers de `app/core/exceptions.py`:

```json
{ "error": { "code": "VALIDATION_ERROR", "message": "Invalid request body", "details": ["email: value is not a valid email address"] } }
```

`code` es uno de `VALIDATION_ERROR`, `UNAUTHORIZED`, `FORBIDDEN`, `NOT_FOUND`, `CONFLICT`, `RATE_LIMITED`, `INTERNAL_ERROR`. Coincide a propósito con el formato de `back-template-spring`/`back-template-nest`/`back-template-laravel`, así un template de front-end puede cambiar de backend con cambios mínimos en su manejo de errores.

## Base de datos

El esquema vive en `app/models/` (SQLAlchemy). Después de cambiar un modelo:

```bash
uv run alembic revision --autogenerate -m "describe the change"
uv run alembic upgrade head
```

Las claves foráneas Note → User y RefreshToken → User usan `ondelete="CASCADE"`, así que borrar una cuenta elimina automáticamente sus notas y sus refresh tokens (ver [Notas de diseño](#notas-de-diseño-y-trampas)).

## Ejemplo de recurso CRUD

`/api/notes` (`app/api/routes/notes.py`) es una implementación de referencia completa: un request validado con Pydantic, un modelo SQLAlchemy que pertenece al usuario autenticado y una respuesta Pydantic con alias camelCase que coincide con la convención JSON del resto de la familia. Copia esta forma para tu primera funcionalidad real y después elimina `/api/notes` (y el modelo `Note`, más una migración generada que borre la tabla) cuando ya no necesites la referencia.

## Documentación de la API

FastAPI genera OpenAPI automáticamente. Con la app corriendo: interfaz interactiva en `http://localhost:8082/docs` (Swagger) o `http://localhost:8082/redoc`, y la especificación cruda en `http://localhost:8082/openapi.json`. No hace falta ninguna anotación extra más allá de los schemas Pydantic que ya tiene cada ruta.

## Pruebas

- **Unitarias** (`uv run pytest tests/test_security.py`): hash de contraseñas y ciclo completo de JWT, sin base de datos.
- **De integración** (`uv run pytest`): `tests/test_auth_integration.py` recorre todo el flujo register → verify → login → CRUD de notas → refresh → eliminar cuenta a través de la app ASGI (`httpx.ASGITransport`, sin necesidad de un servidor HTTP real) contra un Postgres real. Sin base de datos simulada.
- **Protección contra N+1** (`tests/test_admin_query_count.py`): `GET /admin/notes` (`list_notes_with_owners` en `app/api/routes/admin.py`) carga el dueño de cada nota con `joinedload(Note.owner)`, un único JOIN de SQL. La prueba cuenta los statements SQL reales que se envían a Postgres (con el evento `before_cursor_execute` de SQLAlchemy, ver `tests/query_counter.py`) y verifica que se mantiene en exactamente 1 sin importar cuántas notas existan. `Note.owner` además está declarado `lazy="raise"`, así que cualquier código futuro que olvide el `joinedload` y toque `.owner` fuera de una consulta con carga anticipada falla de inmediato con un error claro, en lugar de convertirse en silencio en 1+N consultas en producción.
- El CI levanta un contenedor de servicio de Postgres y corre toda la suite contra él.

## CI/CD

`.github/workflows/ci.yml` corre dos jobs en cada push/PR:

1. **build**: `uv sync`, `ruff check`, `ruff format --check`, `mypy`, `alembic upgrade head`, `pytest`, todo contra un contenedor de servicio de Postgres real
2. **docker**: construye la imagen Docker de producción (`docker/build-push-action`, sin push) para detectar pronto cualquier rotura del Dockerfile

Dependabot (`.github/dependabot.yml`) revisa uv (pyproject.toml/uv.lock), GitHub Actions y el Dockerfile cada semana.

## Docker

- `Dockerfile`: multi-stage (`deps` → `runtime`), `python:3.13-slim`, `uv sync --frozen --no-dev` para una instalación reproducible, corre con un usuario sin privilegios.
- `entrypoint.sh`: ejecuta `alembic upgrade head` y luego hace exec de `uvicorn`, así que `docker compose up` siempre arranca contra un esquema al día (igual que el Flyway al arrancar de `back-template-spring`).
- `docker-compose.yml`: `db` (Postgres 17, con healthcheck vía `pg_isready`, puerto `5459` del host por defecto) y `app` (construida desde el Dockerfile, con healthcheck vía `/health`, espera a que `db` esté sano).

## Scripts

| Comando                                    | Propósito                        |
| -------------------------------------------- | ----------------------------------- |
| `uv run uvicorn app.main:app --reload`        | Inicia el servidor de desarrollo    |
| `uv run alembic revision --autogenerate -m …` | Genera una migración desde los modelos |
| `uv run alembic upgrade head`                 | Aplica las migraciones              |
| `uv run pytest`                                | Corre las pruebas                   |
| `uv run ruff check .`                          | Lint                                 |
| `uv run ruff format .`                          | Formato                              |
| `uv run mypy app`                               | Verificación de tipos                |
| `docker compose up -d --build`                   | Construye e inicia app + Postgres   |
| `docker compose down`                             | Detiene                              |

## Usar esto como template

1. Haz clic en "Use this template" en GitHub
2. Actualiza el `name` de `pyproject.toml` y este README
3. `cp .env.example .env` y define un `JWT_SECRET` real
4. `docker compose up -d --build` (o el camino sin Docker de arriba)
5. Elimina `/api/notes` cuando hayas copiado su patrón para tu propia primera funcionalidad

## Notas de diseño y trampas

- **`ondelete="CASCADE"` en cada FK hacia `users`, no limpieza en la aplicación**: la primera versión de `DELETE /account` dejaba filas huérfanas en `notes`/`refresh_tokens` y Postgres rechazaba el borrado con un `ForeignKeyViolationError`. Borrar un usuario tiene que propagarse en cascada a nivel de base de datos (`app/models/note.py`, `app/models/refresh_token.py`). El "borrar primero los hijos" en la app es una cosa más que se olvida cuando aparece una tabla hija nueva.
- **`Response(status_code=...)`, no `-> None`**: un endpoint tipado `-> None` igual devuelve un cuerpo JSON. FastAPI lo serializa como el texto literal `null`, no como un cuerpo vacío. Todo endpoint de este template que deba tener un cuerpo realmente vacío devuelve `fastapi.Response(status_code=...)` de forma explícita.
- **asyncpg y el `ProactorEventLoop` por defecto de Windows no se llevan bien**: el cierre de conexiones falla de forma intermitente con `Event loop is closed` / `'NoneType' object has no attribute 'send'` en Windows, a menos que la política del event loop se cambie a `WindowsSelectorEventLoopPolicy` (`app/db/session.py`, protegido por `sys.platform == "win32"`). No afecta a Linux (CI, Docker, producción).
- **pytest-asyncio necesita un loop con alcance de sesión tanto para los fixtures *como* para las pruebas**: el engine asíncrono de SQLAlchemy es un singleton a nivel de módulo atado al event loop que existía cuando se creó. El valor por defecto de pytest-asyncio es un loop nuevo por prueba, lo que rompe las conexiones del pool del engine en la segunda prueba. Hacen falta tanto `asyncio_default_fixture_loop_scope = "session"` *como* `asyncio_default_test_loop_scope = "session"` en `pyproject.toml`. Definir solo el alcance de los fixtures sigue rompiendo la segunda prueba.
- **`Depends(...)` como argumento por defecto no es un bug**: la regla `B008` de `ruff` lo marca por defecto, pero es el patrón de inyección de dependencias documentado de FastAPI. Se desactivó en todo el proyecto en `pyproject.toml` en lugar de poner `noqa` en cada ruta.
- **`uv sync --no-install-project` en la etapa `deps` del Dockerfile**: esta app no es un paquete distribuible, así que no hay nada que "instalar". Solo hace falta que sus dependencias lleguen al `.venv`. Se salta un paso de autoinstalación inútil (y a veces frágil, según el build backend).

---

## Preguntas frecuentes

**¿Cómo funciona la auth?**
Un access token de vida corta más un refresh token de vida más larga. Los refresh tokens se rotan y se persisten en el servidor, así que hacer logout o refresh borra el anterior y un token robado no se puede reutilizar. Consulta [Auth](#auth).

**¿Necesito tener Python instalado?**
Con Docker, no. Sin Docker, [uv](https://docs.astral.sh/uv) gestiona las dependencias y la versión de Python, así que no necesitas pyenv ni pip.

**¿Qué puertos usa?**
La app escucha en el `8082`. Postgres se expone en el puerto `5459` del host por defecto, para no chocar con un Postgres local en el `5432`.

**¿Cómo convierto a un usuario en admin?**
No existe autopromoción. Para probar en local, cámbialo en la base de datos: `UPDATE users SET role = 'ADMIN' WHERE email = '...';`.

**¿Cómo evita las consultas N+1?**
Una prueba cuenta los statements SQL detrás de `GET /admin/notes` y verifica que sea exactamente uno, y `Note.owner` está declarado `lazy="raise"`, así que el código que olvida la carga anticipada falla con un error claro. Consulta [Pruebas](#pruebas).

**¿Un template de front-end puede conversar con él?**
Sí. Todo error usa el mismo formato `{"error": {"code", "message", "details"}}` que los otros templates de backend, así que un front-end puede cambiar de backend con cambios mínimos.

## La familia de templates

La misma idea con otro stack. Clona uno y empieza a construir.

| Capa | Starter |
|---|---|
| Backend | [Spring Boot](https://github.com/obrenoalvim/back-template-spring) · [Go](https://github.com/obrenoalvim/back-template-go) · **FastAPI (este repo)** · [NestJS](https://github.com/obrenoalvim/back-template-nest) · [Laravel](https://github.com/obrenoalvim/back-template-laravel) · [ASP.NET Core](https://github.com/obrenoalvim/back-template-dotnet) |
| Frontend | [Angular](https://github.com/obrenoalvim/front-template-angular) · [React](https://github.com/obrenoalvim/front-template-react) · [SvelteKit](https://github.com/obrenoalvim/front-template-sveltekit) · [Vue](https://github.com/obrenoalvim/front-template-vue) |
| Full-stack | [Next.js](https://github.com/obrenoalvim/next-template) |

## Licencia

[MIT](LICENSE)

---

<div align="center">

Si esto te ahorró un día de configuración, una ⭐ ayuda a que otras personas desarrolladoras lo encuentren.

<sub>**Temas:** fastapi · python · sqlalchemy · alembic · postgresql · jwt-authentication · rate-limiting · docker · pytest · starter-kit · boilerplate · backend-template</sub>

</div>
