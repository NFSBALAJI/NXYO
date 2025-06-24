# nyxo-backend

## Packaging

This project uses modern Python packaging standards with `pyproject.toml`. The legacy `setup.py` is maintained for backward compatibility but should not be used directly.

### Building the package

```bash
# Install build dependencies
pip install build

# Build wheel and source distribution
python -m build

# Or use the packaging script
./package.sh -t all
```

### Development setup

```bash
# Install in development mode
pip install -e .
```