"""
Configuration module.

Source: PDF Listing 3 imports `settings` from `.core.config`
("settings = The instruction manual (tells our robot how to work)").
Listing 7's __all__ exposes "settings" as part of the public API.
Listing 14 re-imports `settings` into bot.py.

Assumption (from missing detail): the PDF never lists concrete setting
names/values. A minimal `Settings` object is provided with the fields the
rest of the PDF's code implies are needed at runtime: worker concurrency for
parallel loading (Listing 38: `max_workers = 4`), default output format
(Listing 22: `ExportFormat.JSONL`), and dataset split ratios (Listing 28.2:
`train_split`, `validation_split`, `test_split`). These are the only
configurable values the PDF's own listings reference by name.
"""

from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class Settings:
    # Listing 38.1: "max_workers = 4"
    max_workers: int = 4

    # Listing 28.2 default split values (80/10/10, per Step 3's
    # Dataset example: "80% for training, 10% for validation, 10% for testing")
    train_split: float = 0.8
    validation_split: float = 0.1
    test_split: float = 0.1

    # Listing 41.2: "if row_num > 1000: ... truncated, too many rows"
    csv_row_limit: int = 1000

    # Listing 48.3 / 48.2: WebLoader uses httpx.AsyncClient(timeout=30.0)
    web_request_timeout_seconds: float = 30.0

    output_dir: Path = field(default_factory=lambda: Path("output"))


settings = Settings()
