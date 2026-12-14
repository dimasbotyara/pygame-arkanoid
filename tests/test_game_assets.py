import zipfile

import pygame

from build_release import build_archive
from levels import LevelManager
from paths import resource_path


def test_resources_resolve_from_project_not_working_directory():
    font = resource_path("fonts", "DejaVuSans.ttf")
    assert font.is_absolute()
    assert font.is_file()


def test_resources_resolve_from_pyinstaller_bundle(monkeypatch, tmp_path):
    bundle_root = tmp_path / "_MEIPASS"
    bundled_font = bundle_root / "fonts" / "DejaVuSans.ttf"
    bundled_font.parent.mkdir(parents=True)
    bundled_font.touch()
    monkeypatch.setattr("paths.sys._MEIPASS", str(bundle_root), raising=False)

    assert resource_path("fonts", "DejaVuSans.ttf") == bundled_font


def test_handcrafted_levels_and_procedural_levels_have_bricks():
    pygame.init()
    try:
        for number in range(1, 10):
            bricks = LevelManager.load_level(number)
            assert bricks
            assert all(brick.rect.width > 0 and brick.rect.height > 0 for brick in bricks)
    finally:
        pygame.quit()


def test_release_archive_contains_app_and_bundled_assets(tmp_path):
    archive_path = build_archive("test", tmp_path)
    with zipfile.ZipFile(archive_path) as archive:
        names = set(archive.namelist())

    prefix = "arkanoid-deluxe/"
    assert prefix + "main.py" in names
    assert prefix + "paths.py" in names
    assert prefix + "requirements.txt" in names
    assert prefix + "requirements-build.txt" in names
    assert prefix + "ArkanoidDeluxe.spec" in names
    assert prefix + "fonts/DejaVuSans.ttf" in names
    assert prefix + "fonts/DejaVuSans-Bold.ttf" in names
    assert prefix + "fonts/LICENSE-DejaVu.txt" in names
    assert not any(name.endswith("config.json") for name in names)
