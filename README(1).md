# training-data-bot

**A CLI + Python library for turning raw documents (PDF, TXT, MD, HTML, JSON, CSV, or web pages) into ready-to-use LLM fine-tuning datasets — automatically.**

Point it at a file, a folder, or a URL. It loads the content, splits it into chunks, generates training examples (Q&A pairs, summaries, classifications) from each chunk, scores them for quality, and exports a clean `train` / `val` / `test` split you can feed straight into a fine-tuning pipeline.

```bash
tdbot quick my_document.pdf training_data.jsonl --task-type qa_generation
```

---

## Table of contents

- [How it works](#how-it-works)
- [Features](#features)
- [Installation](#installation)
- [Quick start](#quick-start)
- [CLI reference](#cli-reference)
- [Using it as a Python library](#using-it-as-a-python-library)
- [Supported file types](#supported-file-types)
- [Task types](#task-types)
- [Output format](#output-format)
- [Configuration](#configuration)
- [Project structure](#project-structure)
- [Running the tests](#running-the-tests)
- [Troubleshooting](#troubleshooting)
- [License](#license)

---

## How it works

```
 Source(s)              Loading              Processing                Output
┌───────────┐      ┌──────────────┐     ┌───────────────────┐     ┌──────────────┐
│ .pdf      │      │ UnifiedLoader│     │ 1. Chunk text      │     │ dataset.train│
│ .txt/.md  │ ───► │ detects type │ ──► │ 2. Generate examples│──► │ dataset.val  │
│ .html     │      │ and routes to│     │    (Q&A/summary/   │     │ dataset.test │
│ .json/.csv│      │ the right    │     │    classification) │     │ (JSONL/JSON/ │
│ URL       │      │ specialist   │     │ 3. Score quality   │     │  CSV)        │
└───────────┘      │ loader       │     │ 4. Filter + split  │     └──────────────┘
                    └──────────────┘     └───────────────────┘
```

1. **Load** — a `UnifiedLoader` auto-detects each source's type (by extension or `http(s)://` prefix) and routes it to a specialist loader (`PDFLoader`, `DocumentLoader` for text-based formats, or `WebLoader` for URLs). Multiple sources/directories load in parallel.
2. **Chunk** — each document is cleaned and split into overlapping text chunks.
3. **Generate** — every chunk is passed through one or more task generators (Q&A generation, summarization, classification) to produce candidate training examples.
4. **Score & filter** — each example is scored on coherence, relevance, diversity, toxicity, and bias; low-quality examples are dropped.
5. **Export** — the surviving examples are split into train/val/test sets (proportional to configurable ratios, default 80/10/10) and written to disk as JSONL, JSON, or CSV.

---

## Features

- 📄 **Multi-format ingestion**: PDF, TXT, MD, HTML, JSON, CSV, DOCX, and live URLs
- 🚀 **Parallel loading** for entire directories of mixed file types
- 🤖 **Pluggable AI backend**: works fully offline out of the box (deterministic stub), or calls a real LLM if you set an API key
- ✅ **Automatic quality filtering** before anything reaches your dataset
- 📊 **Fair train/val/test splitting**, even for very small datasets
- 🛡️ **Resilient by design**: one bad file, one failed API call, or one unsupported task type never aborts the whole run — it's logged and skipped
- 💻 **CLI (`tdbot`) and Python API** — use it from the terminal or import it into your own scripts
- 📦 **Pip-installable wheel**, no manual PYTHONPATH wrangling

---

## Installation

### Requirements
- Python 3.10+
- pip

### Option A — Install the prebuilt wheel (fastest)

```bash
pip install dist/training_data_bot-0.1.0-py3-none-any.whl
```

### Option B — Install from source

```bash
git clone https://github.com/YOUR-USERNAME/training-data-bot.git
cd training-data-bot
pip install -e .
```

### Option C — Build the wheel yourself

```bash
pip install build
python -m build
pip install dist/training_data_bot-0.1.0-py3-none-any.whl
```

Any of the above also registers the **`tdbot`** command on your `PATH`. Verify with:

```bash
tdbot --version
```

### Dependencies

Installed automatically: `pydantic`, `httpx`, `beautifulsoup4`, `python-docx`, `PyMuPDF`.

---

## Quick start

```bash
# 1. Install
pip install dist/training_data_bot-0.1.0-py3-none-any.whl

# 2. Point it at any document and get a dataset back
tdbot quick report.pdf training_data.jsonl --task-type qa_generation --evaluate
```

This produces three files: `training_data.train.jsonl`, `training_data.val.jsonl`, `training_data.test.jsonl`, plus a printed quality report.

---

## CLI reference

Run `tdbot --help` or `tdbot <command> --help` any time for the built-in help text.

### `tdbot quick <source> <output>`
Load, process, and export a **single** source in one step.

```bash
tdbot quick notes.txt out.jsonl --task-type summarization --evaluate
```

| Flag | Description | Default |
|---|---|---|
| `--task-type` | Repeatable. One of `qa_generation`, `classification`, `summarization`, `named_entity_recognition`, `red_teaming`, `instruction_response` (only `qa_generation`, `classification`, `summarization` currently have generators implemented) | all supported types |
| `--format` | `jsonl`, `json`, or `csv` | `jsonl` |
| `--evaluate` | Print a quality report after export | off |

### `tdbot load <source> [<source> ...]`
Load one or more sources (files, directories, or URLs) and print a summary — no processing or export. Useful for sanity-checking inputs first.

```bash
tdbot load report.pdf notes/ https://example.com/article
```

### `tdbot process <source> [<source> ...] -o <output>`
Full pipeline over **multiple** sources at once.

```bash
tdbot process report.pdf notes.txt data.csv \
    -o dataset.jsonl \
    --task-type qa_generation --task-type summarization \
    --evaluate
```

| Flag | Description | Default |
|---|---|---|
| `-o, --output` | Output path (required) | — |
| `--task-type` | Repeatable, same choices as above | all supported types |
| `--format` | `jsonl`, `json`, or `csv` | `jsonl` |
| `--no-split` | Write a single file instead of train/val/test | split on |
| `--no-quality-filter` | Keep examples that fail quality checks | filter on |
| `--evaluate` | Print a quality report after export | off |

### `tdbot stats <source> [<source> ...]`
Load (and optionally process) sources, then print JSON statistics — document counts by type, dataset/example counts, job status.

```bash
tdbot stats report.pdf --task-type qa_generation
```

### Global flags
```bash
tdbot --version     # print the installed version
tdbot --help         # top-level help
```

---

## Using it as a Python library

```python
import asyncio
from training_data_bot import TrainingDataBot
from training_data_bot.core.models import TaskType, ExportFormat

async def main():
    async with TrainingDataBot() as bot:
        # Load documents from files, folders, and/or URLs
        documents = await bot.load_documents(["report.pdf", "notes.txt", "research/"])

        # Turn them into training examples
        dataset = await bot.process_documents(
            documents=documents,
            task_types=[TaskType.QA_GENERATION, TaskType.SUMMARIZATION],
        )

        # Check quality
        report = await bot.evaluate_dataset(dataset)
        print(f"Passed: {report.passed}, score: {report.overall_score}")

        # Export train/val/test split
        await bot.export_dataset(dataset, "training_data.jsonl", format=ExportFormat.JSONL)

        # Inspect stats
        print(bot.get_statistics())

asyncio.run(main())
```

Or the one-liner equivalent of `tdbot quick`:

```python
async with TrainingDataBot() as bot:
    dataset = await bot.quick_process("report.pdf", "training_data.jsonl")
```

---

## Supported file types

| Type | Extension | Notes |
|---|---|---|
| PDF | `.pdf` | Text extracted page-by-page via PyMuPDF |
| Plain text | `.txt` | UTF-8, with automatic fallback for legacy encodings |
| Markdown | `.md` | Read as-is |
| HTML | `.html` | Scripts/styles stripped, visible text extracted |
| JSON | `.json` | Objects and arrays flattened to readable text |
| CSV | `.csv` | Headers preserved per-row; capped at 1,000 rows per file by default |
| Word | `.docx` | Paragraph text extracted |
| Web page | `http://` / `https://` | Fetched live, HTML text extracted, redirects followed |

Loading a **directory** recursively picks up every supported file type inside it and loads them in parallel.

---

## Task types

| Task type | What it generates |
|---|---|
| `qa_generation` | A question-and-answer pair from the chunk |
| `summarization` | A 1-2 sentence summary of the chunk |
| `classification` | A one/two-word topic label for the chunk |
| `named_entity_recognition`, `red_teaming`, `instruction_response` | Defined in the data model but have no generator implemented yet — see [Configuration](#configuration) to add one |

---

## Output format

Each training example (JSONL, one JSON object per line):

```json
{
  "id": "43358e68-...",
  "created_at": "2026-08-01T18:55:56.226370",
  "input_text": "The Great Barrier Reef stretches over 2,300 kilometers.",
  "output_text": "Q: How long is the Great Barrier Reef? A: Over 2,300 kilometers.",
  "task_type": "qa_generation",
  "source_document_id": "75342723-...",
  "source_chunk_id": "3e772657-...",
  "quality_scores": {
    "coherence": 1.0,
    "relevance": 1.0,
    "diversity": 0.78,
    "toxicity": 0.0,
    "bias": 0.0
  }
}
```

Datasets are split into `<name>.train.jsonl`, `<name>.val.jsonl`, `<name>.test.jsonl` (80/10/10 by default — configurable, see below). Use `--no-split` (CLI) or `split_data=False` (API) to write a single file instead.

---

## Configuration

Runtime defaults live in `training_data_bot/core/config.py` and can be overridden by editing the `Settings` dataclass or passing your own values into components directly:

| Setting | Default | Purpose |
|---|---|---|
| `max_workers` | `4` | Parallel loading concurrency |
| `train_split` / `validation_split` / `test_split` | `0.8` / `0.1` / `0.1` | Default dataset split ratios |
| `csv_row_limit` | `1000` | Max CSV rows read per file |
| `web_request_timeout_seconds` | `30.0` | Timeout for URL fetches |

### Using a real LLM instead of the offline stub

By default, the AI backend runs fully offline (deterministic placeholder text) so you can try the whole pipeline with zero setup. To generate real content with Claude:

```bash
export ANTHROPIC_API_KEY=sk-ant-...
tdbot quick report.pdf training_data.jsonl --task-type qa_generation
```

---

## Project structure

```
training_data_bot/
├── __init__.py            # Public API surface
├── bot.py                 # TrainingDataBot — the main orchestrator
├── cli.py                 # `tdbot` command-line interface
├── core/
│   ├── config.py           # Settings
│   ├── exceptions.py       # TrainingDataBotError, ConfigurationError, DocumentLoadError
│   ├── logging.py          # get_logger, LogContext
│   └── models.py           # Pydantic data models (Document, TrainingExample, Dataset, ...)
├── sources/
│   ├── base.py              # BaseLoader — shared loader behavior
│   ├── unified.py           # UnifiedLoader — auto-detects & routes
│   ├── document_loader.py   # TXT/MD/HTML/JSON/CSV/DOCX
│   ├── pdf_loader.py        # PDF via PyMuPDF
│   └── web_loader.py        # URLs via httpx
├── preprocessing/
│   └── text_preprocessor.py # Chunking
├── tasks/
│   ├── generators.py         # QAGenerator, ClassificationGenerator, SummarizationGenerator
│   └── manager.py            # TaskManager — dispatches task types to generators
├── ai/
│   └── client.py             # AIClient — offline stub or live API
├── evaluation/
│   └── quality_evaluator.py  # Scoring + QualityReport
└── storage/
    ├── exporter.py            # Dataset export + train/val/test split
    └── database.py            # Minimal persistence stub

tests/
├── test_pipeline.py         # Core functionality tests
└── test_edge_cases.py       # Regression tests for edge cases

pyproject.toml              # Packaging + `tdbot` CLI entry point
run_demo.py                 # Standalone example script
```

---

## Running the tests

```bash
pip install pytest
pytest tests/ -v
```

The suite covers the core pipeline end-to-end as well as edge cases such as: unsupported file extensions, missing/empty directories, non-UTF-8 files, malformed CSV rows, one failed source not aborting a whole batch, unsupported task types not aborting processing, empty-dataset export, and fair train/val/test splitting on very small datasets.

---

## Troubleshooting

| Problem | Fix |
|---|---|
| `tdbot: command not found` | Make sure your Python `Scripts`/`bin` folder is on `PATH`, or run `python -m training_data_bot.cli` instead |
| `DocumentLoadError: Unsupported file extension` | Only the formats listed in [Supported file types](#supported-file-types) are handled |
| URL loading fails | Check network access/firewall rules; some sandboxed environments restrict outbound HTTP |
| Output text looks like `[offline-stub output based on: ...]` | You haven't set `ANTHROPIC_API_KEY` — see [Configuration](#configuration) |
| PDF extraction returns empty text | The PDF is likely scanned/image-based with no text layer; OCR is not currently supported |

---

## License

MIT
