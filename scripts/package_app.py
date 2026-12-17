"""Build a minimal deployment tree, including compiled React assets.

The runtime tree intentionally has no development .gitignore/.dockerignore:
Apps applies another file-filtering step after bundle sync.
"""

from pathlib import Path
import shutil

root = Path(__file__).resolve().parents[1]
destination = root / "deploy" / "app"
if not (root / "frontend/dist/index.html").is_file():
    raise SystemExit("Run npm run build --prefix frontend first")
destination.mkdir(parents=True, exist_ok=True)
for name in ["app.yaml", "requirements.txt", "alembic.ini"]:
    shutil.copy2(root / name, destination / name)
for name in ["backend", "migrations", "frontend/dist"]:
    shutil.copytree(
        root / name,
        destination / name,
        dirs_exist_ok=True,
        ignore=shutil.ignore_patterns("__pycache__", "tests", "*.pyc"),
    )
(destination / "scripts").mkdir(exist_ok=True)
shutil.copy2(root / "scripts/start.py", destination / "scripts/start.py")
assert not (destination / ".env").exists()
print("Deployment runtime packaged with compiled frontend:", destination)
