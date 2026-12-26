# FastApp project

A FastApp project - Python framework for rapid application development.

## Quick Start

1. **Install FastApp**
   ```bash
   python -m pip install -r requirements.txt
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

The requirement follows the default FastApp branch. For repeatable builds, append `@<release-tag>` to the Git URL in `requirements.txt` before installing.

## Development

### Environment Setup

```bash
# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # Linux/Mac
# .venv\Scripts\activate  # Windows

# Include the test runner and other development tools
python -m pip install -r requirements.txt "fast-app[dev]"
```

### Database Setup

Ensure MongoDB is running locally or update the connection string in your `.env` file.

### Redis Setup

Ensure Redis is running locally or update the connection string in your `.env` file.

The Compose service runs Redis 8.12.2 with append-only persistence.
Use `redis` as the host in Redis URLs inside the Compose network.
Before upgrading an existing volume, back up the data and follow the [Redis upgrade guide](https://redis.io/docs/latest/operate/oss_and_stack/install/upgrade/standalone/).

## Docker Support

```bash
# Start all services
docker-compose up -d

# View logs
docker-compose logs -f

# Stop services
docker-compose down
```

## Testing

```bash
pytest
```

For more information about FastApp, visit: https://github.com/patrikmojzis/fast-app