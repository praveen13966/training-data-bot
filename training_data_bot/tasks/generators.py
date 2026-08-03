"""
Task generators.

Source: PDF Listing 5:
    from .tasks import (
        QAGenerator,               # Worker who makes questions and answers
        ClassificationGenerator,   # Worker who sorts things into categories
        SummarizationGenerator,    # Worker who makes short summaries
        TaskTemplate,              # The instruction sheets for workers
    )
And Section 4.3.1's descriptions of each worker's job.

Assumption (from missing detail): the PDF names these three generator
classes and describes their purpose in one sentence each, but gives no
method signatures or prompt text. Each generator below implements a single
`generate(chunk, ai_client) -> TaskResult` method, matching the TaskResult
schema from Listing "TaskResult - The Finished Product" and the timing
example the PDF gives for it ("Time: 2.3 seconds").
"""

import time
from abc import ABC, abstractmethod
from uuid import uuid4

from ..core.models import TaskResult, TaskType, TextChunk


class BaseGenerator(ABC):
    task_type: TaskType

    @abstractmethod
    def build_prompt(self, chunk: TextChunk) -> str:
        ...

    async def generate(self, chunk: TextChunk, ai_client) -> TaskResult:
        prompt = self.build_prompt(chunk)
        start = time.monotonic()
        output = await ai_client.complete(prompt)
        elapsed = time.monotonic() - start
        return TaskResult(
            task_id=uuid4(),
            input_chunk_id=chunk.id,
            output=output,
            confidence=0.9,
            quality_scores={},
            processing_time=elapsed,
        )


class QAGenerator(BaseGenerator):
    """"Worker who creates questions and answers (like making a quiz)"."""

    task_type = TaskType.QA_GENERATION

    def build_prompt(self, chunk: TextChunk) -> str:
        return (
            "Read this text and create one question with its answer, "
            f"formatted as 'Q: ... A: ...'.\n\nText:\n{chunk.content}"
        )


class ClassificationGenerator(BaseGenerator):
    """"Worker who sorts things (like organizing your clothes by color)"."""

    task_type = TaskType.CLASSIFICATION

    def build_prompt(self, chunk: TextChunk) -> str:
        return (
            "Classify the topic of this text in one or two words.\n\n"
            f"Text:\n{chunk.content}"
        )


class SummarizationGenerator(BaseGenerator):
    """"Worker who makes short summaries (like book reports)"."""

    task_type = TaskType.SUMMARIZATION

    def build_prompt(self, chunk: TextChunk) -> str:
        return f"Summarize this text in 1-2 sentences.\n\nText:\n{chunk.content}"
