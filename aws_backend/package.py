from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
with ZipFile(ROOT / "function.zip", "w", ZIP_DEFLATED) as archive:
    for path in (
        "core/__init__.py",
        "core/model.py",
        "core/optimizer.py",
        "data/households.json",
        "data/interventions.json",
        "aws_backend/__init__.py",
        "aws_backend/lambda_function.py",
    ):
        archive.write(ROOT / path, path)
