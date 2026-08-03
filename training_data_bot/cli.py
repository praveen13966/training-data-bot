"""
Command-line interface for training_data_bot.

Extension beyond the PDF: the source document never specifies a CLI. This
wraps the public API the PDF *does* define (`TrainingDataBot.load_documents`,
`.process_documents`, `.evaluate_dataset`, `.export_dataset`,
`.get_statistics`, `.quick_process` -- Listings 18-26) in argparse
subcommands, using only the standard library so no new dependency is
introduced for the CLI itself.

Installed as the `tdbot` console script (see pyproject.toml
`[project.scripts]`).
"""

import argparse
import asyncio
import json
import sys
from pathlib import Path
from typing import List, Optional

from . import __version__
from .bot import TrainingDataBot
from .core.models import ExportFormat, TaskType


def _parse_task_types(values: Optional[List[str]]) -> Optional[List[TaskType]]:
    if not values:
        return None
    try:
        return [TaskType(v) for v in values]
    except ValueError as e:
        valid = [t.value for t in TaskType]
        raise SystemExit(f"error: invalid --task-type value ({e}). Choices: {valid}")


def _parse_export_format(value: str) -> ExportFormat:
    try:
        return ExportFormat(value)
    except ValueError:
        valid = [f.value for f in ExportFormat]
        raise SystemExit(f"error: invalid --format '{value}'. Choices: {valid}")


async def _cmd_quick(args: argparse.Namespace) -> int:
    async with TrainingDataBot() as bot:
        dataset = await bot.quick_process(
            source=args.source,
            output_path=args.output,
            task_types=_parse_task_types(args.task_type),
            export_format=_parse_export_format(args.format),
        )
        print(f"Wrote {dataset.total_examples} examples to {args.output}")
        if args.evaluate:
            report = await bot.evaluate_dataset(dataset)
            print(json.dumps(report.model_dump(mode="json"), indent=2, default=str))
    return 0


async def _cmd_load(args: argparse.Namespace) -> int:
    async with TrainingDataBot() as bot:
        docs = await bot.load_documents(args.sources)
        print(f"Loaded {len(docs)} document(s):")
        for doc in docs:
            print(f"  - {doc.title} ({doc.doc_type.value}, {doc.word_count} words)")
    return 0


async def _cmd_process(args: argparse.Namespace) -> int:
    async with TrainingDataBot() as bot:
        docs = await bot.load_documents(args.sources)
        if not docs:
            print("No documents loaded; nothing to process.", file=sys.stderr)
            return 1
        dataset = await bot.process_documents(
            documents=docs,
            task_types=_parse_task_types(args.task_type),
            quality_filter=not args.no_quality_filter,
        )
        await bot.export_dataset(
            dataset,
            args.output,
            format=_parse_export_format(args.format),
            split_data=not args.no_split,
        )
        print(f"Processed {len(docs)} document(s) -> {dataset.total_examples} examples")
        print(f"Exported to {args.output}")
        if args.evaluate:
            report = await bot.evaluate_dataset(dataset)
            print(json.dumps(report.model_dump(mode="json"), indent=2, default=str))
    return 0


async def _cmd_stats(args: argparse.Namespace) -> int:
    async with TrainingDataBot() as bot:
        docs = await bot.load_documents(args.sources)
        if docs:
            await bot.process_documents(documents=docs, task_types=_parse_task_types(args.task_type))
        print(json.dumps(bot.get_statistics(), indent=2, default=str))
    return 0


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="tdbot",
        description="Training Data Curation Bot CLI",
    )
    parser.add_argument("--version", action="version", version=f"training_data_bot {__version__}")

    subparsers = parser.add_subparsers(dest="command", required=True)

    # tdbot quick <source> <output>  -- mirrors PDF Listing 26 quick_process
    p_quick = subparsers.add_parser("quick", help="Load + process + export one source in one step")
    p_quick.add_argument("source", help="File path or URL to load")
    p_quick.add_argument("output", help="Output file path")
    p_quick.add_argument("--task-type", action="append", choices=[t.value for t in TaskType])
    p_quick.add_argument("--format", default=ExportFormat.JSONL.value, choices=[f.value for f in ExportFormat])
    p_quick.add_argument("--evaluate", action="store_true", help="Print a quality report after export")
    p_quick.set_defaults(func=_cmd_quick)

    # tdbot load <source> [<source> ...]
    p_load = subparsers.add_parser("load", help="Load one or more sources and print a summary")
    p_load.add_argument("sources", nargs="+", help="File paths, directories, or URLs")
    p_load.set_defaults(func=_cmd_load)

    # tdbot process <source> [<source> ...] --output <path>
    p_process = subparsers.add_parser("process", help="Load, process, and export a full dataset")
    p_process.add_argument("sources", nargs="+", help="File paths, directories, or URLs")
    p_process.add_argument("-o", "--output", required=True, help="Output file path")
    p_process.add_argument("--task-type", action="append", choices=[t.value for t in TaskType])
    p_process.add_argument("--format", default=ExportFormat.JSONL.value, choices=[f.value for f in ExportFormat])
    p_process.add_argument("--no-split", action="store_true", help="Write one file instead of train/val/test")
    p_process.add_argument("--no-quality-filter", action="store_true", help="Keep examples that fail quality checks")
    p_process.add_argument("--evaluate", action="store_true", help="Print a quality report after export")
    p_process.set_defaults(func=_cmd_process)

    # tdbot stats <source> [<source> ...]
    p_stats = subparsers.add_parser("stats", help="Load (+ optionally process) sources and print statistics")
    p_stats.add_argument("sources", nargs="+", help="File paths, directories, or URLs")
    p_stats.add_argument("--task-type", action="append", choices=[t.value for t in TaskType])
    p_stats.set_defaults(func=_cmd_stats)

    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    try:
        return asyncio.run(args.func(args))
    except KeyboardInterrupt:
        print("\nInterrupted.", file=sys.stderr)
        return 130
    except Exception as e:  # top-level CLI safety net
        print(f"error: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
