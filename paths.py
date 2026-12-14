"""Helpers for locating bundled resources and per-user configuration."""
import os
import sys
from pathlib import Path

APP_NAME = "Arkanoid Deluxe"


def resource_path(*parts):
    """Return a path to a bundled resource, independent of the working directory.

    ``sys._MEIPASS`` is used by PyInstaller bundles; regular source checkouts use
    the directory containing this module.
    """
    bundle_root = getattr(sys, "_MEIPASS", None)
    root = Path(bundle_root) if bundle_root else Path(__file__).resolve().parent
    return root.joinpath(*parts)


def get_config_directory(app_name=APP_NAME, environ=None, platform=None, home=None):
    """Return the OS-appropriate per-user config directory.

    Optional arguments make the platform-specific behavior deterministic in
    tests without changing process-global environment state.
    """
    environ = os.environ if environ is None else environ
    platform = sys.platform if platform is None else platform
    home = Path.home() if home is None else Path(home)

    if platform.startswith("win"):
        base = Path(environ.get("APPDATA", home / "AppData" / "Roaming"))
    elif platform == "darwin":
        base = home / "Library" / "Application Support"
    else:
        base = Path(environ.get("XDG_CONFIG_HOME", home / ".config"))
    return base / app_name


def get_config_file(app_name=APP_NAME, environ=None, platform=None, home=None):
    """Return the path to the user's JSON settings file."""
    return get_config_directory(app_name, environ, platform, home) / "config.json"
