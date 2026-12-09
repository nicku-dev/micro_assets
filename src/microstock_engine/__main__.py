"""Allow running the package via `python -m microstock_engine`."""

from .cli import main

if __name__ == "__main__":
    raise SystemExit(main())
