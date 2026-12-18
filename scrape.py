from pathlib import Path
import sys

# Allow running directly from the repository without installing the package.
sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from optibot_scraper.cli import main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main())
