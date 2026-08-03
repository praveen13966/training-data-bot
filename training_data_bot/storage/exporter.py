"""
DatasetExporter - "the packager" (PDF Listing 6:
"from .storage import DatasetExporter  # The packager").

Source for the call contract: bot.py Listing 22:
    async def export_dataset(
        self, dataset: Dataset, output_path: Union[str, Path],
        format: ExportFormat = ExportFormat.JSONL, split_data: bool = True,
        **kwargs
    ) -> Path

Assumption (from missing detail): the PDF specifies the method signature
used by TrainingDataBot but not DatasetExporter's own implementation. Below,
`export` writes JSONL/JSON/CSV, and -- when `split_data=True` -- splits
`dataset.examples` according to the ratios already defined on `Dataset`
(Listing 28.2: train_split/validation_split/test_split, illustrated in the
PDF's own example as "80% for training, 10% for validation, 10% for
testing").
"""

import csv
import json
from pathlib import Path
from typing import List, Union

from ..core.logging import get_logger
from ..core.models import Dataset, ExportFormat, TrainingExample


class DatasetExporter:
    def __init__(self):
        self.logger = get_logger("training_data_bot.exporter")

    async def export(
        self,
        dataset: Dataset,
        output_path: Union[str, Path],
        format: ExportFormat = ExportFormat.JSONL,
        split_data: bool = True,
    ) -> Path:
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        # Edge-case hardening (extension beyond PDF): writing empty files
        # silently (0 examples -> 3 empty split files) looks like success
        # but usually signals an upstream problem (quality filter dropped
        # everything, or process_documents never ran). Surface it.
        if not dataset.examples:
            self.logger.warning(
                f"Exporting dataset '{dataset.name}' with zero examples to {output_path}"
            )

        if not split_data:
            self._write(dataset.examples, output_path, format)
            return output_path

        train, val, test = self._split(dataset)
        stem, suffix = output_path.stem, output_path.suffix
        parent = output_path.parent

        self._write(train, parent / f"{stem}.train{suffix}", format)
        self._write(val, parent / f"{stem}.val{suffix}", format)
        self._write(test, parent / f"{stem}.test{suffix}", format)
        return output_path

    def _split(self, dataset: Dataset):
        # Edge-case hardening (extension beyond PDF): the naive
        # `int(n * ratio)` truncation used previously rounds every ratio
        # *down*, so for small datasets (e.g. n=1 or n=2) train_n and
        # val_n both truncate to 0 and every example silently lands in
        # `test` -- observed directly via `tdbot quick` on a 1-example
        # dataset (train=0, val=0, test=1). This replaces it with a
        # largest-remainder allocation: floor each ratio, then hand out
        # the leftover slots to whichever bucket has the largest
        # fractional remainder, so the counts always sum to exactly `n`
        # and stay proportionally fair. When there are enough examples to
        # give every nonzero-ratio bucket at least one (n >= number of
        # nonzero-ratio buckets), it also guarantees no nonzero bucket is
        # left empty, borrowing one slot from whichever bucket currently
        # has the most.
        examples = dataset.examples
        n = len(examples)
        ratios = {
            "train": dataset.train_split,
            "val": dataset.validation_split,
            "test": dataset.test_split,
        }

        raw = {name: n * ratio for name, ratio in ratios.items()}
        counts = {name: int(value) for name, value in raw.items()}
        remainder = n - sum(counts.values())

        by_fraction_desc = sorted(
            ratios.keys(), key=lambda name: raw[name] - counts[name], reverse=True
        )
        for name in by_fraction_desc[:remainder]:
            counts[name] += 1

        nonzero_buckets = [name for name, ratio in ratios.items() if ratio > 0]
        if n >= len(nonzero_buckets):
            for name in nonzero_buckets:
                if counts[name] == 0:
                    donor = max(counts, key=lambda k: counts[k])
                    counts[donor] -= 1
                    counts[name] += 1

        train_n, val_n, test_n = counts["train"], counts["val"], counts["test"]
        train = examples[:train_n]
        val = examples[train_n:train_n + val_n]
        test = examples[train_n + val_n:train_n + val_n + test_n]
        return train, val, test

    def _write(self, examples: List[TrainingExample], path: Path, format: ExportFormat) -> None:
        if format == ExportFormat.JSONL:
            with open(path, "w", encoding="utf-8") as f:
                for ex in examples:
                    f.write(ex.model_dump_json() + "\n")
        elif format == ExportFormat.JSON:
            with open(path, "w", encoding="utf-8") as f:
                json.dump([json.loads(ex.model_dump_json()) for ex in examples], f, indent=2)
        elif format == ExportFormat.CSV:
            with open(path, "w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow(["input_text", "output_text", "task_type"])
                for ex in examples:
                    writer.writerow([ex.input_text, ex.output_text, ex.task_type.value])
        else:
            raise ValueError(f"Unsupported export format: {format}")
