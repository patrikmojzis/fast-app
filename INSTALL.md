# Installing FastApp

Use Python 3.12 or newer in a virtual environment. Run the following commands from your application directory.

```bash
python -m pip install "git+https://github.com/patrikmojzis/fast-app"
fast-app version
```

For a new application, start in an empty directory and follow the [installation guide](docs/installation.md) to generate the project and create `.env`. Set `MONGO_URI` there for your local MongoDB instance.

## Working on FastApp itself

From the repository root, next to `pyproject.toml`, install the editable package with the development dependencies.

```bash
python -m pip install -e ".[dev]"
python -m pytest
```

The integration tests use a local MongoDB instance. See the [contributing guide](.github/CONTRIBUTING.md) for the development workflow.

## Using FastApp in an application

```python
import fast_app.boot  # Load the application configuration first.

from fast_app import Model
```

See the [quick start](docs/quick_start.md), [models](docs/models.md) and [CLI reference](docs/cli.md) for examples.
