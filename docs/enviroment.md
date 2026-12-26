## Environment configuration (.env)

FastApp reads environment variables. Files loaded by `configure_env()` override existing values with the same names.

### How env files are loaded

- With `ENV=prod` already set, FastApp tries `.env.prod`. If that file is missing, it keeps the process environment and skips `.env`. The same rule applies to other values of `ENV`.
- With no `ENV` set, FastApp tries `.env.debug`. It then loads `.env` only if `ENV` is still unset. Put `ENV=debug` in your local file to stop there.
- `configure_env("custom.env")` loads just that file. During application startup, FastApp loads the environment once before importing `app.app_config`, then applies any configured `env_file_name`.
- Debug mode enables console logging and more verbose HTTP errors.

Minimal required to run the app (without Docker):
```env
ENV=debug
MONGO_URI=mongodb://localhost:27017
SECRET_KEY=change-me
```

Optionally set:
```env
DB_NAME=fast-app         # defaults to "db"
LOG_LEVEL=INFO           # defaults to DEBUG
```

### Variables by area

#### Application and logging
- `ENV` (debug|test|prod): controls debug behaviors (console logging, verbose errors). Default: `debug` in loader logic.
- `LOG_LEVEL` (CRITICAL|ERROR|WARNING|INFO|DEBUG|NOTSET): root logger level. Defaults to `DEBUG`.
- `LOG_FILE_NAME` selects the file under `log/` and defaults to `app.log`. A `log_file_name` in `app.app_config` takes precedence.
- `TRUST_PROXY_HEADERS` (optional): Default `false`. When `true`, `get_client_ip()` trusts `X-Forwarded-For` / `X-Real-IP`; enable this only behind a trusted reverse proxy that rewrites those headers.
- Localization:
  - `LOCALE_DEFAULT` (default `en`)
  - `LOCALE_FALLBACK` (default `en`)
  - `LOCALE_PATH` (default `<project>/lang`)

#### Database (MongoDB)
- `MONGO_URI` (required): Mongo connection string. Used in `fast_app/database/mongo.py`.
- `DB_NAME` (optional): DB name for normal runs. Default: `db`.
- Testing support:
  - `TEST_ENV` (flag): when set, test DB is used.
  - `TEST_DB_NAME` (optional): test DB name. Default: `test_db`.

#### JWT/Auth
- `SECRET_KEY` (required): JWT signing key. Enforced by runtime checks.
- `AUTH_JWT_ALGORITHM` (optional): Default `HS256`.
- `ACCESS_TOKEN_LIFETIME` (seconds, optional): Default `900` (15 min).
- `REFRESH_TOKEN_LIFETIME` (seconds, optional): Default `604800` (7 days).

#### Redis (host/port shared)
- `REDIS_CACHE_URL` (optional): Default `redis://localhost:6379/15`.
- `CACHE_SIGNING_KEY` (optional): Enables HMAC signing for `fast_app.core.cache` payloads. If unset, cache values are stored as raw pickled bytes.
- `REDIS_SOCKETIO_URL` (optional): Default `redis://localhost:6379/14`.
- `REDIS_DATABASE_CACHE_URL` (optional): Default `redis://localhost:6379/13`.
- `DB_CACHE_SIGNING_KEY` (optional): Enables HMAC signing for versioned DB cache payloads. If unset, DB cache values are stored as raw pickled bytes.
- `REDIS_SCHEDULER_URL` (optional): Default `redis://localhost:6379/12`.
- `REDIS_LOCK_URL` (optional): Dedicated distributed lock Redis URL. If not set, lock APIs fall back to `REDIS_SCHEDULER_URL`, then `REDIS_CACHE_URL`. If none are set, lock APIs raise a runtime configuration error.

#### Queue
- `QUEUE_DRIVER` (optional): `sync` or `async_farm`. Default: `sync`.
- `RABBITMQ_URL` (optional): RabbitMQ connection for async_farm. Default: `amqp://guest:guest@localhost:5672/`.
- `ASYNC_FARM_JOBS_QUEUE` (optional): Job queue name. Default: `async_farm.jobs`.
- `ASYNC_FARM_SIGNING_KEY` (optional): Enables HMAC signing for async_farm job payloads. If unset, jobs are published and consumed as raw pickled payloads.
- `SOFT_TIMEOUT_S` (optional): Default soft timeout for queued jobs.
- `HARD_TIMEOUT_S` (optional): Default hard timeout for queued jobs.

#### Email notifications
- `MAIL_DRIVER` (optional): `log` (default), `smtp`, or `smtp2go`.
- `MAIL_MAX_ATTACHMENT_BYTES` (optional): reject emails whose total attachment payload exceeds this many bytes.
- If `smtp`:
  - `MAIL_SERVER`
  - `MAIL_PORT`
  - `MAIL_LOGIN`
  - `MAIL_PASSWORD`
  - `MAIL_FROM`
- If `smtp2go`:
  - `MAIL_FROM`
  - `SMTP2GO_API_KEY`

#### Log watcher integrations
- Slack: `SEND_LOG_ERRORS_SLACK_WEBHOOK_URL` (optional). Includes current `ENV` in messages.
- Telegram: `SEND_LOG_ERRORS_TELEGRAM_BOT_TOKEN`, `SEND_LOG_ERRORS_TELEGRAM_CHAT_ID` (optional).

#### Auth integrations
- Google: `GOOGLE_CLIENT_ID` (optional, token verification).
- Apple: `APPLE_CLIENT_ID`, `APPLE_TEAM_ID`, `APPLE_KEY_ID`, `APPLE_P8_KEY` (optional; required if Apple auth is enabled).

#### Push notifications
- Expo: `EXPO_AUTHORIZATION_TOKEN` (optional).

### Docker Compose variables

Compose reads variables for `docker-compose.yml` from the shell or the project’s `.env` file.
Use `docker compose --env-file .env.docker config` to check a different file.

- `APP_NAME` sets the container name prefix and the name of the shared bridge network. It defaults to `fast_app`.
- `MAP_ASGI_PORT` sets the host port for the API. It defaults to `8000`.
- Redis and RabbitMQ are reachable inside the network as `redis` and `rabbitmq`. Their ports are not published to the host.

### Recommended example files

Local development (`.env.debug`):
```env
ENV=debug
MONGO_URI=mongodb://localhost:27017
SECRET_KEY=dev-secret-key-not-for-production

# Optional (uncomment as needed)
# DB_NAME=fast-app
# LOG_LEVEL=DEBUG
# TRUST_PROXY_HEADERS=false  # set true only behind a trusted proxy
# REDIS_HOST=localhost
# REDIS_PORT=6379
# QUEUE_DRIVER=sync           # or async_farm
# RABBITMQ_URL=amqp://guest:guest@localhost:5672/
# CACHE_SIGNING_KEY=
# DB_CACHE_SIGNING_KEY=
# ASYNC_FARM_SIGNING_KEY=
# AUTH_JWT_ALGORITHM=HS256
# ACCESS_TOKEN_LIFETIME=900
# REFRESH_TOKEN_LIFETIME=604800
# LOCALE_DEFAULT=en
# LOCALE_FALLBACK=en
# LOCALE_PATH=
# MAIL_DRIVER=log             # or smtp or smtp2go
# MAIL_SERVER=
# MAIL_PORT=
# MAIL_LOGIN=
# MAIL_PASSWORD=
# MAIL_FROM=
# MAIL_MAX_ATTACHMENT_BYTES=
# SMTP2GO_API_KEY=
# SEND_LOG_ERRORS_SLACK_WEBHOOK_URL=
# SEND_LOG_ERRORS_TELEGRAM_BOT_TOKEN=
# SEND_LOG_ERRORS_TELEGRAM_CHAT_ID=
# GOOGLE_CLIENT_ID=
# APPLE_CLIENT_ID=
# APPLE_TEAM_ID=
# APPLE_KEY_ID=
# APPLE_P8_KEY=
# EXPO_AUTHORIZATION_TOKEN=
```

Docker (`.env.docker`):
```env
APP_NAME=fast_app
MAP_ASGI_PORT=8000

```

Compose uses these values to fill in the Compose file. To pass runtime settings such as `MONGO_URI` and `SECRET_KEY` to containers, configure `environment` or `env_file` on the `asgi`, `scheduler` and `async_farm` services. The starter file does not inject `.env.docker` automatically.

### Notes
- Keep secrets like `SECRET_KEY`, credentials, and webhooks out of version control.
- Use the smallest possible `.env.*` files: required keys only; refer back to this page for all optional settings.
