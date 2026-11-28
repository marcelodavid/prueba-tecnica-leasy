# Prueba técnica full stack: backoffice + API cliente

Starter repo para evaluar criterio full stack con foco principal en Django.

## Stack

- Django 5.2
- Django templates para backoffice
- Django Ninja para API cliente
- Pydantic v2 para contratos y errores del API
- pytest + factory_boy

## Dominio

El dominio es ficticio y está basado en reservas:

- `Customer`
- `Room`
- `Reservation`

## Flujo de la prueba

El assessment tiene dos partes:

1. Extender el backoffice Django con una transición nueva de reservas.
2. Construir una mini app cliente en `client-app/` para consumir el API.
3. Dockerizar la solución completa.

La consigna completa está en [ASSESSMENT.md](./ASSESSMENT.md).
El contrato base del API está en [API_CONTRACT.md](./API_CONTRACT.md).

## Docker

Levanta backend (Django + gunicorn) y mini app (nginx) con un solo comando:

```bash
make up     # docker compose up --build -d --wait (espera a que el backend esté healthy)
make seed   # carga usuarios y reservas demo (mismo comando seed_assessment_data)
```

`docker compose up --build` también funciona directo, sin configurar nada.

- Mini app cliente: <http://localhost:8080> (`alice@example.com` / `demo1234`)
- Backoffice: <http://localhost:8000/accounts/login/> (`manager` / `demo1234`)
- `make down` detiene todo; la base SQLite persiste en el volumen `sqlite_data`
  (`docker compose down -v` la borra).

Variables del backend (definidas en `docker-compose.yml`; se sobreescriben desde
el shell o el `.env` local):

| Variable | Default en compose | Uso |
|---|---|---|
| `DJANGO_SECRET_KEY` | vacía (opcional) | También firma los JWT del API. Si no se define, el entrypoint genera una clave aleatoria en el volumen (`/app/data/secret_key`) y la reutiliza en cada reinicio; ninguna clave queda publicada en el repo |
| `DJANGO_DEBUG` | `false` (también es el default de la imagen) | En local (sin variable) sigue en `true`; con `false` exige una clave (variable o archivo) |
| `DJANGO_ALLOWED_HOSTS` | `localhost,127.0.0.1,backend` | Hosts aceptados por Django |

Notas de empaquetado:

- `Dockerfile` multi-stage: instala dependencias con `uv sync --locked` antes
  de copiar el código (cache de capas), corre como usuario no root y sirve con
  `gunicorn`. Las migraciones se aplican al iniciar porque SQLite vive en un
  volumen; `collectstatic` corre en el build y WhiteNoise sirve esos estáticos.
- `client-app/Dockerfile`: build con `npm ci` y nginx no root que sirve la app y
  hace proxy de `/api` al backend (mismo origen, sin CORS).

## Setup

```bash
uv sync
uv run python src/manage.py migrate
uv run python src/manage.py seed_assessment_data
uv run python src/manage.py runserver
```

## URLs útiles

- Backoffice login: [http://127.0.0.1:8000/accounts/login/](http://127.0.0.1:8000/accounts/login/)
- Backoffice reservas: [http://127.0.0.1:8000/backoffice/reservations/](http://127.0.0.1:8000/backoffice/reservations/)
- API base: [http://127.0.0.1:8000/api/v1/](http://127.0.0.1:8000/api/v1/)

## Checks mínimos

```bash
PYTHONPATH=src uv run pytest
uv run ruff check .
```

## Credenciales semilla

Se crean con `seed_assessment_data`:

- Staff manager
  - username: `manager`
  - password: `demo1234`
- Staff operator
  - username: `operator`
  - password: `demo1234`
- Cliente Alice
  - email: `alice@example.com`
  - password: `demo1234`
- Cliente Bob
  - email: `bob@example.com`
  - password: `demo1234`
