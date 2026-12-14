import json
from pathlib import Path

from config import ConfigManager, DEFAULT_CONFIG
from paths import get_config_file, get_config_directory


def test_config_defaults_and_save_creates_parent(tmp_path):
    target = tmp_path / "nested" / "user-settings" / "config.json"
    config = ConfigManager(config_file=target)

    assert config.data == DEFAULT_CONFIG
    config.set("language", "ru")

    assert json.loads(target.read_text(encoding="utf-8"))["language"] == "ru"
    assert target.parent.is_dir()


def test_load_validates_saved_values(tmp_path):
    target = tmp_path / "config.json"
    target.write_text(json.dumps({
        "language": "fr",
        "control_mode": 5,
        "volume": 4,
        "high_score": -10,
        "particle_quality": "ULTRA",
    }), encoding="utf-8")

    config = ConfigManager(config_file=target)

    assert config.get("language") == DEFAULT_CONFIG["language"]
    assert config.get("control_mode") == DEFAULT_CONFIG["control_mode"]
    assert config.get("volume") == 1.0
    assert config.get("high_score") == 0
    assert config.get("particle_quality") == DEFAULT_CONFIG["particle_quality"]


def test_config_path_follows_os_conventions(tmp_path):
    linux = get_config_file(environ={"XDG_CONFIG_HOME": str(tmp_path / "xdg")},
                            platform="linux", home=tmp_path)
    windows = get_config_directory(environ={"APPDATA": str(tmp_path / "roaming")},
                                   platform="win32", home=tmp_path)
    macos = get_config_directory(environ={}, platform="darwin", home=tmp_path)

    assert linux == tmp_path / "xdg" / "Arkanoid Deluxe" / "config.json"
    assert windows == tmp_path / "roaming" / "Arkanoid Deluxe"
    assert macos == tmp_path / "Library" / "Application Support" / "Arkanoid Deluxe"
