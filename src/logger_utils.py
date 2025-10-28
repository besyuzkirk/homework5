from __future__ import annotations

import logging
from pathlib import Path


def setup_logging() -> None:
    # Console logger at INFO level; file handled separately in pipeline
    root = logging.getLogger()
    if not root.handlers:
        root.setLevel(logging.INFO)
        console = logging.StreamHandler()
        console.setLevel(logging.INFO)
        formatter = logging.Formatter("%(asctime)s | %(levelname)s | %(name)s | %(message)s")
        console.setFormatter(formatter)
        root.addHandler(console)


def ensure_dir(path: str) -> None:
    Path(path).mkdir(parents=True, exist_ok=True)


