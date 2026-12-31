# J&G Mesa de Ayuda TI · Backend · Práctica U4-P2

Proyecto base de la práctica U4-P2.

## Requisitos

- Python 3.13
- Docker y Docker Compose, para PostgreSQL

## Instalación

Descomprimir `inicio-U4P2.zip` y abrir una terminal en la carpeta `servidor`:

```bash
cp .env.example .env
```

Completar en `.env`: `DJANGO_SECRET_KEY` (texto aleatorio de al menos 50 caracteres), `POSTGRES_PASSWORD`, `SUPERVISOR_EMAIL` y `SUPERVISOR_PASSWORD`.

Completar también los datos de prueba: `SEED_DEMO_USERS=true`, `DEMO_TECHNICIAN_EMAIL`, `DEMO_USER_EMAIL` y `DEMO_USERS_PASSWORD`. Sin ellos no se crean el usuario, el técnico ni los tickets de prueba. Usar un correo distinto para cada cuenta.

Las contraseñas de las cuentas deben tener al menos 10 caracteres y no ser comunes ni solo números.

En Windows (PowerShell):

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Get-Content .env | Where-Object { $_ -match '^[A-Z_]+=' } | ForEach-Object { $k, $v = $_ -split '=', 2; Set-Item "env:$k" $v }
docker compose up -d --wait db
```

En Linux o macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
set -a; source .env; set +a
docker compose up -d --wait db
```

Crear las tablas y los datos iniciales:

```bash
python manage.py makemigrations
python manage.py migrate
python manage.py createcachetable
python manage.py collectstatic --noinput
python manage.py seed_initial_data
```

Iniciar el servidor:

```bash
python manage.py runserver
```

En cada terminal nueva hay que activar el entorno virtual y volver a cargar las variables de `.env`. Si el puerto 5432 está ocupado, cambiar `POSTGRES_PORT` en `.env`.

## GitHub Codespaces

Si la computadora no puede ejecutar Docker Desktop:

1. Descomprimir `inicio-U4P2.zip`.
2. Crear en GitHub un repositorio propio, privado y vacío.
3. Subir el contenido descomprimido, no el archivo ZIP. En una terminal, dentro de la carpeta que contiene `servidor` y `cliente`:

```bash
git init -b main
git add .
git commit -m "Proyecto base U4-P2"
git remote add origin <url-del-repositorio-propio>
git push -u origin main
```

4. En ese repositorio, **Code → Codespaces → Create codespace on main**. Abrir una terminal en `servidor` y seguir los pasos de instalación para Linux desde `cp .env.example .env`. El codespace trae Python 3.11, que también sirve para este proyecto.

## Verificación

```bash
curl http://localhost:8000/api/health/
```

## Iniciar sesión

```bash
curl -X POST http://localhost:8000/api/auth/login/ -H "Content-Type: application/json" -d "{\"email\":\"<SUPERVISOR_EMAIL>\",\"password\":\"<SUPERVISOR_PASSWORD>\"}"
```

## Rutas

| Método | Ruta |
|---|---|
| POST | /api/auth/login/ |
| POST | /api/auth/refresh/ |
| POST | /api/auth/logout/ |
| GET | /api/auth/me/ |
| POST | /api/auth/change-password/ |
| GET | /api/menu/ |
| GET, POST | /api/categories/ |
| GET, PUT, PATCH, DELETE | /api/categories/{id}/ |
| GET, POST | /api/priorities/ |
| GET, PUT, PATCH, DELETE | /api/priorities/{id}/ |
| GET, POST | /api/tickets/ |
| GET, PATCH | /api/tickets/{id}/ |
| GET, POST | /api/tickets/{id}/comments/ |
| GET, POST | /api/users/ |
| GET, PUT, PATCH, DELETE | /api/users/{id}/ |
| GET | /api/brand/ |
| GET | /api/health/ |
| GET | /static/brand/ |

## Roles

Los roles son grupos de Django. La API los identifica con el código del campo `role`.

| Código en la API | Grupo de Django |
|---|---|
| user | Usuario |
| technician | Técnico |
| supervisor | Supervisor |

Si una cuenta está en varios grupos, se aplica el rol de mayor jerarquía. Sin ninguno de estos grupos, no tiene acceso a los módulos.

## Tickets

Flujo de estados, sin saltos ni retrocesos:

| Estado | Código en la API | Quién pasa el ticket a este estado |
|---|---|---|
| Abierto | open | Estado inicial |
| En proceso | in_progress | Técnico asignado |
| Resuelto | resolved | Técnico asignado |
| Cerrado | closed | Supervisor |

| Rol | Ve | Acciones |
|---|---|---|
| Usuario | Sus tickets | Crear y comentar |
| Técnico | Los que tiene asignados | Cambiar el estado y comentar |
| Supervisor | Todos | Asignar un técnico, cerrar y comentar |

Con `SEED_DEMO_USERS=true` y los datos `DEMO_*` completos en `.env`, se crean cuentas y tickets de prueba.

### Errores de la API

Los errores generales devuelven `{"detail": "mensaje"}`. Los de validación devuelven una lista de mensajes por campo: `{"title": ["mensaje"]}`.

## Migraciones

Las migraciones no se guardan en Git: se generan en cada instalación. Después de cada cambio en los modelos:

```bash
python manage.py makemigrations
python manage.py migrate
```

### Al agregar una app

1. Crear la app dentro de `apps/` con su archivo `migrations/__init__.py`. Sin ese archivo, Django no genera sus tablas.
2. En su `apps.py`, definir `name = "apps.<nombre>"`.
3. Agregar `"apps.<nombre>"` a `INSTALLED_APPS` en `config/settings.py`.
4. Ejecutar los comandos de migraciones.

## Detener

Detener el servidor con `Ctrl+C` y la base de datos con:

```bash
docker compose down
```

## Reiniciar desde cero

Este comando borra los datos. Después, repetir la creación de las tablas y los datos iniciales.

```bash
docker compose down -v
docker compose up -d --wait db
```
