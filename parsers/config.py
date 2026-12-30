import json
import os
import platform
from pathlib import Path


def get_config_dir() -> Path:
    """Return the platform-specific configuration directory."""

    system = platform.system()

    if system == "Windows":
        base = os.getenv("LOCALAPPDATA")
        if not base:
            base = Path.home() / "AppData" / "Local"
        return Path(base) / "db_parsers"

    # Linux and other Unix-like systems
    base = os.getenv("XDG_CONFIG_HOME")
    if not base:
        base = Path.home() / ".config"

    return Path(base) / "db_parsers"


CONFIG_FILE = get_config_dir() / "config.json"


def set_database_path(path: str | Path) -> Path:
    """Save the default database directory."""

    database_path = Path(path).expanduser().resolve()

    if not database_path.is_dir():
        raise NotADirectoryError(
            f"Database directory does not exist: {database_path}"
        )

    CONFIG_FILE.parent.mkdir(parents=True, exist_ok=True)

    CONFIG_FILE.write_text(
        json.dumps({"database_path": str(database_path)}, indent=4),
        encoding="utf-8",
    )

    return database_path


def get_database_path() -> Path:
    """Return the configured default database directory."""

    if not CONFIG_FILE.is_file():
        raise FileNotFoundError(
            "No default database configured. "
            "Use set_database_path() to configure it."
        )

    config = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
    database_path = Path(config["database_path"]).expanduser()

    if not database_path.is_dir():
        raise FileNotFoundError(
            f"Configured database directory does not exist: {database_path}"
        )

    return database_path.resolve()


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(
        description="Configure the default restoration database."
    )
    parser.add_argument(
        "database_path",
        type=Path,
        help="Path to the database directory",
    )
    args = parser.parse_args()

    path = set_database_path(args.database_path)
    print(f"Default database configured: {path}")
