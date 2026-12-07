"""Ponto de entrada serverless para a Vercel (expõe `app`)."""

from __future__ import annotations

import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from src.rotas import app  # noqa: E402

__all__ = ["app"]

if __name__ == "__main__":
    app.run(debug=True)
