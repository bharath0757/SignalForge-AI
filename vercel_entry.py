"""Vercel ASGI entrypoint; only ephemeral demo state is stored on the function disk."""

import importlib
import os
import sys
import tempfile
from pathlib import Path

os.environ.setdefault("SIGNALFORGE_DATA_DIR", str(Path(tempfile.gettempdir()) / "signalforge"))
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("OMP_NUM_THREADS", "1")
sys.path.insert(0, str(Path(__file__).resolve().parent / "backend"))
app = importlib.import_module("app.main").app
