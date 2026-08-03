"""
TrainingDataBot - the Factory Manager.

Source: PDF Step 2 "The Factory Manager (Main Bot Class)", Listings 13-26.
"""

import asyncio
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List, Optional, Union
from uuid import UUID

from .ai import AIClient
from .core.config import settings
from .core.exceptions import ConfigurationError, TrainingDataBotError
from .core.logging import LogContext, get_logger
from .core.models import (
    Dataset,
    Document,
    DocumentType,
    ExportFormat,
    ProcessingJob,
    ProcessingStatus,
    QualityReport,
    TaskType,
    TrainingExample,
)
from .decodo import DecodoClient
from .evaluation import QualityEvaluator
from .preprocessing import TextPreprocessor
from .sources import UnifiedLoader
from .storage import DatabaseManager, DatasetExporter
from .tasks import TaskManager


class TrainingDataBot:
    """
    PDF Listing 13:
        class TrainingDataBot:
            '''
            Main Training Data Bot class.

            This class provides a high-level interface for:
            - Loading documents from various sources
            - Processing text with task templates
            - Quality assessment and filtering
            - Dataset creation and export
            '''
    """

    # ------------------------------------------------------------------
    # Part 2: Birth of the Factory Manager (Initialization) -- Listing 16
    # ------------------------------------------------------------------
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        Initialize the Training Data Bot.
        Args:
            config: Optional configuration overrides
        """
        self.logger = get_logger("training_data_bot")
        self.config = config or {}
        self._init_components()
        self.logger.info("Training Data Bot initialized successfully")

    # Listing 17: Hiring All the Workers (Component Initialization)
    def _init_components(self):
        """Initialize all bot components."""
        try:
            self.loader = UnifiedLoader()
            self.decodo_client = DecodoClient()
            self.ai_client = AIClient()
            self.task_manager = TaskManager()
            self.preprocessor = TextPreprocessor()
            self.evaluator = QualityEvaluator()
            self.exporter = DatasetExporter()
            self.db_manager = DatabaseManager()

            # State (Memory boxes)
            self.documents: Dict[UUID, Document] = {}
            self.datasets: Dict[UUID, Dataset] = {}
            self.jobs: Dict[UUID, ProcessingJob] = {}
        except Exception as e:
            raise ConfigurationError("Failed to initialize bot components", cause=e)

    # ------------------------------------------------------------------
    # Part 3, Superpower #1: Document Loading -- Listings 18-19
    # ------------------------------------------------------------------
    async def load_documents(
        self,
        sources: Union[str, Path, List[Union[str, Path]]],
        doc_types: Optional[List[DocumentType]] = None,
        **kwargs,
    ) -> List[Document]:
        if isinstance(sources, (str, Path)):
            sources = [sources]

        documents: List[Document] = []
        for source in sources:
            source_path = Path(source) if not (isinstance(source, str) and source.startswith("http")) else None
            try:
                if source_path is not None and source_path.is_dir():
                    dir_docs = await self.loader.load_directory(source_path)
                    documents.extend(dir_docs)
                else:
                    doc = await self.loader.load_single(source)
                    documents.append(doc)
            except Exception as e:
                # Edge-case hardening (extension beyond PDF): mirrors the
                # convoy system's own tolerance for individual failures
                # (Listing 38.1 Step 3: "Quality Control" -- failed loads
                # are logged and skipped, not allowed to abort the batch).
                # Without this, one bad source in a list of ten would
                # discard the other nine.
                self.logger.error(f"Failed to load source {source}: {e}")

        for doc in documents:
            if doc_types is None or doc.doc_type in doc_types:
                self.documents[doc.id] = doc

        return documents

    # ------------------------------------------------------------------
    # Part 3, Superpower #2: Document Processing -- Listing 20
    # "The Magic Recipe":
    #   1. Get all documents and choose tasks
    #   2. Create a work order
    #   3. For each document and task: cut into chunks, ask AI to create
    #      training data, create a training example, check quality, keep
    #      the good ones
    #   4. Package everything into a dataset
    # ------------------------------------------------------------------
    async def process_documents(
        self,
        documents: Optional[List[Document]] = None,
        task_types: Optional[List[TaskType]] = None,
        quality_filter: bool = True,
        **kwargs,
    ) -> Dataset:
        # Step 1: Get all documents and choose tasks
        documents = documents if documents is not None else list(self.documents.values())
        task_types = task_types or self.task_manager.supported_task_types()

        # Step 2: Create a work order
        job = ProcessingJob(
            name="process_documents",
            job_type="document_processing",
            status=ProcessingStatus.IN_PROGRESS,
            total_items=len(documents) * len(task_types),
        )
        self.jobs[job.id] = job

        examples: List[TrainingExample] = []

        # Step 3: For each document and task ...
        for document in documents:
            chunks = self.preprocessor.chunk_document(document)
            for task_type in task_types:
                for chunk in chunks:
                    # Edge-case hardening (extension beyond PDF): the PDF's
                    # own error-handling philosophy for loaders (Listing
                    # 39.1: "If a load fails, the system continues" /
                    # Section 50.3: "system keeps running even when
                    # individual files fail") is applied here too. Without
                    # this, one failed AI call (timeout, rate limit, an
                    # unsupported task_type) would raise out of
                    # process_documents and discard every example already
                    # generated for the whole dataset.
                    try:
                        task_result = await self.task_manager.run_task(
                            task_type, chunk, self.ai_client
                        )
                    except Exception as e:
                        self.logger.error(
                            f"Task {task_type} failed for chunk {chunk.id} "
                            f"of document {document.id}: {e}"
                        )
                        job.processed_items += 1
                        continue

                    example = TrainingExample(
                        input_text=chunk.content,
                        output_text=task_result.output,
                        task_type=task_type,
                        source_document_id=document.id,
                        source_chunk_id=chunk.id,
                        quality_scores={},
                    )
                    example.quality_scores = self.evaluator.score_example(example)

                    if quality_filter and not self.evaluator.passes(example.quality_scores):
                        job.processed_items += 1
                        continue

                    examples.append(example)
                    job.processed_items += 1

        job.status = ProcessingStatus.COMPLETED

        # Step 4: Package everything into a dataset
        dataset = Dataset(
            name=kwargs.get("dataset_name", "generated_dataset"),
            description=kwargs.get(
                "dataset_description", "Dataset generated by TrainingDataBot.process_documents"
            ),
            examples=examples,
            total_examples=len(examples),
            train_split=settings.train_split,
            validation_split=settings.validation_split,
            test_split=settings.test_split,
        )
        self.datasets[dataset.id] = dataset
        return dataset

    # ------------------------------------------------------------------
    # Part 3, Superpower #3: Quality Evaluation -- Listing 21
    # ------------------------------------------------------------------
    async def evaluate_dataset(
        self, dataset: Dataset, detailed_report: bool = True
    ) -> QualityReport:
        return await self.evaluator.evaluate_dataset(dataset, detailed_report=detailed_report)

    # ------------------------------------------------------------------
    # Part 3, Superpower #4: Export Dataset -- Listing 22
    # ------------------------------------------------------------------
    async def export_dataset(
        self,
        dataset: Dataset,
        output_path: Union[str, Path],
        format: ExportFormat = ExportFormat.JSONL,
        split_data: bool = True,
        **kwargs,
    ) -> Path:
        return await self.exporter.export(
            dataset=dataset, output_path=output_path, format=format, split_data=split_data
        )

    # ------------------------------------------------------------------
    # Part 4: The Manager's Dashboard (Statistics) -- Listing 23
    # ------------------------------------------------------------------
    def get_statistics(self) -> Dict[str, Any]:
        return {
            "documents": {
                "total": len(self.documents),
                "by_type": self._count_by_type(
                    [doc.doc_type.value for doc in self.documents.values()]
                ),
                "total_size": sum(doc.char_count for doc in self.documents.values()),
            },
            "datasets": {
                "total": len(self.datasets),
                "total_examples": sum(len(ds.examples) for ds in self.datasets.values()),
                "by_task_type": self._count_examples_by_task_type(),
            },
            "jobs": {
                "total": len(self.jobs),
                "by_status": self._count_by_type(
                    [job.status.value for job in self.jobs.values()]
                ),
                "active": len(
                    [j for j in self.jobs.values() if j.status == ProcessingStatus.IN_PROGRESS]
                ),
            },
        }

    # Assumption (from missing detail): PDF's Listing 23 calls
    # `self._count_by_type(...)` and `self._count_examples_by_task_type()`
    # but never defines them. Minimal Counter-based helpers below.
    def _count_by_type(self, values: List[str]) -> Dict[str, int]:
        return dict(Counter(values))

    def _count_examples_by_task_type(self) -> Dict[str, int]:
        counts: Counter = Counter()
        for dataset in self.datasets.values():
            for example in dataset.examples:
                counts[example.task_type.value] += 1
        return dict(counts)

    # ------------------------------------------------------------------
    # Part 5: Cleanup Time (Resource Management) -- Listing 24
    # ------------------------------------------------------------------
    async def cleanup(self):
        """Cleanup resources and close connections."""
        try:
            await self.db_manager.close()
            if hasattr(self.decodo_client, "close"):
                await self.decodo_client.close()
            if hasattr(self.ai_client, "close"):
                await self.ai_client.close()
            self.logger.info("Bot cleanup completed")
        except Exception as e:
            raise TrainingDataBotError("Bot cleanup failed", cause=e)

    # Listing 25: The Magic Context Manager
    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.cleanup()

    # ------------------------------------------------------------------
    # Part 6: The Express Lane (Quick Process) -- Listing 26
    # ------------------------------------------------------------------
    async def quick_process(
        self,
        source: Union[str, Path],
        output_path: Union[str, Path],
        task_types: Optional[List[TaskType]] = None,
        export_format: ExportFormat = ExportFormat.JSONL,
    ) -> Dataset:
        documents = await self.load_documents([source])
        dataset = await self.process_documents(documents=documents, task_types=task_types)
        await self.export_dataset(dataset=dataset, output_path=output_path, format=export_format)
        return dataset
