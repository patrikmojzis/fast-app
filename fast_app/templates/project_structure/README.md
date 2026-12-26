# FastApp project

A FastApp project - Python framework for rapid application development.

## Quick Start

1. **Install FastApp**
   ```bash
   python -m pip install "git+https://github.com/patrikmojzis/fast-app"
   ```

2. **Configure the environment**
   ```bash
   cp .env.example .env
   # Edit .env with your configuration
   ```

3. **Run the application**
   ```bash
   fast-app serve
   ```

## Development

### Environment Setup

```bash
# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # Linux/Mac
# .venv\Scripts\activate  # Windows

# Include the test runner and other development tools
python -m pip install -r requirements.txt "fast-app[dev] @ git+https://github.com/patrikmojzis/fast-app"
```

### Database Setup

Ensure MongoDB is running locally or update the connection string in your `.env` file.

### Redis Setup

Ensure Redis is running locally or update the connection string in your `.env` file.

The Compose service runs Redis 8.12.2 with append-only persistence.
Use `redis` as the host in Redis URLs inside the Compose network.
Before upgrading an existing volume, back up the data and follow the [Redis upgrade guide](https://redis.io/docs/latest/operate/oss_and_stack/install/upgrade/standalone/).

## Docker Support

Copy `.env.example` to `.env.docker` for local Compose runs. Set `MONGO_URI` to a MongoDB instance reachable from the containers. This stack does not include MongoDB. Use `redis` in the Redis URLs and set `RABBITMQ_URL` to the broker at `rabbitmq:5672` with the user configured for that broker. Set `QUEUE_DRIVER=async_farm` to enqueue jobs.

Compose reads `--env-file` for substitutions such as `APP_NAME`. To pass the runtime settings to the application, create `docker-compose.override.yml` alongside `docker-compose.yml`.

```yaml
services:
  asgi:
    env_file: .env.docker
  scheduler:
    env_file: .env.docker
  async_farm:
    env_file: .env.docker
```

```bash
docker compose --env-file .env.docker config --quiet
docker compose --env-file .env.docker up -d
docker compose --env-file .env.docker logs -f
docker compose --env-file .env.docker down
```

## Testing

```bash
pytest
```

For more information about FastApp, visit: https://github.com/patrikmojzis/fast-app