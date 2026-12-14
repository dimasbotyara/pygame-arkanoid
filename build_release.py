"""Build a self-contained source archive for a tagged release."""
import argparse
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parent


def build_archive(version, output_dir=ROOT / "dist"):
    """Create a versioned zip containing the app, dependencies, and assets."""
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    archive = output_dir / f"arkanoid-deluxe-{version}.zip"
    top_level = "arkanoid-deluxe"
    files = [
        *ROOT.glob("*.py"),
        ROOT / "README.md",
        ROOT / "LICENSE",
        ROOT / "requirements.txt",
        ROOT / "requirements-dev.txt",
        ROOT / "requirements-build.txt",
        ROOT / "ArkanoidDeluxe.spec",
        ROOT / "run.sh",
        ROOT / "run.bat",
        ROOT / "run.ps1",
        *sorted((ROOT / "fonts").glob("*")),
    ]
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as bundle:
        for path in files:
            if path.is_file():
                bundle.write(path, (Path(top_level) / path.relative_to(ROOT)).as_posix())
    return archive


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", required=True, help="release tag/version")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "dist")
    args = parser.parse_args()
    print(build_archive(args.version, args.output_dir))


if __name__ == "__main__":
    main()
