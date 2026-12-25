# Screenshots

The app in use with the local stack. `task docs:screenshots` drives the running containers
(`task docker:up`) with [Playwright](https://playwright.dev/), checks each response, and rewrites
the images in `docs/assets/screenshots/`. It also creates a local superuser, `root@example.com`,
with a random password.

## API docs (Swagger UI)

Interactive OpenAPI docs at **http://localhost:8001/api/docs/**.

![Swagger UI overview](assets/screenshots/01-swagger-overview.png)

## Auth & RBAC

Each call is authorized in Swagger UI (**Authorize** → bearer token) with a Keycloak access
token for one of the seeded users.

A `member` can read their own profile (`GET /api/v1/users/me/` → **200**):

![member: GET /users/me/ returns 200](assets/screenshots/02-member-get-me-200.png)

...but listing users is admin-only (`GET /api/v1/users/` → **403**):

![member: GET /users/ returns 403](assets/screenshots/03-member-list-users-403.png)

The same call with an `admin` token returns the paginated user list (**200**):

![admin: GET /users/ returns 200](assets/screenshots/04-admin-list-users-200.png)

## Health

`GET /health/` reports database and cache connectivity:

![Health check](assets/screenshots/05-health.png)

## Django admin

At **http://localhost:8001/admin/** (when `ADMIN_ENABLED=true`). Create a login first with
`docker exec -it cj-django-mvc-app python manage.py createsuperuser`. Keycloak users are
synced into the `User` table on their first authenticated request, together with their
`keycloak_id` and realm roles.

![Django admin index](assets/screenshots/06-django-admin.png)

![Django admin: synced users with roles](assets/screenshots/07-django-admin-users.png)

## Keycloak

The `cj-realm` realm and its seeded users, in the admin console at
**http://localhost:8081** (`admin` / `admin`):

![Keycloak realm users](assets/screenshots/08-keycloak-realm-users.png)

## Telemetry (Grafana)

OpenTelemetry traces, metrics and logs in Grafana at **http://localhost:3001**.

Traces (Tempo), one per request:

![Grafana: Tempo traces](assets/screenshots/09-grafana-traces.png)

Request rate by route and status code (Prometheus); the 403 series is the `member`
being refused the user list:

![Grafana: request rate by status](assets/screenshots/10-grafana-request-rate.png)

Structured request logs (Loki):

![Grafana: Loki logs](assets/screenshots/11-grafana-logs.png)
